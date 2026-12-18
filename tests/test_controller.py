import asyncio, hashlib, json, tempfile, unittest
from pathlib import Path
from lab.controller import candidate, review_pass, run

ROOT = Path(__file__).resolve().parents[1]
FILES = {'app.py': 'print(1)\n', 'incident_store.py': 'x=1\n'}


class ControllerTests(unittest.TestCase):
    # Accept a response with both expected source files.
    def test_candidate(self):
        self.assertEqual(candidate(json.dumps({'files': FILES})), FILES)

    # Reject paths outside the candidate directory.
    def test_path_rejection(self):
        with self.assertRaises(ValueError):
            candidate(json.dumps({'files': {'../app.py': 'x=1'}}))

    # Reject source that cannot be parsed.
    def test_syntax(self):
        with self.assertRaises(SyntaxError):
            candidate(json.dumps({'files': {**FILES, 'app.py': 'if'}}))

    # Reject a passing review with incomplete requirement coverage.
    def test_missing_requirement(self):
        self.assertFalse(
            review_pass(
                {
                    'verdict': 'PASS',
                    'summary': 'ok',
                    'requirements': {},
                    'findings': [],
                },
                ['R01'],
            )
        )

    # Run the controller with fake agents and a configurable validator.
    def exercise(self, fail_first=False, always_fail=False, review_fail=False):
        with tempfile.TemporaryDirectory() as d:
            calls = []
            count = 0

            # Return candidate source or a review for the requested role.
            async def ask(role, prompt, model):
                calls.append(role)
                if role == 'coder':
                    return json.dumps(
                        {
                            'files': {
                                **FILES,
                                'app.py': (
                                    f'print({len(calls)})'
                                    if fail_first
                                    else FILES['app.py']
                                ),
                            }
                        }
                    )
                return json.dumps(
                    {
                        'verdict': 'FAIL' if review_fail else 'PASS',
                        'summary': 'mock',
                        'requirements': {
                            f'R{i:02}': {'status': 'PASS', 'evidence': 'mock'}
                            for i in range(1, 10)
                        },
                        'findings': [],
                    }
                )

            # Return the configured validation result for this attempt.
            def validator(*args):
                nonlocal count
                count += 1
                return {'passed': not always_fail and (not fail_first or count > 1)}

            out = Path(d) / 'run'
            status = asyncio.run(
                run(
                    ROOT / 'example/requirements.json',
                    ROOT / 'example/test_app.py',
                    out,
                    'fake',
                    'fake',
                    5,
                    ask,
                    validator,
                )
            )
            return status, count

    # Stop after accepting the first candidate and wait for human approval.
    def test_success(self):
        self.assertEqual(self.exercise(), ('AWAITING_HUMAN_APPROVAL', 1))

    # Retry after validation fails and accept the next candidate.
    def test_repair(self):
        self.assertEqual(self.exercise(fail_first=True), ('AWAITING_HUMAN_APPROVAL', 2))

    # Stop when validation repeatedly rejects the same source.
    def test_validation_veto(self):
        self.assertEqual(self.exercise(always_fail=True), ('NO_PROGRESS', 3))

    # Stop when review repeatedly rejects the same source.
    def test_review_veto(self):
        self.assertEqual(self.exercise(review_fail=True), ('NO_PROGRESS', 3))

    # Check that staged UTF-8 and CRLF source matches the recorded digests.
    def test_candidate_files_match_recorded_checksums(self):
        files = {
            'app.py': 'print("café")\n',
            'incident_store.py': '# explicit CRLF\r\nx = 1\r\n',
        }

        # Return the byte-sensitive candidate or a passing review.
        async def ask(role, prompt, model):
            if role == 'coder':
                return json.dumps({'files': files})
            return json.dumps(
                {
                    'verdict': 'PASS',
                    'summary': 'mock',
                    'requirements': {
                        f'R{i:02}': {'status': 'PASS', 'evidence': 'mock'}
                        for i in range(1, 10)
                    },
                    'findings': [],
                }
            )

        # Compare the staged files against their original UTF-8 bytes.
        def validator(source, *args):
            for name, text in files.items():
                self.assertEqual((source / name).read_bytes(), text.encode('utf-8'))
            return {'passed': True}

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'run'
            status = asyncio.run(
                run(
                    ROOT / 'example/requirements.json',
                    ROOT / 'example/test_app.py',
                    output,
                    'fake',
                    'fake',
                    1,
                    ask,
                    validator,
                )
            )
            self.assertEqual(status, 'AWAITING_HUMAN_APPROVAL')
            decision = json.loads(
                (output / 'iteration-01/decision.json').read_text(encoding='utf-8')
            )
            self.assertEqual(
                decision['source_sha256'],
                {
                    name: hashlib.sha256(text.encode('utf-8')).hexdigest()
                    for name, text in files.items()
                },
            )
