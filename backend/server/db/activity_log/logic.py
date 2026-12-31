import os
import psycopg2
import psycopg2.extras
from psycopg2.extras import RealDictCursor, Json

_initialized = False

def _conn():
    return psycopg2.connect(os.environ.get('DATABASE_URL', ''), cursor_factory=RealDictCursor)

def _init(cur):
    global _initialized
    if _initialized:
        return
    cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            actor_id UUID,
            actor_email TEXT,
            entity_type TEXT NOT NULL,
            entity_id UUID,
            action TEXT NOT NULL,
            old_values JSONB NOT NULL DEFAULT '{}'::jsonb,
            new_values JSONB NOT NULL DEFAULT '{}'::jsonb,
            summary TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    for stmt in [
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS actor_id UUID",
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS actor_email TEXT",
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS entity_type TEXT",
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS entity_id UUID",
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS action TEXT",
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS old_values JSONB NOT NULL DEFAULT '{}'::jsonb",
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS new_values JSONB NOT NULL DEFAULT '{}'::jsonb",
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS summary TEXT NOT NULL DEFAULT ''",
        "ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now()",
        "CREATE INDEX IF NOT EXISTS idx_activity_log_entity ON activity_log(entity_type, entity_id)",
        "CREATE INDEX IF NOT EXISTS idx_activity_log_actor ON activity_log(actor_id)",
        "CREATE INDEX IF NOT EXISTS idx_activity_log_created ON activity_log(created_at DESC)",
    ]:
        cur.execute(stmt)
    # Add FK to users(id) only if users table exists and constraint missing
    cur.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_tables WHERE tablename='users')
               AND NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='activity_log_actor_id_fkey') THEN
                BEGIN
                    ALTER TABLE activity_log ADD CONSTRAINT activity_log_actor_id_fkey
                        FOREIGN KEY (actor_id) REFERENCES users(id) ON DELETE SET NULL;
                EXCEPTION WHEN OTHERS THEN NULL;
                END;
            END IF;
        END $$;
    """)
    _initialized = True

def _norm(row):
    if row is None:
        return None
    r = dict(row)
    for k in ('id', 'actor_id', 'entity_id'):
        if r.get(k) is not None:
            r[k] = str(r[k])
    if r.get('created_at') is not None and hasattr(r['created_at'], 'isoformat'):
        r['created_at'] = r['created_at'].isoformat()
    for k in ('old_values', 'new_values'):
        if r.get(k) is None:
            r[k] = {}
        elif isinstance(r[k], str):
            try:
                import json as _j
                r[k] = _j.loads(r[k])
            except Exception:
                r[k] = {}
    if r.get('summary') is None:
        r['summary'] = ''
    return r

def _limit_offset(inputs):
    try:
        limit = int(inputs.get('limit') or 50)
    except Exception:
        limit = 50
    try:
        offset = int(inputs.get('offset') or 0)
    except Exception:
        offset = 0
    return max(1, min(limit, 200)), max(0, offset)

def handle(inputs, transport):
    inputs = inputs or {}
    action = inputs.get('action') or (transport or {}).get('action')
    conn = _conn()
    try:
        cur = conn.cursor()
        _init(cur)
        conn.commit()
        if action == 'create_activity':
            old_v = inputs.get('old_values') if isinstance(inputs.get('old_values'), dict) else {}
            new_v = inputs.get('new_values') if isinstance(inputs.get('new_values'), dict) else {}
            cur.execute("""
                INSERT INTO activity_log (entity_type, action, entity_id, actor_id, actor_email, old_values, new_values, summary)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
            """, (inputs.get('entity_type'), inputs.get('action'),
                  inputs.get('entity_id') or None, inputs.get('actor_id') or None,
                  inputs.get('actor_email'), Json(old_v), Json(new_v),
                  inputs.get('summary') or ''))
            row = _norm(cur.fetchone())
            conn.commit()
            return row
        elif action == 'get_activity':
            cur.execute("SELECT * FROM activity_log WHERE id=%s", (inputs.get('id'),))
            row = _norm(cur.fetchone())
            return {"found": row is not None, "activity": row} if row else {"found": False}
        elif action == 'list_activity':
            limit, offset = _limit_offset(inputs)
            clauses, params = [], []
            for field in ('entity_type', 'entity_id', 'actor_id', 'action'):
                if inputs.get(field):
                    clauses.append(f"{field}=%s")
                    params.append(inputs[field])
            where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
            cur.execute(f"SELECT * FROM activity_log{where} ORDER BY created_at DESC LIMIT %s OFFSET %s", (*params, limit, offset))
            rows = [_norm(r) for r in cur.fetchall()]
            return {"activities": rows, "count": len(rows)}
        elif action == 'list_by_entity':
            limit, offset = _limit_offset(inputs)
            cur.execute("""
                SELECT * FROM activity_log WHERE entity_type=%s AND entity_id=%s
                ORDER BY created_at DESC LIMIT %s OFFSET %s
            """, (inputs.get('entity_type'), inputs.get('entity_id'), limit, offset))
            rows = [_norm(r) for r in cur.fetchall()]
            return {"activities": rows, "count": len(rows)}
        elif action == 'delete_activity':
            cur.execute("DELETE FROM activity_log WHERE id=%s", (inputs.get('id'),))
            deleted = cur.rowcount > 0
            conn.commit()
            return {"success": True, "deleted": deleted}
        else:
            return {"success": False, "error": f"unknown action: {action}"}
    finally:
        conn.close()
