import os
import psycopg2
from psycopg2.extras import RealDictCursor

def handle(inputs, transport):
    action = transport.get('action') or inputs.get('action')
    conn = psycopg2.connect(os.environ.get('DATABASE_URL'))
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS replies (
                        id SERIAL PRIMARY KEY,
                        email_id INTEGER REFERENCES emails(id) ON DELETE CASCADE,
                        prospect_email TEXT NOT NULL,
                        body TEXT NOT NULL,
                        received_at TIMESTAMPTZ DEFAULT NOW(),
                        status TEXT DEFAULT 'unread',
                        handoff_to_human BOOLEAN DEFAULT FALSE,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    )
                """)
                if action == 'create':
                    cur.execute("""
                        INSERT INTO replies (email_id, prospect_email, body, received_at, status, handoff_to_human)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING id, email_id, prospect_email, body, received_at, status, handoff_to_human, created_at
                    """, (
                        inputs.get('email_id'),
                        inputs.get('prospect_email'),
                        inputs.get('body'),
                        inputs.get('received_at'),
                        inputs.get('status', 'unread'),
                        inputs.get('handoff_to_human', False)
                    ))
                    return dict(cur.fetchone())
                elif action == 'read':
                    cur.execute("""
                        SELECT id, email_id, prospect_email, body, received_at, status, handoff_to_human, created_at
                        FROM replies WHERE id = %s
                    """, (inputs.get('id'),))
                    row = cur.fetchone()
                    return dict(row) if row else None
                elif action == 'update':
                    cur.execute("""
                        UPDATE replies
                        SET email_id = %s, prospect_email = %s, body = %s, received_at = %s, status = %s, handoff_to_human = %s
                        WHERE id = %s
                        RETURNING id, email_id, prospect_email, body, received_at, status, handoff_to_human, created_at
                    """, (
                        inputs.get('email_id'),
                        inputs.get('prospect_email'),
                        inputs.get('body'),
                        inputs.get('received_at'),
                        inputs.get('status'),
                        inputs.get('handoff_to_human'),
                        inputs.get('id')
                    ))
                    row = cur.fetchone()
                    return dict(row) if row else None
                elif action == 'list':
                    cur.execute("""
                        SELECT id, email_id, prospect_email, body, received_at, status, handoff_to_human, created_at
                        FROM replies ORDER BY created_at DESC
                    """)
                    return [dict(r) for r in cur.fetchall()]
                else:
                    return {'error': 'unknown action'}
    finally:
        conn.close()
