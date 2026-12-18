import sqlite3
from contextlib import contextmanager
from typing import List, Dict, Any, Optional

class IncidentNotFoundError(Exception):
    pass

class InvalidStatusError(Exception):
    pass

class InvalidSeverityError(Exception):
    pass

class BlankFieldError(Exception):
    pass

class InvalidNoteError(Exception):
    pass

class IncidentStore:
    def __init__(self, db_path: str):
        self.db_path = db_path

    @contextmanager
    def get_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_db(self):
        with self.get_db() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    service TEXT NOT NULL,
                    severity TEXT NOT NULL CHECK(severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
                    status TEXT NOT NULL CHECK(status IN ('OPEN', 'INVESTIGATING', 'RESOLVED')) DEFAULT 'OPEN'
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_id INTEGER NOT NULL,
                    kind TEXT NOT NULL CHECK(kind IN ('CREATED', 'STATUS', 'NOTE')),
                    detail TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (incident_id) REFERENCES incidents (id) ON DELETE CASCADE
                )
            ''')
            conn.commit()

    def create_incident(self, title: str, service: str, severity: str) -> Dict[str, Any]:
        if not title.strip():
            raise BlankFieldError('Title cannot be blank')
        if not service.strip():
            raise BlankFieldError('Service cannot be blank')
        if severity not in ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL'):
            raise InvalidSeverityError('Invalid severity')

        with self.get_db() as conn:
            cursor = conn.execute('''
                INSERT INTO incidents (title, service, severity)
                VALUES (?, ?, ?)
            ''', (title, service, severity))
            incident_id = cursor.lastrowid
            
            # Record creation event
            conn.execute('''
                INSERT INTO events (incident_id, kind, detail)
                VALUES (?, ?, ?)
            ''', (incident_id, 'CREATED', 'OPEN'))
            
            conn.commit()
            
            return self._get_incident_by_id(incident_id)

    def list_incidents(self, status: Optional[str] = None, service: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.get_db() as conn:
            query = '''
                SELECT * FROM incidents
                WHERE (? IS NULL OR status = ?)
                AND (? IS NULL OR service = ?)
                ORDER BY id ASC
            '''
            cursor = conn.execute(query, (status, status, service, service))
            return [dict(row) for row in cursor.fetchall()]

    def get_incident(self, incident_id: int) -> Dict[str, Any]:
        with self.get_db() as conn:
            cursor = conn.execute('SELECT * FROM incidents WHERE id = ?', (incident_id,))
            row = cursor.fetchone()
            if not row:
                raise IncidentNotFoundError(f'Incident {incident_id} not found')
            return dict(row)

    def _get_incident_by_id(self, incident_id: int) -> Dict[str, Any]:
        with self.get_db() as conn:
            cursor = conn.execute('SELECT * FROM incidents WHERE id = ?', (incident_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def transition_incident(self, incident_id: int, status: str) -> Dict[str, Any]:
        valid_transitions = {
            'OPEN': ['INVESTIGATING'],
            'INVESTIGATING': ['RESOLVED'],
            'RESOLVED': []
        }

        with self.get_db() as conn:
            # Get current status
            cursor = conn.execute('SELECT status FROM incidents WHERE id = ?', (incident_id,))
            row = cursor.fetchone()
            if not row:
                raise IncidentNotFoundError(f'Incident {incident_id} not found')
            current_status = row['status']
            
            # Check if transition is valid
            if status not in valid_transitions[current_status]:
                raise InvalidStatusError('Invalid status transition')
            
            # Update status
            conn.execute('UPDATE incidents SET status = ? WHERE id = ?', (status, incident_id))
            
            # Record event
            conn.execute('''
                INSERT INTO events (incident_id, kind, detail)
                VALUES (?, ?, ?)
            ''', (incident_id, 'STATUS', status))
            
            conn.commit()
            return self._get_incident_by_id(incident_id)

    def add_note(self, incident_id: int, text: str) -> Dict[str, Any]:
        if not text.strip():
            raise InvalidNoteError('Note text cannot be blank')
        
        with self.get_db() as conn:
            # Check if incident exists
            cursor = conn.execute('SELECT id FROM incidents WHERE id = ?', (incident_id,))
            if not cursor.fetchone():
                raise IncidentNotFoundError(f'Incident {incident_id} not found')
            
            # Add note event
            conn.execute('''
                INSERT INTO events (incident_id, kind, detail)
                VALUES (?, ?, ?)
            ''', (incident_id, 'NOTE', text))
            
            conn.commit()
            return {'kind': 'NOTE', 'detail': text}

    def get_history(self, incident_id: int) -> List[Dict[str, Any]]:
        with self.get_db() as conn:
            cursor = conn.execute('''
                SELECT kind, detail FROM events WHERE incident_id = ? ORDER BY timestamp ASC
            ''', (incident_id,))
            rows = cursor.fetchall()
            if not rows:
                raise IncidentNotFoundError(f'Incident {incident_id} not found')
            return [{'kind': row['kind'], 'detail': row['detail']} for row in rows]

    def get_summary(self) -> Dict[str, int]:
        with self.get_db() as conn:
            cursor = conn.execute('''
                SELECT status, COUNT(*) as count FROM incidents GROUP BY status
            ''')
            counts = {row['status']: row['count'] for row in cursor.fetchall()}
            
            # Ensure all statuses are present
            summary = {'OPEN': 0, 'INVESTIGATING': 0, 'RESOLVED': 0}
            summary.update(counts)
            return summary
