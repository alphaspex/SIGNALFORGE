import os

import psycopg2


def handle(inputs, transport):
    try:
        url = os.environ.get("DATABASE_URL")
        if not url:
            raise RuntimeError("DATABASE_URL not set")
        conn = psycopg2.connect(url, connect_timeout=3)
        try:
            cur = conn.cursor()
            try:
                cur.execute("SELECT 1")
                cur.fetchone()
            finally:
                cur.close()
        finally:
            conn.close()
        return {"status": "ok"}
    except Exception:
        return {
            "status": "error",
            "_response": {"status": 503, "body": {"status": "error"}},
        }
