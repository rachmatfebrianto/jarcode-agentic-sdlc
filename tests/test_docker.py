import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from lab.controller import validate

class DockerTests(unittest.TestCase):
    def test_command_and_success(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'solution.py'; source.touch()
            tests=Path(d)/'test_solution.py'; tests.touch()
            def fake(cmd, **kwargs):
                self.assertEqual(cmd[:2], ['docker','run'])
                for flag in ['--network=none','--read-only','--cap-drop=ALL','--memory-swap=512m','--pull=never','--user=65534:65534']:
                    self.assertIn(flag,cmd)
                self.assertIn(str(source)+':/work/solution.py:ro',cmd)
                self.assertIn(str(tests)+':/work/test_solution.py:ro',cmd)
                kwargs['stdout'].write(b'Ran 10 tests in 0.01s\n\nOK\n')
                return subprocess.CompletedProcess(cmd,0)
            with patch('lab.controller.subprocess.run',side_effect=fake):
                self.assertTrue(validate(source,tests,'python:3.11-slim')['passed'])
    def test_zero_tests_rejected(self):
        def fake(cmd, **kwargs):
            kwargs['stdout'].write(b'Ran 0 tests in 0.0s\n\nOK\n')
            return subprocess.CompletedProcess(cmd,0)
        with patch('lab.controller.subprocess.run',side_effect=fake):
            self.assertFalse(validate(Path('solution.py'),Path('test_solution.py'),'python:3.11-slim')['passed'])
    def test_timeout_cleanup(self):
        with patch('lab.controller.subprocess.run',side_effect=[subprocess.TimeoutExpired('docker',60),subprocess.CompletedProcess([],0)]) as mock:
            self.assertFalse(validate(Path('solution.py'),Path('test_solution.py'),'python:3.11-slim')['passed'])
            self.assertEqual(mock.call_args_list[1].args[0][:3],['docker','rm','-f'])
