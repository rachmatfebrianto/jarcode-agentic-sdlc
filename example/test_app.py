import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

APP = Path('/work/app/app.py')


class Acceptance(unittest.TestCase):
    # Create and initialize a temporary database for the test.
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / 'incidents.db'
        self.call('init')

    # Run a CLI command and check its expected outcome.
    def call(self, *args, ok=True):
        p = subprocess.run(
            [sys.executable, '-B', str(APP), '--db', str(self.db), *map(str, args)],
            capture_output=True,
            text=True,
            timeout=5,
            env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
        )
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertTrue(p.stderr.strip())

    # Add an incident with defaults that tests can override.
    def add(self, title='Disk latency', service='db', severity='HIGH'):
        return self.call(
            'add', '--title', title, '--service', service, '--severity', severity
        )

    # Confirm that reinitializing preserves existing incidents.
    def test_init_idempotent(self):
        item = self.add()
        self.call('init')
        self.assertEqual(self.call('show', item['id']), item)

    # Check the fields and initial status of a new incident.
    def test_create_fields(self):
        a = self.add()
        self.assertIsInstance(a['id'], int)
        self.assertEqual(
            (a['title'], a['service'], a['severity'], a['status']),
            ('Disk latency', 'db', 'HIGH', 'OPEN'),
        )

    # Confirm that saved incidents are listed in creation order.
    def test_persistence_order(self):
        a = self.add()
        b = self.add('Other')
        self.assertEqual([x['id'] for x in self.call('list')], [a['id'], b['id']])

    # Expect an empty list for a new database.
    def test_empty(self):
        self.assertEqual(self.call('list'), [])

    # Reject a blank title without creating an incident.
    def test_blank_title(self):
        self.call(
            'add', '--title', '  ', '--service', 'db', '--severity', 'HIGH', ok=False
        )
        self.assertEqual(self.call('list'), [])

    # Reject a blank service name.
    def test_blank_service(self):
        self.call(
            'add', '--title', 'x', '--service', ' ', '--severity', 'HIGH', ok=False
        )

    # Reject an unknown severity.
    def test_invalid_severity(self):
        self.call(
            'add', '--title', 'x', '--service', 'db', '--severity', 'BOGUS', ok=False
        )

    # Report an error when showing a missing incident.
    def test_unknown(self):
        self.call('show', 999, ok=False)

    # Check the allowed transitions to investigating and resolved.
    def test_transitions(self):
        i = self.add()['id']
        self.assertEqual(
            self.call('transition', i, 'INVESTIGATING')['status'], 'INVESTIGATING'
        )
        self.assertEqual(self.call('transition', i, 'RESOLVED')['status'], 'RESOLVED')

    # Reject an invalid transition and preserve the status and history.
    def test_illegal_transition(self):
        i = self.add()['id']
        self.call('transition', i, 'RESOLVED', ok=False)
        self.assertEqual(self.call('show', i)['status'], 'OPEN')
        self.assertEqual(len(self.call('history', i)), 1)

    # Reject reopening a resolved incident.
    def test_reopen_rejected(self):
        i = self.add()['id']
        self.call('transition', i, 'INVESTIGATING')
        self.call('transition', i, 'RESOLVED')
        self.call('transition', i, 'OPEN', ok=False)

    # Apply service and status filters together.
    def test_filters(self):
        a = self.add()
        b = self.add('Other', 'web')
        c = self.add('Third')
        self.call('transition', c['id'], 'INVESTIGATING')
        self.assertEqual(
            [x['id'] for x in self.call('list', '--service', 'db', '--status', 'OPEN')],
            [a['id']],
        )

    # Check creation, status, and note entries in incident history.
    def test_notes_history(self):
        i = self.add()['id']
        self.call('transition', i, 'INVESTIGATING')
        self.call('note', i, '--text', 'Checked logs')
        h = self.call('history', i)
        self.assertEqual(
            [(x['kind'], x['detail']) for x in h],
            [
                ('CREATED', 'OPEN'),
                ('STATUS', 'INVESTIGATING'),
                ('NOTE', 'Checked logs'),
            ],
        )

    # Reject an empty note without adding a history entry.
    def test_blank_note(self):
        i = self.add()['id']
        self.call('note', i, '--text', ' ', ok=False)
        self.assertEqual(len(self.call('history', i)), 1)

    # Reject a note for an incident that does not exist.
    def test_unknown_note(self):
        self.call('note', 999, '--text', 'x', ok=False)

    # Count incidents by status.
    def test_summary(self):
        a = self.add()
        self.add()
        self.call('transition', a['id'], 'INVESTIGATING')
        self.assertEqual(
            self.call('summary'), {'OPEN': 1, 'INVESTIGATING': 1, 'RESOLVED': 0}
        )

    # Check that SQL-like input is treated as literal text.
    def test_sql_injection_literal(self):
        title = "x'); DROP TABLE incidents; --"
        a = self.add(title)
        self.assertEqual(self.call('show', a['id'])['title'], title)
        self.assertEqual(self.call('list', '--service', "' OR 1=1 --"), [])

    # Report an error when reading history for a missing incident.
    def test_unknown_history(self):
        self.call('history', 999, ok=False)

    # Reject an unknown status filter.
    def test_invalid_filter(self):
        self.call('list', '--status', 'BOGUS', ok=False)


if __name__ == '__main__':
    unittest.main()
