import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor


def _get_conn():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def _init_table():
    with _get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS issue_activity (
                    id SERIAL PRIMARY KEY,
                    action TEXT NOT NULL,
                    actor_id INTEGER NOT NULL,
                    issue_id INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT NOW(),
                    old_values JSONB DEFAULT '{}',
                    new_values JSONB DEFAULT '{}'
                )
            """)
        conn.commit()


def _ensure_inputs(inputs):
    if not isinstance(inputs, dict):
        raise ValueError("inputs must be a dict")
    if "action" not in inputs:
        raise ValueError("missing required input: action")


def _row_to_output(row):
    return {
        "id": row["id"],
        "action": row["action"],
        "actor_id": row["actor_id"],
        "issue_id": row["issue_id"],
        "created_at": str(row["created_at"]),
        "old_values": row["old_values"] if row["old_values"] is not None else {},
        "new_values": row["new_values"] if row["new_values"] is not None else {},
    }


def handle(inputs, transport):
    _init_table()
    _ensure_inputs(inputs)

    action_name = inputs.get("action") or transport.get("action")

    if action_name == "log_activity":
        return _handle_log_activity(inputs)

    if action_name == "list_activity":
        return _handle_list_activity(inputs)

    raise ValueError("unknown action: %s" % action_name)


def _handle_log_activity(inputs):
    actor_id = inputs["actor_id"]
    issue_id = inputs["issue_id"]
    act = inputs["action"]
    old_values = inputs.get("old_values") or {}
    new_values = inputs.get("new_values") or {}

    old_json = json.dumps(old_values)
    new_json = json.dumps(new_values)

    with _get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                INSERT INTO issue_activity (action, actor_id, issue_id, old_values, new_values)
                VALUES (%s, %s, %s, %s::jsonb, %s::jsonb)
                RETURNING id, action, actor_id, issue_id, created_at, old_values, new_values
            """, (act, actor_id, issue_id, old_json, new_json))
            row = cur.fetchone()
        conn.commit()

    return _row_to_output(row)


def _handle_list_activity(inputs):
    issue_id = inputs["issue_id"]

    with _get_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT id, action, actor_id, issue_id, created_at, old_values, new_values
                FROM issue_activity
                WHERE issue_id = %s
                ORDER BY created_at DESC
            """, (issue_id,))
            rows = cur.fetchall()
        conn.commit()

    return {"items": [_row_to_output(row) for row in rows]}
