import os
import psycopg2
import psycopg2.extras

STATUSES = ("backlog", "in_progress", "review", "done")
PRIORITIES = ("low", "medium", "high", "urgent")
_initialized = False


def _init(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS issues (
            id SERIAL PRIMARY KEY,
            project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            status TEXT DEFAULT 'backlog' CHECK (status IN ('backlog','in_progress','review','done')),
            priority TEXT DEFAULT 'medium' CHECK (priority IN ('low','medium','high','urgent')),
            assignee TEXT DEFAULT '',
            assignee_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
            created_at TIMESTAMPTZ DEFAULT NOW(),
            updated_at TIMESTAMPTZ DEFAULT NOW()
        )
    """)
    for col in ("project_id", "status", "priority", "assignee_user_id"):
        cur.execute(f"CREATE INDEX IF NOT EXISTS idx_issues_{col} ON issues({col})")


def _check(v, allowed, name):
    if v is not None and v not in allowed:
        raise ValueError(f"invalid {name}: {v}")
    return v


def handle(inputs, transport):
    global _initialized
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    url = os.environ["DATABASE_URL"]
    with psycopg2.connect(url) as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if not _initialized:
                _init(cur)
                conn.commit()
                _initialized = True

            if action == "create_issue":
                status = _check(inputs.get("status"), STATUSES, "status") or "backlog"
                priority = _check(inputs.get("priority"), PRIORITIES, "priority") or "medium"
                cur.execute(
                    """INSERT INTO issues (project_id,title,description,status,priority,assignee,assignee_user_id,created_by)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
                    (inputs["project_id"], inputs["title"], inputs.get("description") or "",
                     status, priority, inputs.get("assignee") or "",
                     inputs.get("assignee_user_id"), inputs.get("created_by")),
                )
                row = dict(cur.fetchone())
                conn.commit()
                return {"id": row["id"], "issue": row}

            if action == "get_issue":
                cur.execute("SELECT * FROM issues WHERE id=%s", (inputs["id"],))
                row = cur.fetchone()
                return {"issue": dict(row) if row else {}}

            if action == "list_issues":
                _check(inputs.get("status"), STATUSES, "status")
                _check(inputs.get("priority"), PRIORITIES, "priority")
                clauses, params = [], []
                if inputs.get("project_id") is not None:
                    clauses.append("project_id=%s"); params.append(inputs["project_id"])
                if inputs.get("status") is not None:
                    clauses.append("status=%s"); params.append(inputs["status"])
                if inputs.get("priority") is not None:
                    clauses.append("priority=%s"); params.append(inputs["priority"])
                if inputs.get("assignee_user_id") is not None:
                    clauses.append("assignee_user_id=%s"); params.append(inputs["assignee_user_id"])
                if inputs.get("search"):
                    clauses.append("(title ILIKE %s OR description ILIKE %s OR assignee ILIKE %s)")
                    like = f"%{inputs['search']}%"
                    params.extend([like, like, like])
                where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
                cur.execute(f"SELECT * FROM issues{where} ORDER BY updated_at DESC", params)
                rows = [dict(r) for r in cur.fetchall()]
                return {"issues": rows, "count": len(rows)}

            if action == "update_issue":
                _check(inputs.get("status"), STATUSES, "status")
                _check(inputs.get("priority"), PRIORITIES, "priority")
                fields, params = [], []
                for col in ("title", "description", "status", "priority", "assignee", "assignee_user_id"):
                    if col in inputs and (inputs[col] is not None or col == "assignee_user_id"):
                        fields.append(f"{col}=%s"); params.append(inputs[col])
                fields.append("updated_at=NOW()")
                params.append(inputs["id"])
                cur.execute(f"UPDATE issues SET {', '.join(fields)} WHERE id=%s RETURNING *", params)
                row = cur.fetchone()
                conn.commit()
                return {"issue": dict(row) if row else {}}

            if action == "delete_issue":
                cur.execute("DELETE FROM issues WHERE id=%s", (inputs["id"],))
                conn.commit()
                return {"id": inputs["id"], "success": cur.rowcount > 0}

            raise ValueError(f"unknown action: {action}")
