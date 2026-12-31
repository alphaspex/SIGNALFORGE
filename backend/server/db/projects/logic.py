import os
import psycopg2
import psycopg2.extras

def _conn():
    url = os.environ.get('DATABASE_URL', '')
    return psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)

def _init(cur):
    cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    try:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                key text NOT NULL UNIQUE,
                name text NOT NULL,
                description text DEFAULT '',
                owner_id uuid REFERENCES users(id),
                archived bool DEFAULT false,
                created_at timestamptz DEFAULT now(),
                updated_at timestamptz DEFAULT now()
            )
        """)
    except Exception:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                key text NOT NULL UNIQUE,
                name text NOT NULL,
                description text DEFAULT '',
                owner_id uuid,
                archived bool DEFAULT false,
                created_at timestamptz DEFAULT now(),
                updated_at timestamptz DEFAULT now()
            )
        """)
    cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS description text DEFAULT ''")
    cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS archived bool DEFAULT false")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_projects_owner_id ON projects(owner_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_projects_archived ON projects(archived)")

def handle(inputs, transport=None):
    inputs = inputs or {}
    action = inputs.get('action') or (transport or {}).get('action')
    conn = _conn()
    try:
        cur = conn.cursor()
        _init(cur)
        conn.commit()
        if action == 'create_project':
            cur.execute(
                "INSERT INTO projects (key, name, description, owner_id) VALUES (%s,%s,%s,%s) RETURNING *",
                (inputs.get('key'), inputs.get('name'), inputs.get('description') or '', inputs.get('owner_id') or None),
            )
            row = cur.fetchone()
            conn.commit()
            return {"project": dict(row) if row else {}}
        if action == 'get_project':
            cur.execute("SELECT * FROM projects WHERE id=%s", (inputs.get('id'),))
            row = cur.fetchone()
            return {"project": dict(row) if row else {}}
        if action == 'list_projects':
            clauses, params = [], []
            if inputs.get('owner_id') is not None:
                clauses.append("owner_id=%s"); params.append(inputs.get('owner_id'))
            if inputs.get('archived') is not None:
                clauses.append("archived=%s"); params.append(inputs.get('archived'))
            if inputs.get('search'):
                clauses.append("(key ILIKE %s OR name ILIKE %s OR description ILIKE %s)")
                s = f"%{inputs.get('search')}%"; params.extend([s, s, s])
            sql = "SELECT * FROM projects"
            if clauses:
                sql += " WHERE " + " AND ".join(clauses)
            sql += " ORDER BY created_at DESC"
            cur.execute(sql, params)
            return {"projects": [dict(r) for r in cur.fetchall()]}
        if action == 'update_project':
            fields, params = [], []
            for col in ('key', 'name', 'description', 'archived'):
                if col in inputs and inputs.get(col) is not None:
                    fields.append(f"{col}=%s"); params.append(inputs.get(col))
            if fields:
                params.append(inputs.get('id'))
                cur.execute(f"UPDATE projects SET {', '.join(fields)}, updated_at=now() WHERE id=%s RETURNING *", params)
                row = cur.fetchone()
                conn.commit()
                if row:
                    return {"project": dict(row)}
            cur.execute("SELECT * FROM projects WHERE id=%s", (inputs.get('id'),))
            row = cur.fetchone()
            return {"project": dict(row) if row else {}}
        if action == 'delete_project':
            cur.execute("DELETE FROM projects WHERE id=%s", (inputs.get('id'),))
            conn.commit()
            return {"success": cur.rowcount > 0}
        return {"error": f"unknown action: {action}"}
    finally:
        conn.close()
