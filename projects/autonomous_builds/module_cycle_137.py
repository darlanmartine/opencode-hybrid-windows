# Auto-built by Strata Autonomous Daemon | Cycle #137
import sqlite3
from contextlib import contextmanager

class WebhookEventStore:
    def __init__(self):
        self.conn = sqlite3.connect(':memory:')
        self.create_table()

    def create_table(self):
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                data TEXT NOT NULL
            )
        ''')

    @contextmanager
    def cursor(self):
        cursor = self.conn.cursor()
        try:
            yield cursor
        finally:
            cursor.close()

    def add_event(self, event_id, data):
        with self.cursor() as cursor:
            cursor.execute('''
                INSERT OR IGNORE INTO events (event_id, data)
                VALUES (?, ?)
            ''', (event_id, data))

    def get_event(self, event_id):
        with self.cursor() as cursor:
            cursor.execute('SELECT data FROM events WHERE event_id = ?', (event_id,))
            result = cursor.fetchone()
            return result[0] if result else None

if __name__ == "__main__":
    store = WebhookEventStore()
    store.add_event('123', 'Event 1')
    store.add_event('123', 'Event 1 (duplicate)')
    assert store.get_event('123') == 'Event 1'
    store.add_event('456', 'Event 2')
    assert store.get_event('456') == 'Event 2'
