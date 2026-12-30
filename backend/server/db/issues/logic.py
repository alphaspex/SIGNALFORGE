import os
import uuid
from datetime import datetime, timezone
import psycopg2
from psycopg2.extras import RealDictCursor


def _conn():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def _init():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS issues (
                    id VARCHAR PRIMARY KEY,
                    project_id VARCHAR NOT NULL,
                    title VARCHAR NOT NULL,
                    description VARCHAR,
                    status VARCHAR NOT NULL,
                    priority VARCHAR NOT NULL,
                    assignee_id VARCHAR,
                    created_at VARCHAR NOT NULL,
                    updated_at VARCHAR NOT NULL
                )
            """)


def _now():
    return datetime.now(timezone.utc).isoformat()


def _row_to_out(row):
    return {
        "id": row["id"],
        "project_id": row["project_id"],
        "title": row["title"],
        "description": row["description"],
        "status": row["status"],
        "priority": row["priority"],
        "assignee_id": row["assignee_id"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def handle(inputs, transport):
    _init()
    action = inputs.get("action") or transport.get("action")

    if action == "issues_create":
        project_id = inputs["project_id"]
        title = inputs["title"]
        description = inputs.get("description")
        status = inputs.get("status", "open")
        priority = inputs.get("priority", "medium")
        assignee_id = inputs.get("assignee_id")
        issue_id = str(uuid.uuid4())
        now = _now()
        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    INSERT INTO issues (id, project_id, title, description, status, priority, assignee_id, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id, project_id, title, description, status, priority, assignee_id, created_at, updated_at
                """, (issue_id, project_id, title, description, status, priority, assignee_id, now, now))
                row = cur.fetchone()
        return _row_to_out(row)

    if action == "issues_get":
        issue_id = inputs["id"]
        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT id, project_id, title, description, status, priority, assignee_id, created_at, updated_at
                    FROM issues WHERE id = %s
                """, (issue_id,))
                row = cur.fetchone()
        if not row:
            return {"error": "not found"}
        return _row_to_out(row)

    if action == "issues_list":
        assignee_id = inputs.get("assignee_id")
        project_id = inputs.get("project_id")
        status = inputs.get("status")
        priority = inputs.get("priority")
        limit = inputs.get("limit")
        offset = inputs.get("offset")

        where = []
        params = []
        if assignee_id is not None:
            where.append("assignee_id = %s")
            params.append(assignee_id)
        if project_id is not None:
            where.append("project_id = %s")
            params.append(project_id)
        if status is not None:
            where.append("status = %s")
            params.append(status)
        if priority is not None:
            where.append("priority = %s")
            params.append(priority)
        where_sql = (" WHERE " + " AND ".join(where)) if where else ""

        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT COUNT(*) AS cnt FROM issues""" + where_sql, tuple(params))
                total = cur.fetchone()["cnt"]

                sql = """
                    SELECT id, project_id, title, description, status, priority, assignee_id, created_at, updated_at
                    FROM issues""" + where_sql
                if limit is not None:
                    sql += " LIMIT %s"
                    params.append(limit)
                if offset is not None:
                    sql += " OFFSET %s"
                    params.append(offset)
                cur.execute(sql, tuple(params))
                rows = cur.fetchall()

        return {
            "items": [_row_to_out(r) for r in rows],
            "total": total,
        }

    if action == "issues_update":
        issue_id = inputs["id"]
        updates = []
        params = []
        for field in ("assignee_id", "description", "priority", "status", "title"):
            if field in inputs:
                updates.append(field + " = %s")
                params.append(inputs[field])
        updates.append("updated_at = %s")
        params.append(_now())
        params.append(issue_id)

        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    UPDATE issues SET """ + ", ".join(updates) + """
                    WHERE id = %s
                    RETURNING id, project_id, title, description, status, priority, assignee_id, created_at, updated_at
                """, tuple(params))
                row = cur.fetchone()
        if not row:
            return {"error": "not found"}
        return _row_to_out(row)

    if action == "issues_delete":
        issue_id = inputs["id"]
        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("DELETE FROM issues WHERE id = %s RETURNING id", (issue_id,))
                deleted = cur.fetchone() is not None
        return {"deleted": deleted}

    return {"error": "unknown action"}
