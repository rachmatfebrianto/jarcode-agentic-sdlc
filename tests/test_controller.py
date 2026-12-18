import asyncio,json,tempfile,unittest
from pathlib import Path
from lab.controller import candidate,review_pass,run
ROOT=Path(__file__).resolve().parents[1]
FILES={'app.py':'print(1)\n','incident_store.py':'x=1\n'}
class ControllerTests(unittest.TestCase):
    def test_candidate(self): self.assertEqual(candidate(json.dumps({'files':FILES})),FILES)
    def test_path_rejection(self):
        with self.assertRaises(ValueError): candidate(json.dumps({'files':{'../app.py':'x=1'}}))
    def test_syntax(self):
        with self.assertRaises(SyntaxError): candidate(json.dumps({'files':{**FILES,'app.py':'if'}}))
    def test_missing_requirement(self): self.assertFalse(review_pass({'verdict':'PASS','summary':'ok','requirements':{},'findings':[]},['R01']))
    def exercise(self,fail_first=False,always_fail=False,review_fail=False):
        with tempfile.TemporaryDirectory() as d:
            calls=[]; count=0
            async def ask(role,prompt,model):
                calls.append(role)
                if role=='coder': return json.dumps({'files':{**FILES,'app.py':f'print({len(calls)})' if fail_first else FILES['app.py']}})
                return json.dumps({'verdict':'FAIL' if review_fail else 'PASS','summary':'mock','requirements':{f'R{i:02}':{'status':'PASS','evidence':'mock'} for i in range(1,10)},'findings':[]})
            def validator(*args):
                nonlocal count
                count+=1; return {'passed':not always_fail and (not fail_first or count>1)}
            out=Path(d)/'run'; status=asyncio.run(run(ROOT/'example/requirements.json',ROOT/'example/test_app.py',out,'fake','fake',5,ask,validator)); return status,count
    def test_success(self): self.assertEqual(self.exercise(),('AWAITING_HUMAN_APPROVAL',1))
    def test_repair(self): self.assertEqual(self.exercise(fail_first=True),('AWAITING_HUMAN_APPROVAL',2))
    def test_validation_veto(self): self.assertEqual(self.exercise(always_fail=True),('NO_PROGRESS',3))
    def test_review_veto(self): self.assertEqual(self.exercise(review_fail=True),('NO_PROGRESS',3))
