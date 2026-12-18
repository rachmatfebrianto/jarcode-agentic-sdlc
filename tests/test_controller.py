import json
import tempfile
import unittest
from pathlib import Path
from lab.controller import run,review_pass,unwrap

class ControllerTests(unittest.IsolatedAsyncioTestCase):
    def test_fence(self): self.assertEqual(unwrap('```python\nx=1\n```','python'),'x=1')
    def test_bad_review(self): self.assertFalse(review_pass({'verdict':'PASS','summary':'ok','findings':[{'severity':'HIGH'}]}))
    async def scenario(self, validation, review, expected, count=2):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); spec=root/'spec.json'; spec.write_text('{}'); tests=root/'test.py'; tests.write_text('# trusted'); calls=[]
            async def ask(role,prompt,model):
                calls.append(role)
                return 'x=1' if role=='coder' else json.dumps(review)
            result=await run(spec,tests,root/'out','mock','mock',count,ask,lambda *a:validation)
            self.assertEqual(result,expected)
            self.assertEqual(calls[::2],['coder']*(len(calls)//2))
            return len(calls)
    async def test_pass(self):
        self.assertEqual(await self.scenario({'passed':True},{'verdict':'PASS','summary':'ok','findings':[]},'AWAITING_HUMAN_APPROVAL'),2)
    async def test_validation_veto(self):
        await self.scenario({'passed':False},{'verdict':'PASS','summary':'ok','findings':[]},'LIMIT_REACHED')
    async def test_reviewer_veto(self):
        await self.scenario({'passed':True},{'verdict':'FAIL','summary':'bad','findings':[]},'LIMIT_REACHED')
    async def test_stagnation(self):
        await self.scenario({'passed':False},{'verdict':'FAIL','summary':'bad','findings':[]},'NO_PROGRESS',5)
