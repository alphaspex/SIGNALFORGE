import os
import uuid
import psycopg2
import psycopg2.extras

KNOWN = ("create_activity", "get_activity", "list_activity")
FIELDS = ("id", "actor_id", "action", "entity_type", "entity_id", "project_id", "issue_id", "old_values", "new_values", "details", "created_at")

def _init(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id TEXT PRIMARY KEY,
            actor_id TEXT,
            action TEXT NOT NULL DEFAULT '',
            entity_type TEXT NOT NULL DEFAULT '',
            entity_id TEXT,
            project_id TEXT,
            issue_id TEXT,
            old_values JSONB NOT NULL DEFAULT '{}'::jsonb,
            new_values JSONB NOT NULL DEFAULT '{}'::jsonb,
            details TEXT DEFAULT '',
            created_at TIMESTAMPTZ DEFAULT now()
        )
    """)
    for col, ddl in [
        ("actor_id", "TEXT"), ("action", "TEXT NOT NULL DEFAULT ''"),
        ("entity_type", "TEXT NOT NULL DEFAULT ''"), ("entity_id", "TEXT"),
        ("project_id", "TEXT"), ("issue_id", "TEXT"),
        ("old_values", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
        ("new_values", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
        ("details", "TEXT DEFAULT ''"), ("created_at", "TIMESTAMPTZ DEFAULT now()"),
    ]:
        cur.execute(f"ALTER TABLE activity_log ADD COLUMN IF NOT EXISTS {col} {ddl}")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_actor_id ON activity_log(actor_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_entity ON activity_log(entity_type, entity_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_project_id ON activity_log(project_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_issue_id ON activity_log(issue_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_activity_log_created_at ON activity_log(created_at DESC)")

def _row(r):
    if not r:
        return None
    d = dict(r)
    out = {k: d.get(k) for k in FIELDS}
    out["details"] = out.get("details") or ""
    out["old_values"] = out.get("old_values") or {}
    out["new_values"] = out.get("new_values") or {}
    ca = out.get("created_at")
    out["created_at"] = ca.isoformat() if ca is not None and not isinstance(ca, str) else (ca or "")
    out["action"] = out.get("action") or ""
    out["entity_type"] = out.get("entity_type") or ""
    out["id"] = out.get("id") or ""
    return out

def _empty(id_=""):
    return {"id": id_, "actor_id": None, "action": "", "entity_type": "", "entity_id": None, "project_id": None, "issue_id": None, "old_values": {}, "new_values": {}, "details": "", "created_at": ""}

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    t_action = transport.get("action")
    i_action = inputs.get("action")
    if t_action in KNOWN:
        action = t_action
    elif i_action in KNOWN:
        action = i_action
    else:
        action = t_action or i_action
    # inputs.action is the data/filter value when transport carries routing;
    # only treat it as routing duplicate when there is no transport action.
    data_action = i_action
    if not t_action and data_action == action:
        data_action = ""
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            _init(cur)
            if action == "create_activity":
                cur.execute("""
                    INSERT INTO activity_log (id, actor_id, action, entity_type, entity_id, project_id, issue_id, old_values, new_values, details)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
                """, (str(uuid.uuid4()), inputs.get("actor_id"), data_action or "", inputs.get("entity_type") or "", inputs.get("entity_id"), inputs.get("project_id"), inputs.get("issue_id"), psycopg2.extras.Json(inputs.get("old_values") or {}), psycopg2.extras.Json(inputs.get("new_values") or {}), inputs.get("details") or ""))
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
                filters = {k: inputs.get(k) for k in ("actor_id", "entity_id", "entity_type", "issue_id", "project_id")}
                filters["action"] = data_action or None
                for key, val in filters.items():
                    if val is not None:
                        clauses.append(f"{key}=%s")
                        params.append(val)
                where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
                cur.execute(f"SELECT COUNT(*) AS total FROM activity_log{where}", params)
                total = cur.fetchone()["total"]
                try:
                    limit = max(1, min(int(inputs.get("limit") or 50), 200))
                except Exception:
                    limit = 50
                try:
                    offset = max(0, int(inputs.get("offset") or 0))
                except Exception:
                    offset = 0
                cur.execute(f"SELECT * FROM activity_log{where} ORDER BY created_at DESC LIMIT %s OFFSET %s", params + [limit, offset])
                rows = [_row(r) for r in cur.fetchall()]
                conn.commit()
                return {"activities": rows, "total": int(total)}
            conn.commit()
            return {"error": "unknown action", "action": action}
    finally:
        conn.close()
