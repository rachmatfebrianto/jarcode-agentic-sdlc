import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path('/work/app/app.py')

class Acceptance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / 'incidents.db'
        self.call('init')

    def call(self, *args, ok=True):
        p = subprocess.run([sys.executable, '-B', str(APP), '--db', str(self.db), *map(str,args)], capture_output=True, text=True, timeout=5, env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertTrue(p.stderr.strip())

    def add(self, title='Disk latency', service='db', severity='HIGH'):
        return self.call('add','--title',title,'--service',service,'--severity',severity)

    def test_init_idempotent(self):
        item=self.add(); self.call('init'); self.assertEqual(self.call('show',item['id']),item)
    def test_create_fields(self):
        a=self.add(); self.assertIsInstance(a['id'],int); self.assertEqual((a['title'],a['service'],a['severity'],a['status']),('Disk latency','db','HIGH','OPEN'))
    def test_persistence_order(self):
        a=self.add(); b=self.add('Other'); self.assertEqual([x['id'] for x in self.call('list')],[a['id'],b['id']])
    def test_empty(self):
        self.assertEqual(self.call('list'),[])
    def test_blank_title(self):
        self.call('add','--title','  ','--service','db','--severity','HIGH',ok=False); self.assertEqual(self.call('list'),[])
    def test_blank_service(self):
        self.call('add','--title','x','--service',' ','--severity','HIGH',ok=False)
    def test_invalid_severity(self):
        self.call('add','--title','x','--service','db','--severity','BOGUS',ok=False)
    def test_unknown(self):
        self.call('show',999,ok=False)
    def test_transitions(self):
        i=self.add()['id']; self.assertEqual(self.call('transition',i,'INVESTIGATING')['status'],'INVESTIGATING'); self.assertEqual(self.call('transition',i,'RESOLVED')['status'],'RESOLVED')
    def test_illegal_transition(self):
        i=self.add()['id']; self.call('transition',i,'RESOLVED',ok=False); self.assertEqual(self.call('show',i)['status'],'OPEN'); self.assertEqual(len(self.call('history',i)),1)
    def test_reopen_rejected(self):
        i=self.add()['id']; self.call('transition',i,'INVESTIGATING'); self.call('transition',i,'RESOLVED'); self.call('transition',i,'OPEN',ok=False)
    def test_filters(self):
        a=self.add(); b=self.add('Other','web'); c=self.add('Third'); self.call('transition',c['id'],'INVESTIGATING'); self.assertEqual([x['id'] for x in self.call('list','--service','db','--status','OPEN')],[a['id']])
    def test_notes_history(self):
        i=self.add()['id']; self.call('transition',i,'INVESTIGATING'); self.call('note',i,'--text','Checked logs'); h=self.call('history',i); self.assertEqual([(x['kind'],x['detail']) for x in h],[('CREATED','OPEN'),('STATUS','INVESTIGATING'),('NOTE','Checked logs')])
    def test_blank_note(self):
        i=self.add()['id']; self.call('note',i,'--text',' ',ok=False); self.assertEqual(len(self.call('history',i)),1)
    def test_unknown_note(self):
        self.call('note',999,'--text','x',ok=False)
    def test_summary(self):
        a=self.add(); self.add(); self.call('transition',a['id'],'INVESTIGATING'); self.assertEqual(self.call('summary'),{'OPEN':1,'INVESTIGATING':1,'RESOLVED':0})
    def test_sql_injection_literal(self):
        title="x'); DROP TABLE incidents; --"; a=self.add(title); self.assertEqual(self.call('show',a['id'])['title'],title); self.assertEqual(self.call('list','--service',"' OR 1=1 --"),[])
    def test_unknown_history(self):
        self.call('history',999,ok=False)
    def test_invalid_filter(self):
        self.call('list','--status','BOGUS',ok=False)

if __name__ == '__main__': unittest.main()
