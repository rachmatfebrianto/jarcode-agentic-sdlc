import asyncio
import ast
import hashlib
import json
import re
import sqlite3
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

EXPECTED_FILES = {'app.py', 'incident_store.py'}


# Compute the SHA-256 digest of the supplied bytes.
def digest(data):
    return hashlib.sha256(data).hexdigest()


# Write JSON to a temporary file before replacing the destination.
def dump(path, obj):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False))
    tmp.replace(path)


# Decode plain or fenced JSON.
def parse(raw):
    text = raw.strip()
    m = re.fullmatch(r'```(?:json)?\s*\n(.*?)\n```', text, re.S)
    return json.loads(m.group(1) if m else text)


# Check that the candidate contains exactly the required Python files.
def candidate(raw):
    obj = parse(raw)
    if (
        not isinstance(obj, dict)
        or set(obj) != {'files'}
        or not isinstance(obj['files'], dict)
        or set(obj['files']) != EXPECTED_FILES
    ):
        raise ValueError(
            'Expected exactly app.py and incident_store.py in files object'
        )
    for name, source in obj['files'].items():
        if not isinstance(source, str) or not source.strip():
            raise ValueError('Empty or invalid source: ' + name)
        ast.parse(source, filename=name)
    return obj['files']


# Require passing evidence for every requirement and no open findings.
def review_pass(report, ids):
    if (
        not isinstance(report, dict)
        or report.get('verdict') != 'PASS'
        or not isinstance(report.get('summary'), str)
    ):
        return False
    rows = report.get('requirements')
    findings = report.get('findings')
    return (
        isinstance(rows, dict)
        and set(rows) == set(ids)
        and all(
            isinstance(r, dict)
            and r.get('status') == 'PASS'
            and isinstance(r.get('evidence'), str)
            and r['evidence'].strip()
            for r in rows.values()
        )
        and isinstance(findings, list)
        and not findings
    )


# Run the protected acceptance tests in an isolated Docker container.
def validate(source, tests, image, expected=19, timeout=120):
    name = 'jarcode-v2-' + uuid.uuid4().hex
    cmd = [
        'docker',
        'run',
        '--rm',
        '--name',
        name,
        '--pull=never',
        '--network=none',
        '--read-only',
        '--cap-drop=ALL',
        '--security-opt=no-new-privileges',
        '--pids-limit=64',
        '--memory=512m',
        '--memory-swap=512m',
        '--cpus=2',
        '--user=65534:65534',
        '--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=64m',
        '-v',
        str(source.resolve()) + ':/work/app:ro',
        '-v',
        str(tests.resolve()) + ':/work/test_app.py:ro',
        '-w',
        '/work',
        image,
        'python',
        '-B',
        '-m',
        'unittest',
        '-v',
        'test_app',
    ]
    with tempfile.TemporaryFile() as log:
        try:
            p = subprocess.run(
                cmd, stdout=log, stderr=subprocess.STDOUT, timeout=timeout
            )
            log.seek(max(0, log.tell() - 24000))
            text = log.read().decode(errors='replace')
            counts = re.findall(r'(?m)^Ran (\d+) tests? in ', text)
            ok = (
                p.returncode == 0
                and counts == [str(expected)]
                and bool(re.search(r'(?m)^OK\s*$', text))
                and len(
                    re.findall(
                        r'(?m)^test_\w+ \(test_app\.Acceptance\.test_\w+\) \.\.\. ok$',
                        text,
                    )
                )
                == expected
            )
            return {
                'passed': ok,
                'exit_code': p.returncode,
                'expected_tests': expected,
                'output': text,
            }
        except (OSError, subprocess.TimeoutExpired) as exc:
            try:
                subprocess.run(
                    ['docker', 'rm', '-f', name], capture_output=True, timeout=10
                )
            except (OSError, subprocess.TimeoutExpired):
                pass
            return {'passed': False, 'output': str(exc)}


# Run the coding and review loop and record its evidence and decision.
async def run(
    spec_path,
    tests_path,
    run_dir,
    model,
    image,
    iterations,
    ask,
    validator=validate,
    agent_timeout=1800,
    initial=None,
):
    spec_bytes = spec_path.read_bytes()
    test_bytes = tests_path.read_bytes()
    spec = json.loads(spec_bytes)
    ids = [r['id'] for r in spec['requirements']]
    expected = sum(
        isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))
        and x.name.startswith('test_')
        for x in ast.walk(ast.parse(test_bytes))
    )
    if not expected:
        raise ValueError('No acceptance tests')
    run_dir.mkdir(parents=True, exist_ok=False)
    baseline = run_dir / 'requirements.json'
    baseline.write_bytes(spec_bytes)
    protected = run_dir / 'test_app.py'
    protected.write_bytes(test_bytes)
    protected.chmod(0o644)
    db = sqlite3.connect(run_dir / 'history.sqlite')
    db.execute(
        'CREATE TABLE iterations (n INTEGER PRIMARY KEY, decision TEXT, seconds REAL, evidence TEXT)'
    )
    previous = {}
    feedback = {}
    stagnant = 0
    last_hash = None
    status = 'LIMIT_REACHED'
    n = 0

    # Verify that the original and staged baselines still match their saved bytes.
    def intact():
        return (
            baseline.read_bytes() == spec_bytes
            and protected.read_bytes() == test_bytes
            and spec_path.read_bytes() == spec_bytes
            and tests_path.read_bytes() == test_bytes
        )

    # Apply prompt and time limits and record how long the agent call takes.
    async def call(role, payload):
        prompt = json.dumps(payload, ensure_ascii=False)
        if len(prompt.encode()) > 400000:
            raise ValueError('Prompt byte guard exceeded; reduce source or evidence')
        print(f'  {role}: requesting model', flush=True)
        start = time.monotonic()
        raw = await asyncio.wait_for(ask(role, prompt, model), timeout=agent_timeout)
        return raw, round(time.monotonic() - start, 3)

    try:
        for n in range(1, iterations + 1):
            started = time.monotonic()
            stage = run_dir / f'iteration-{n:02d}'
            stage.mkdir()
            source = stage / 'app'
            source.mkdir(mode=0o755)
            metrics = {}
            report = {'verdict': 'INVALID'}
            validation = {'passed': False}
            files = {}
            if not intact():
                status = 'BASELINE_CHANGED'
                break
            try:
                if n == 1 and initial is not None:
                    raw = json.dumps(
                        {
                            'files': {
                                f: (initial / f).read_text() for f in EXPECTED_FILES
                            }
                        }
                    )
                    metrics['coder_seconds'] = 0
                    metrics['seeded'] = True
                else:
                    raw, metrics['coder_seconds'] = await call(
                        'coder',
                        {
                            'specification': spec,
                            'current_files': previous,
                            'feedback': feedback,
                            'acceptance_tests': test_bytes.decode(),
                        },
                    )
                (stage / 'coder.txt').write_text(raw)
                files = candidate(raw)
            except (ValueError, SyntaxError, TypeError) as exc:
                validation = {
                    'passed': False,
                    'output': 'Candidate rejected: ' + str(exc),
                }
            if files:
                for filename, source_text in files.items():
                    candidate_path = source / filename
                    # Use the same UTF-8 bytes as the candidate checksum on every platform.
                    candidate_path.write_bytes(source_text.encode('utf-8'))
                    candidate_path.chmod(0o644)
                print('  docker: running protected acceptance tests', flush=True)
                t = time.monotonic()
                validation = await asyncio.to_thread(
                    validator, source, protected, image, expected
                )
                metrics['validation_seconds'] = round(time.monotonic() - t, 3)
                raw_review, metrics['reviewer_seconds'] = await call(
                    'reviewer',
                    {
                        'specification': spec,
                        'files': files,
                        'acceptance_tests': test_bytes.decode(),
                        'validation': validation,
                    },
                )
                (stage / 'reviewer.txt').write_text(raw_review)
                try:
                    report = parse(raw_review)
                except ValueError:
                    report = {'verdict': 'INVALID', 'raw': raw_review[:12000]}
            hashes = {f: digest(s.encode()) for f, s in files.items()}
            combined = digest(json.dumps(hashes, sort_keys=True).encode())
            stagnant = stagnant + 1 if combined == last_hash else 0
            last_hash = combined
            unchanged = intact() and all(
                digest((source / f).read_bytes()) == h for f, h in hashes.items()
            )
            accepted = (
                bool(files)
                and validation.get('passed') is True
                and review_pass(report, ids)
                and unchanged
            )
            status = (
                'AWAITING_HUMAN_APPROVAL'
                if accepted
                else (
                    'BASELINE_CHANGED'
                    if not unchanged
                    else (
                        'NO_PROGRESS'
                        if stagnant >= 2
                        else 'LIMIT_REACHED' if n == iterations else 'REPAIR'
                    )
                )
            )
            decision = {
                'status': status,
                'source_sha256': hashes,
                'requirements_sha256': digest(spec_bytes),
                'tests_sha256': digest(test_bytes),
                'model': model,
            }
            metrics['iteration_seconds'] = round(time.monotonic() - started, 3)
            for key, val in [
                ('validation', validation),
                ('review', report),
                ('decision', decision),
                ('metrics', metrics),
            ]:
                dump(stage / (key + '.json'), val)
            db.execute(
                'INSERT INTO iterations VALUES (?,?,?,?)',
                (n, status, metrics['iteration_seconds'], json.dumps(decision)),
            )
            db.commit()
            print(f'Iteration {n}: {status}', flush=True)
            if files:
                previous = files
            feedback = {'validation': validation, 'review': report}
            if status != 'REPAIR':
                break
    except Exception as exc:
        status = 'ERROR'
        dump(run_dir / 'error.json', {'type': type(exc).__name__, 'message': str(exc)})
        raise
    finally:
        dump(
            run_dir / 'status.json', {'status': status, 'iteration': n, 'model': model}
        )
        db.close()
    return status
