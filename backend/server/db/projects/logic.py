import os
import psycopg2
import psycopg2.extras

COLS = "id, key, name, description, created_by, archived, created_at"

def _init(cur):
    cur.execute("SELECT to_regclass('public.users') AS t")
    has_users = cur.fetchone()["t"] is not None
    fk = " REFERENCES users(id) ON DELETE SET NULL" if has_users else ""
    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS projects (
            id SERIAL PRIMARY KEY,
            key TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            created_by INTEGER{fk},
            archived BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_projects_key ON projects(key)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_projects_archived ON projects(archived)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_projects_created_by ON projects(created_by)")

def _row(r):
    if not r:
        return {}
    d = dict(r)
    if hasattr(d.get('created_at'), 'isoformat'):
        d['created_at'] = d['created_at'].isoformat()
    return d

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            _init(cur)
            if action == "create_project":
                cur.execute(
                    "INSERT INTO projects (key, name, description, created_by) VALUES (%s,%s,%s,%s) RETURNING " + COLS,
                    (inputs["key"], inputs["name"], inputs.get("description") or "", inputs.get("created_by")),
                )
                row = _row(cur.fetchone())
                conn.commit()
                return row
            if action == "get_project":
                if inputs.get("id") is not None:
                    cur.execute("SELECT " + COLS + " FROM projects WHERE id=%s", (inputs["id"],))
                elif inputs.get("key") is not None:
                    cur.execute("SELECT " + COLS + " FROM projects WHERE key=%s", (inputs["key"],))
                else:
                    return {}
                row = _row(cur.fetchone())
                conn.commit()
                return row
            if action == "list_projects":
                clauses, params = [], []
                if inputs.get("archived") is not None:
                    clauses.append("archived=%s"); params.append(inputs["archived"])
                if inputs.get("search"):
                    clauses.append("(name ILIKE %s OR key ILIKE %s OR description ILIKE %s)")
                    p = "%" + inputs["search"] + "%"; params += [p, p, p]
                sql = "SELECT " + COLS + " FROM projects"
                if clauses:
                    sql += " WHERE " + " AND ".join(clauses)
                sql += " ORDER BY created_at DESC, id DESC"
                cur.execute(sql, params)
                rows = [_row(r) for r in cur.fetchall()]
                conn.commit()
                return {"projects": rows}
            if action == "update_project":
                sets, params = [], []
                for f in ("key", "name", "description", "archived"):
                    if inputs.get(f) is not None:
                        sets.append(f + "=%s"); params.append(inputs[f])
                if not sets:
                    cur.execute("SELECT " + COLS + " FROM projects WHERE id=%s", (inputs["id"],))
                    return _row(cur.fetchone())
                params.append(inputs["id"])
                cur.execute("UPDATE projects SET " + ", ".join(sets) + " WHERE id=%s RETURNING " + COLS, params)
                row = _row(cur.fetchone()); conn.commit(); return row
            if action == "archive_project":
                archived = inputs.get("archived")
                if archived is None:
                    archived = True
                cur.execute("UPDATE projects SET archived=%s WHERE id=%s RETURNING " + COLS, (archived, inputs["id"]))
                row = _row(cur.fetchone()); conn.commit(); return row
            if action == "delete_project":
                cur.execute("DELETE FROM projects WHERE id=%s RETURNING id", (inputs["id"],))
                r = cur.fetchone(); conn.commit()
                return {"deleted": r is not None, "id": inputs["id"]}
            return {"error": "unknown action: %s" % action}
    finally:
        conn.close()
