import os
import psycopg2
import psycopg2.extras

def _conn():
    return psycopg2.connect(os.environ.get('DATABASE_URL', ''), cursor_factory=psycopg2.extras.RealDictCursor)

def _uuid(v):
    return v if v else None

def _init(conn):
    cur = conn.cursor()
    cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    conn.commit()
    cols = ("id UUID PRIMARY KEY DEFAULT gen_random_uuid(), project_id UUID NOT NULL, "
            "title TEXT NOT NULL, description TEXT, "
            "status TEXT NOT NULL DEFAULT 'backlog' CHECK (status IN ('backlog','in_progress','review','done')), "
            "priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low','medium','high','urgent')), "
            "assignee TEXT, assignee_id UUID, creator_id UUID, "
            "created_at TIMESTAMPTZ DEFAULT now(), updated_at TIMESTAMPTZ DEFAULT now()")
    try:
        cur.execute(f"""CREATE TABLE IF NOT EXISTS issues ({cols},
            CONSTRAINT issues_project_id_fkey FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
            CONSTRAINT issues_assignee_id_fkey FOREIGN KEY (assignee_id) REFERENCES users(id),
            CONSTRAINT issues_creator_id_fkey FOREIGN KEY (creator_id) REFERENCES users(id))""")
        conn.commit()
    except Exception:
        conn.rollback()
        cur.execute(f"CREATE TABLE IF NOT EXISTS issues ({cols})")
        conn.commit()
    for stmt in [
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS project_id UUID",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS title TEXT",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS description TEXT",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'backlog'",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS priority TEXT DEFAULT 'medium'",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS assignee TEXT",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS assignee_id UUID",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS creator_id UUID",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT now()",
        "ALTER TABLE issues ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT now()",
        "CREATE INDEX IF NOT EXISTS idx_issues_project_id ON issues(project_id)",
        "CREATE INDEX IF NOT EXISTS idx_issues_status ON issues(status)",
        "CREATE INDEX IF NOT EXISTS idx_issues_priority ON issues(priority)",
    ]:
        try:
            cur.execute(stmt); conn.commit()
        except Exception:
            conn.rollback()
    # Add FKs later if referenced tables now exist and constraints are missing
    for tbl, col, name, cascade in [
        ('projects', 'project_id', 'issues_project_id_fkey', ' ON DELETE CASCADE'),
        ('users', 'assignee_id', 'issues_assignee_id_fkey', ''),
        ('users', 'creator_id', 'issues_creator_id_fkey', ''),
    ]:
        try:
            cur.execute(f"""DO $$ BEGIN
                IF EXISTS (SELECT 1 FROM pg_tables WHERE tablename='{tbl}')
                   AND NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='{name}') THEN
                    ALTER TABLE issues ADD CONSTRAINT {name} FOREIGN KEY ({col}) REFERENCES {tbl}(id){cascade};
                END IF; EXCEPTION WHEN others THEN NULL; END $$""")
            conn.commit()
        except Exception:
            conn.rollback()

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get('action') or transport.get('action')
    conn = _conn()
    try:
        _init(conn)
        cur = conn.cursor()
        if action == 'create_issue':
            cur.execute("""INSERT INTO issues (project_id,title,description,status,priority,assignee,assignee_id,creator_id)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
                (inputs.get('project_id'), inputs.get('title'), inputs.get('description'),
                 inputs.get('status') or 'backlog', inputs.get('priority') or 'medium',
                 inputs.get('assignee'), _uuid(inputs.get('assignee_id')), _uuid(inputs.get('creator_id'))))
            row = dict(cur.fetchone()); conn.commit()
            return {"id": str(row['id']), "issue": row}
        if action == 'get_issue':
            cur.execute("SELECT * FROM issues WHERE id=%s", (inputs.get('id'),))
            row = cur.fetchone()
            return {"issue": dict(row) if row else {}}
        if action == 'list_issues':
            clauses, params = [], []
            for field in ('project_id', 'status', 'priority', 'assignee_id', 'creator_id'):
                if inputs.get(field):
                    clauses.append(f"{field}=%s"); params.append(inputs[field])
            if inputs.get('search'):
                clauses.append("(title ILIKE %s OR description ILIKE %s)")
                like = f"%{inputs['search']}%"; params += [like, like]
            sql = "SELECT * FROM issues" + (f" WHERE {' AND '.join(clauses)}" if clauses else "") + " ORDER BY created_at DESC"
            cur.execute(sql, params)
            rows = [dict(r) for r in cur.fetchall()]
            return {"issues": rows, "count": len(rows)}
        if action == 'update_issue':
            fields, params = [], []
            for field in ('title', 'description', 'status', 'priority', 'assignee', 'assignee_id', 'creator_id', 'project_id'):
                if field in inputs and inputs[field] is not None:
                    fields.append(f"{field}=%s")
                    params.append(_uuid(inputs[field]) if field in ('assignee_id', 'creator_id', 'project_id') else inputs[field])
            if fields:
                params.append(inputs.get('id'))
                cur.execute(f"UPDATE issues SET {', '.join(fields)}, updated_at=now() WHERE id=%s RETURNING *", params)
                row = cur.fetchone(); conn.commit()
                if row:
                    row = dict(row); return {"id": str(row['id']), "issue": row}
            cur.execute("SELECT * FROM issues WHERE id=%s", (inputs.get('id'),))
            row = cur.fetchone(); row = dict(row) if row else {}
            return {"id": str(row.get('id', inputs.get('id', ''))), "issue": row}
        if action == 'delete_issue':
            cur.execute("DELETE FROM issues WHERE id=%s RETURNING id", (inputs.get('id'),))
            row = cur.fetchone(); conn.commit()
            return {"id": str(inputs.get('id', '')), "success": bool(row)}
        return {"error": f"unknown action: {action}"}
    finally:
        conn.close()
