import os
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor

def _conn():
    return psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=RealDictCursor)

def _init(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            key TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            archived BOOLEAN NOT NULL DEFAULT FALSE,
            created_by TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS description TEXT")
    cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS archived BOOLEAN NOT NULL DEFAULT FALSE")
    cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS created_by TEXT")
    cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now()")
    cur.execute("ALTER TABLE projects ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now()")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_projects_key ON projects(key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_projects_archived ON projects(archived)")

def handle(inputs, transport):
    inputs = inputs or {}
    action = inputs.get("action") or (transport or {}).get("action")
    conn = _conn()
    try:
        with conn.cursor() as cur:
            _init(cur)
            if action == "create":
                pid = str(uuid.uuid4())
                cur.execute(
                    "INSERT INTO projects (id, key, name, description, archived, created_by) VALUES (%s,%s,%s,%s,FALSE,%s) RETURNING *",
                    (pid, inputs.get("key"), inputs.get("name"), inputs.get("description"), inputs.get("created_by")),
                )
                row = dict(cur.fetchone())
                conn.commit()
                return {"project": row}
            if action == "get":
                cur.execute("SELECT * FROM projects WHERE id=%s", (inputs.get("id"),))
                row = cur.fetchone()
                conn.commit()
                return {"project": dict(row) if row else {}}
            if action == "list":
                clauses = []
                params = []
                if inputs.get("archived") is not None:
                    clauses.append("archived=%s")
                    params.append(inputs.get("archived"))
                search = inputs.get("search")
                if search:
                    clauses.append("(key ILIKE %s OR name ILIKE %s OR COALESCE(description,'') ILIKE %s)")
                    like = f"%{search}%"
                    params.extend([like, like, like])
                sql = "SELECT * FROM projects"
                if clauses:
                    sql += " WHERE " + " AND ".join(clauses)
                sql += " ORDER BY created_at DESC, key ASC"
                cur.execute(sql, params)
                rows = [dict(r) for r in cur.fetchall()]
                conn.commit()
                return {"count": len(rows), "projects": rows}
            if action == "update":
                fields = []
                params = []
                for col in ("key", "name", "description", "archived"):
                    if inputs.get(col) is not None:
                        fields.append(f"{col}=%s")
                        params.append(inputs.get(col))
                fields.append("updated_at=now()")
                params.append(inputs.get("id"))
                cur.execute(f"UPDATE projects SET {', '.join(fields)} WHERE id=%s RETURNING *", params)
                row = cur.fetchone()
                conn.commit()
                return {"project": dict(row) if row else {}}
            if action == "delete":
                cur.execute("DELETE FROM projects WHERE id=%s", (inputs.get("id"),))
                success = cur.rowcount > 0
                conn.commit()
                return {"success": success}
            raise ValueError(f"Unknown action: {action}")
    finally:
        conn.close()
