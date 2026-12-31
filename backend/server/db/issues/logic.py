import os
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor

_ready = False

def _init(cur):
    global _ready
    if _ready:
        return
    cols = """id TEXT PRIMARY KEY, project_id TEXT NOT NULL, title TEXT NOT NULL,
    description TEXT, status TEXT NOT NULL DEFAULT 'backlog'
    CHECK (status IN ('backlog','in_progress','review','done')),
    priority TEXT NOT NULL DEFAULT 'medium'
    CHECK (priority IN ('low','medium','high','urgent')),
    assignee_id TEXT, created_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()"""
    try:
        cur.execute(f"CREATE TABLE IF NOT EXISTS issues ({cols}, FOREIGN KEY (project_id) REFERENCES projects(id))")
    except Exception:
        cur.connection.rollback()
        cur.execute(f"CREATE TABLE IF NOT EXISTS issues ({cols})")
    for col, ddl in (("project_id", "TEXT"), ("title", "TEXT"), ("description", "TEXT"), ("status", "TEXT DEFAULT 'backlog'"), ("priority", "TEXT DEFAULT 'medium'"), ("assignee_id", "TEXT"), ("created_by", "TEXT"), ("created_at", "TIMESTAMPTZ DEFAULT now()"), ("updated_at", "TIMESTAMPTZ DEFAULT now()")):
        cur.execute(f"ALTER TABLE issues ADD COLUMN IF NOT EXISTS {col} {ddl}")
    for c in ("project_id", "status", "priority", "assignee_id"):
        cur.execute(f"CREATE INDEX IF NOT EXISTS idx_issues_{c} ON issues({c})")
    cur.connection.commit()
    _ready = True

def handle(inputs, transport):
    inputs = inputs or {}
    action = inputs.get("action") or (transport or {}).get("action")
    conn = psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=RealDictCursor)
    try:
        cur = conn.cursor()
        _init(cur)
        if action == "issues_create":
            row_id = inputs.get("id") or str(uuid.uuid4())
            cur.execute(
                "INSERT INTO issues (id,project_id,title,description,status,priority,assignee_id,created_by) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                (row_id, inputs["project_id"], inputs["title"], inputs.get("description"),
                 inputs.get("status") or "backlog", inputs.get("priority") or "medium",
                 inputs.get("assignee_id"), inputs.get("created_by")))
            row = dict(cur.fetchone())
            conn.commit()
            return {"issue": row}
        if action == "issues_get":
            cur.execute("SELECT * FROM issues WHERE id=%s", (inputs["id"],))
            r = cur.fetchone()
            return {"issue": dict(r) if r else None}
        if action == "issues_list":
            clauses, params = [], []
            for k in ("project_id", "status", "priority", "assignee_id"):
                if inputs.get(k) is not None:
                    clauses.append(f"{k}=%s")
                    params.append(inputs[k])
            if inputs.get("search"):
                clauses.append("(title ILIKE %s OR description ILIKE %s)")
                p = f"%{inputs['search']}%"
                params += [p, p]
            sql = "SELECT * FROM issues" + (f" WHERE {' AND '.join(clauses)}" if clauses else "") + " ORDER BY created_at DESC"
            cur.execute(sql, params)
            rows = [dict(r) for r in cur.fetchall()]
            return {"count": len(rows), "issues": rows}
        if action == "issues_update":
            fields = [k for k in ("project_id", "title", "description", "status", "priority", "assignee_id") if k in inputs]
            if fields:
                sets = ", ".join(f"{k}=%s" for k in fields)
                cur.execute(f"UPDATE issues SET {sets}, updated_at=now() WHERE id=%s RETURNING *",
                            [inputs[k] for k in fields] + [inputs["id"]])
            else:
                cur.execute("UPDATE issues SET updated_at=now() WHERE id=%s RETURNING *", (inputs["id"],))
            r = cur.fetchone()
            conn.commit()
            return {"issue": dict(r) if r else None}
        if action == "issues_delete":
            cur.execute("DELETE FROM issues WHERE id=%s", (inputs["id"],))
            deleted = cur.rowcount > 0
            conn.commit()
            return {"deleted": deleted, "id": inputs["id"]}
        return {"error": f"unknown action: {action}"}
    finally:
        conn.close()
