import os
import psycopg2
from psycopg2.extras import RealDictCursor


def _get_conn():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def _init_db():
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id SERIAL PRIMARY KEY,
                    key TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    owner_id INT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    archived_at TIMESTAMPTZ
                )
            """)
        conn.commit()


def _row_to_project(row):
    if row is None:
        return None
    return dict(row)


def handle(inputs, transport):
    _init_db()
    action = inputs.get("action") or transport.get("action")

    if action == "projects_create":
        key = inputs["key"]
        name = inputs["name"]
        description = inputs.get("description", "")
        owner_id = inputs["owner_id"]
        with _get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    INSERT INTO projects (key, name, description, owner_id)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id, key, name, description, owner_id, created_at, archived_at
                    """,
                    (key, name, description, owner_id),
                )
                row = cur.fetchone()
            conn.commit()
        return {"project": _row_to_project(row)}

    if action == "projects_get":
        pid = inputs["id"]
        with _get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT id, key, name, description, owner_id, created_at, archived_at
                    FROM projects
                    WHERE id = %s
                    """,
                    (pid,),
                )
                row = cur.fetchone()
        if row is None:
            return {"project": None}
        return {"project": _row_to_project(row)}

    if action == "projects_list":
        with _get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT id, key, name, description, owner_id, created_at, archived_at
                    FROM projects
                    ORDER BY id
                    """
                )
                rows = cur.fetchall()
        return {"projects": [_row_to_project(r) for r in rows]}

    if action == "projects_update":
        pid = inputs["id"]
        fields = []
        params = []
        if "name" in inputs:
            fields.append("name = %s")
            params.append(inputs["name"])
        if "description" in inputs:
            fields.append("description = %s")
            params.append(inputs["description"])
        if "owner_id" in inputs:
            fields.append("owner_id = %s")
            params.append(inputs["owner_id"])
        if not fields:
            with _get_conn() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute(
                        """
                        SELECT id, key, name, description, owner_id, created_at, archived_at
                        FROM projects
                        WHERE id = %s
                        """,
                        (pid,),
                    )
                    row = cur.fetchone()
            if row is None:
                return {"project": None}
            return {"project": _row_to_project(row)}
        params.append(pid)
        with _get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    UPDATE projects
                    SET """ + ", ".join(fields) + """
                    WHERE id = %s
                    RETURNING id, key, name, description, owner_id, created_at, archived_at
                    """,
                    tuple(params),
                )
                row = cur.fetchone()
            conn.commit()
        if row is None:
            return {"project": None}
        return {"project": _row_to_project(row)}

    if action == "projects_archive":
        pid = inputs["id"]
        with _get_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    UPDATE projects
                    SET archived_at = NOW()
                    WHERE id = %s
                    RETURNING id, key, name, description, owner_id, created_at, archived_at
                    """,
                    (pid,),
                )
                row = cur.fetchone()
            conn.commit()
        if row is None:
            return {"project": None}
        return {"project": _row_to_project(row)}

    return {"error": "unknown action"}
