import os
import sqlite3

def handle(inputs, transport):
    """Database logic mini-agent for the todos table.

    Supported actions:
      - init_table: create table and index idempotently
      - list_todos: return all todos ordered by created_at DESC
      - create_todo: insert a new todo (title string), return new row
      - get_todo_by_id: return todo row by id or null
      - update_todo_done: update done boolean by id, return updated row or null
      - delete_todo: delete todo by id, return deleted row or null
    """
    action = inputs.get("action", "init_table")
    db_url = os.environ.get("DATABASE_URL")
    db_path = os.environ.get("DB_PATH", "server/db/todos/todos.db")

    if db_url:
        conn = sqlite3.connect(db_url)
    else:
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        conn = sqlite3.connect(db_path)

    conn.row_factory = sqlite3.Row
    try:
        if action == "init_table":
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS todos (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    done INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_todos_created_at_desc ON todos(created_at DESC)"
            )
            conn.commit()
            return {"status": "ok", "message": "todos table initialized"}

        elif action == "list_todos":
            cur = conn.execute(
                "SELECT id, title, done, created_at FROM todos ORDER BY created_at DESC"
            )
            rows = [dict(r) for r in cur.fetchall()]
            return {"todos": rows}

        elif action == "create_todo":
            title = inputs.get("title")
            cur = conn.execute(
                "INSERT INTO todos (id, title, done, created_at) VALUES (?, ?, ?, datetime('now'))",
                (inputs.get("id"), title, 1 if inputs.get("done") else 0)
            )
            conn.commit()
            new_id = cur.lastrowid
            row = conn.execute(
                "SELECT id, title, done, created_at FROM todos WHERE id = ?",
                (new_id,)
            ).fetchone()
            return {"todo": dict(row) if row else None}

        elif action == "get_todo_by_id":
            row = conn.execute(
                "SELECT id, title, done, created_at FROM todos WHERE id = ?",
                (inputs.get("id"),)
            ).fetchone()
            return {"todo": dict(row) if row else None}

        elif action == "update_todo_done":
            todo_id = inputs.get("id")
            done = 1 if inputs.get("done") else 0
            cur = conn.execute(
                "UPDATE todos SET done = ? WHERE id = ?",
                (done, todo_id)
            )
            conn.commit()
            if cur.rowcount == 0:
                return {"todo": None}
            row = conn.execute(
                "SELECT id, title, done, created_at FROM todos WHERE id = ?",
                (todo_id,)
            ).fetchone()
            return {"todo": dict(row) if row else None}

        elif action == "delete_todo":
            todo_id = inputs.get("id")
            row = conn.execute(
                "SELECT id, title, done, created_at FROM todos WHERE id = ?",
                (todo_id,)
            ).fetchone()
            deleted = dict(row) if row else None
            conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
            conn.commit()
            return {"todo": deleted}

        else:
            return {"error": f"Unknown action: {action}"}
    except Exception as e:
        conn.rollback()
        return {"error": str(e)}
    finally:
        conn.close()
