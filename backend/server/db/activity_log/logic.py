import os
import psycopg2
import psycopg2.extras

_initialized = False


def _init(cur):
    global _initialized
    if _initialized:
        return
    cur.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id SERIAL PRIMARY KEY,
            actor_id INT,
            actor_email TEXT DEFAULT '',
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id INT,
            project_id INT,
            issue_id INT,
            old_values JSONB DEFAULT '{}',
            new_values JSONB DEFAULT '{}',
            summary TEXT DEFAULT '',
            created_at TIMESTAMPTZ DEFAULT NOW()
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_actor_id ON activity_log(actor_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_entity ON activity_log(entity_type, entity_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_project_id ON activity_log(project_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_issue_id ON activity_log(issue_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_action ON activity_log(action)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_created_at ON activity_log(created_at DESC)")
    _initialized = True


def _row(row):
    if row is None:
        return {}
    d = dict(row)
    if hasattr(d.get("created_at"), "isoformat"):
        d["created_at"] = d["created_at"].isoformat()
    return d


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            _init(cur)
            if action == "log_activity":
                cur.execute("""
                    INSERT INTO activity_log
                        (actor_id, actor_email, action, entity_type, entity_id, project_id, issue_id, old_values, new_values, summary)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    RETURNING id, created_at
                """, (
                    inputs.get("actor_id"),
                    inputs.get("actor_email") or "",
                    inputs.get("action"),
                    inputs.get("entity_type"),
                    inputs.get("entity_id"),
                    inputs.get("project_id"),
                    inputs.get("issue_id"),
                    psycopg2.extras.Json(inputs.get("old_values") or {}),
                    psycopg2.extras.Json(inputs.get("new_values") or {}),
                    inputs.get("summary") or "",
                ))
                row = cur.fetchone()
                conn.commit()
                created = row["created_at"]
                return {"id": row["id"], "created_at": created.isoformat() if hasattr(created, "isoformat") else str(created)}
            if action == "get_activity":
                cur.execute("SELECT * FROM activity_log WHERE id=%s", (inputs.get("id"),))
                row = cur.fetchone()
                conn.commit()
                return {"activity": _row(row)}
            if action == "list_activity":
                clauses, params = [], []
                for key in ("actor_id", "action", "entity_type", "entity_id", "project_id", "issue_id"):
                    if inputs.get(key) is not None:
                        clauses.append(f"{key}=%s")
                        params.append(inputs[key])
                where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
                limit = inputs.get("limit") if inputs.get("limit") is not None else 50
                offset = inputs.get("offset") if inputs.get("offset") is not None else 0
                cur.execute(f"SELECT COUNT(*) AS total FROM activity_log{where}", params)
                total = cur.fetchone()["total"]
                cur.execute(
                    f"SELECT * FROM activity_log{where} ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s",
                    params + [limit, offset],
                )
                rows = [_row(r) for r in cur.fetchall()]
                conn.commit()
                return {"activities": rows, "total": int(total)}
            return {"error": f"unknown action: {action}"}
    finally:
        conn.close()
