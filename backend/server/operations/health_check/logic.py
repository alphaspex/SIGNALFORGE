import os
import psycopg2


def handle(inputs, transport):
    try:
        conn = psycopg2.connect(os.environ['DATABASE_URL'], connect_timeout=5)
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
            '_response': {'status': 500, 'body': {'status': 'error'}, 'headers': {}, 'cookies': []},
        }
