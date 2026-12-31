import os
import uuid
import psycopg2
import psycopg2.extras

def _init(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id TEXT PRIMARY KEY,
            actor_id TEXT,
            action TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT,
            issue_id TEXT,
            project_id TEXT,
            old_values JSONB NOT NULL DEFAULT '{}'::jsonb,
            new_values JSONB NOT NULL DEFAULT '{}'::jsonb,
            details TEXT DEFAULT '',
            created_at TIMESTAMPTZ DEFAULT now()
        )
    """)
    for col in ["actor_id", "entity_type", "entity_id", "issue_id", "project_id"]:
        cur.execute(f"CREATE INDEX IF NOT EXISTS idx_activity_log_{col} ON activity_log({col})")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_created_at ON activity_log(created_at DESC)")

def _row(r):
    if not r:
        return None
    d = dict(r)
    d["details"] = d.get("details") or ""
    d["old_values"] = d.get("old_values") or {}
    d["new_values"] = d.get("new_values") or {}
    if d.get("created_at") is not None and not isinstance(d["created_at"], str):
        d["created_at"] = d["created_at"].isoformat()
    else:
        d["created_at"] = d.get("created_at") or ""
    return d

def _empty(id_=""):
    return {"id": id_, "actor_id": None, "action": "", "entity_type": "", "entity_id": None, "issue_id": None, "project_id": None, "old_values": {}, "new_values": {}, "details": "", "created_at": ""}

def handle(inputs, transport):
    inputs = inputs or {}
    action = inputs.get("action") or (transport or {}).get("action")
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            _init(cur)
            if action == "create_activity":
                row_id = str(uuid.uuid4())
                cur.execute("""
                    INSERT INTO activity_log (id, actor_id, action, entity_type, entity_id, issue_id, project_id, old_values, new_values, details)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
                """, (row_id, inputs.get("actor_id"), inputs.get("action"), inputs.get("entity_type"), inputs.get("entity_id"), inputs.get("issue_id"), inputs.get("project_id"), psycopg2.extras.Json(inputs.get("old_values") or {}), psycopg2.extras.Json(inputs.get("new_values") or {}), inputs.get("details") or ""))
                row = _row(cur.fetchone())
                conn.commit()
                return row
            if action == "get_activity":
                cur.execute("SELECT * FROM activity_log WHERE id=%s", (inputs.get("id"),))
                row = _row(cur.fetchone())
                conn.commit()
                return row or _empty(inputs.get("id") or "")
            if action == "list_activity":
                clauses, params = [], []
                for key in ["action", "actor_id", "entity_id", "entity_type", "issue_id", "project_id"]:
                    if inputs.get(key) is not None:
                        clauses.append(f"{key}=%s")
                        params.append(inputs.get(key))
                where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
                cur.execute(f"SELECT COUNT(*) AS total FROM activity_log{where}", params)
                total = cur.fetchone()["total"]
                limit = inputs.get("limit") or 50
                offset = inputs.get("offset") or 0
                try:
                    limit = max(1, min(int(limit), 200))
                except Exception:
                    limit = 50
                try:
                    offset = max(0, int(offset))
                except Exception:
                    offset = 0
                cur.execute(f"SELECT * FROM activity_log{where} ORDER BY created_at DESC LIMIT %s OFFSET %s", params + [limit, offset])
                rows = [_row(r) for r in cur.fetchall()]
                conn.commit()
                return {"activities": rows, "total": int(total)}
            return {"error": "unknown action", "action": action}
    finally:
        conn.close()
