import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor

def get_connection():
    return psycopg2.connect(os.environ.get('DATABASE_URL'))

def init_schema(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sources (
                id SERIAL PRIMARY KEY,
                company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
                url TEXT NOT NULL,
                quote TEXT,
                credibility TEXT,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)
    conn.commit()

def action_create(conn, inputs):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            INSERT INTO sources (company_id, url, quote, credibility)
            VALUES (%s, %s, %s, %s)
            RETURNING id, company_id, url, quote, credibility, created_at
        """, (inputs.get('company_id'), inputs.get('url'), inputs.get('quote'), inputs.get('credibility')))
        row = cur.fetchone()
    conn.commit()
    return dict(row) if row else None

def action_read(conn, inputs):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT id, company_id, url, quote, credibility, created_at
            FROM sources
            WHERE id = %s
        """, (inputs.get('id'),))
        row = cur.fetchone()
    return dict(row) if row else None

def action_update(conn, inputs):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            UPDATE sources
            SET company_id = COALESCE(%s, company_id),
                url = COALESCE(%s, url),
                quote = COALESCE(%s, quote),
                credibility = COALESCE(%s, credibility)
            WHERE id = %s
            RETURNING id, company_id, url, quote, credibility, created_at
        """, (inputs.get('company_id'), inputs.get('url'), inputs.get('quote'), inputs.get('credibility'), inputs.get('id')))
        row = cur.fetchone()
    conn.commit()
    return dict(row) if row else None

def action_delete(conn, inputs):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM sources WHERE id = %s", (inputs.get('id'),))
    conn.commit()
    return {"deleted": cur.rowcount > 0}

def action_list(conn, inputs):
    limit = int(inputs.get('limit', 50))
    offset = int(inputs.get('offset', 0))
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT id, company_id, url, quote, credibility, created_at
            FROM sources
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """, (limit, offset))
        rows = cur.fetchall()
    return [dict(r) for r in rows]

def handle(inputs, transport):
    action = transport.get('action') or inputs.get('action')
    conn = get_connection()
    try:
        init_schema(conn)
        if action == 'create':
            return action_create(conn, inputs)
        elif action == 'read':
            return action_read(conn, inputs)
        elif action == 'update':
            return action_update(conn, inputs)
        elif action == 'delete':
            return action_delete(conn, inputs)
        elif action == 'list':
            return action_list(conn, inputs)
        else:
            return {"error": f"Unknown action: {action}"}
    finally:
        conn.close()
