import asyncio
import hashlib
import json
import re
import sqlite3
import subprocess
import time
from pathlib import Path


def unwrap(text, language):
    text = text.strip()
    match = re.fullmatch(r'```(?:'+language+r')?\s*\n(.*?)\n```', text, re.S)
    return match.group(1) if match else text


def digest(data):
    return hashlib.sha256(data).hexdigest()


def review_pass(report):
    if not isinstance(report, dict) or report.get('verdict') != 'PASS' or not isinstance(report.get('summary'), str):
        return False
    findings = report.get('findings')
    return isinstance(findings, list) and all(isinstance(f, dict) and f.get('severity') in ('LOW','MEDIUM') and all(isinstance(f.get(k),str) and f[k].strip() for k in ('requirement','evidence','recommendation')) for f in findings)


def validate(source, acceptance, image):
    # No host execution of generated code. Trusted image must already be installed.
    name = 'jarcode-validation-'+__import__('uuid').uuid4().hex
    cmd = ['docker','run','--rm','--name',name,'--pull=never','--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=64','--memory=512m','--memory-swap=512m','--cpus=2','--user=65534:65534','--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=16m','-v',str(source.resolve())+':/work/solution.py:ro','-v',str(acceptance.resolve())+':/work/test_solution.py:ro','-w','/work',image,'python','-B','-m','unittest','-v','test_solution']
    import tempfile
    # Bound captured output on disk by reading a tail; timeout and sandbox limits apply.
    with tempfile.TemporaryFile() as log:
        try:
            result = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, timeout=60)
            log.seek(max(0,log.tell()-16000))
            output=log.read().decode(errors='replace')
            return {'passed':result.returncode==0 and bool(re.search(r'Ran [1-9][0-9]* tests?',output)) and bool(re.search(r'(?m)^OK\s*$',output)), 'exit_code':result.returncode,'output':output}
        except (subprocess.TimeoutExpired,OSError) as exc:
            try: subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=10)
            except (OSError,subprocess.TimeoutExpired): pass
            return {'passed':False,'output':str(exc)}


async def run(spec_path, tests_path, run_dir, model, image, iterations, ask, validator=validate):
    run_dir.mkdir(parents=True,exist_ok=False)
    spec_bytes=spec_path.read_bytes(); test_bytes=tests_path.read_bytes()
    spec=json.loads(spec_bytes)
    baseline=run_dir/'requirements.json'; baseline.write_bytes(spec_bytes)
    # Private snapshot outside generated source directory.
    protected=run_dir/'test_solution.py'; protected.write_bytes(test_bytes)
    db=sqlite3.connect(run_dir/'history.sqlite')
    db.execute('CREATE TABLE iterations (n INTEGER PRIMARY KEY, source_hash TEXT, validation TEXT, review TEXT, decision TEXT, seconds REAL)')
    feedback={}; previous=''; stagnant=0; status='LIMIT_REACHED'
    try:
        for n in range(1,iterations+1):
            started=time.monotonic(); stage=run_dir/f'iteration-{n:02d}'; stage.mkdir()
            package={'specification':spec,'current_source':previous,'feedback':feedback,'acceptance_tests':test_bytes.decode()}
            prompt=json.dumps(package,ensure_ascii=False)
            # Conservative byte ceiling, not a tokenizer; reserves room for output/template.
            if len(prompt.encode())>100000: raise ValueError('Context package exceeds starter byte limit; decompose task')
            raw=await asyncio.wait_for(ask('coder',prompt,model),timeout=900)
            (stage/'coder.txt').write_text(raw)
            source=unwrap(raw,'python'); path=stage/'solution.py'; path.write_text(source); path.chmod(0o644)
            import ast
            try: ast.parse(source); validation=await asyncio.to_thread(validator,path,protected,image)
            except SyntaxError as exc: validation={'passed':False,'output':str(exc)}
            review_prompt=json.dumps({'specification':spec,'source':source,'acceptance_tests':test_bytes.decode(),'validation':validation},ensure_ascii=False)
            if len(review_prompt.encode())>100000: raise ValueError('Review package too large')
            raw_review=await asyncio.wait_for(ask('reviewer',review_prompt,model),timeout=900)
            (stage/'reviewer.txt').write_text(raw_review)
            try: report=json.loads(unwrap(raw_review,'json'))
            except ValueError: report={'verdict':'INVALID','raw':raw_review}
            unchanged=baseline.read_bytes()==spec_bytes and protected.read_bytes()==test_bytes and spec_path.read_bytes()==spec_bytes and tests_path.read_bytes()==test_bytes
            accepted=validation.get('passed') is True and review_pass(report) and unchanged
            stagnant=stagnant+1 if source==previous else 0
            status='AWAITING_HUMAN_APPROVAL' if accepted else 'BASELINE_CHANGED' if not unchanged else 'NO_PROGRESS' if stagnant>=2 else 'LIMIT_REACHED' if n==iterations else 'REPAIR'
            feedback={'validation':validation,'review':report}
            for key,value in [('validation',validation),('review',report),('decision',{'status':status,'source_sha256':digest(source.encode()),'requirements_sha256':digest(spec_bytes),'tests_sha256':digest(test_bytes)})]:
                (stage/(key+'.json')).write_text(json.dumps(value,indent=2))
            db.execute('INSERT INTO iterations VALUES (?,?,?,?,?,?)',(n,digest(source.encode()),json.dumps(validation),json.dumps(report),status,time.monotonic()-started)); db.commit()
            print(f'Iteration {n}: {status}',flush=True)
            previous=source
            if status!='REPAIR': break
        (run_dir/'status.json').write_text(json.dumps({'status':status,'iteration':n},indent=2))
        return status
    finally: db.close()
