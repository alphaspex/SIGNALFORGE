import os
import psycopg2
from psycopg2.extras import RealDictCursor


def handle(inputs, transport):
    try:
        conn = psycopg2.connect(os.environ['DATABASE_URL'], connect_timeout=5, cursor_factory=RealDictCursor)
        try:
            cur = conn.cursor()
            try:
                cur.execute('SELECT 1')
                cur.fetchone()
            finally:
                cur.close()
        finally:
            conn.close()
        return {'status': 'ok'}
    except Exception:
        return {
            'status': 'error',
            '_response': {'status': 503, 'body': {'status': 'error'}, 'headers': {}, 'cookies': []},
        }
