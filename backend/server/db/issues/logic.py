import os
import uuid
import psycopg2
import psycopg2.extras
import psycopg2.errors

def _conn():
    return psycopg2.connect(os.environ.get('DATABASE_URL', ''), cursor_factory=psycopg2.extras.RealDictCursor)

def _clean(v):
    if v is None:
        return None
    if isinstance(v, str):
        s = v.strip()
        return s if s else None
    return v

def _uuid(v):
    v = _clean(v)
    if v is None:
        return None
    try:
        return str(uuid.UUID(str(v)))
    except Exception:
        return None

def _is_uuid(v):
    try:
        uuid.UUID(str(v)); return True
    except Exception:
        return False

def _err(msg):
    return {"error": msg, "status": 400, "code": 400}

def _plain(row):
    if not row:
        return {}
    out = {}
    for k, v in dict(row).items():
        out[k] = str(v) if v is not None and not isinstance(v, (str, int, float, bool, list, dict)) else v
    return out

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

def _resolve_project(cur, conn, raw):
    # dict -> id or key
    if isinstance(raw, dict):
        raw = raw.get('id') or raw.get('key') or raw.get('project_id')
    raw = _clean(raw)
    if raw is None:
        return None
    raw = str(raw).strip()
    if not raw:
        return None
    if _is_uuid(raw):
        # verify existence if projects table exists; FK mapping also protects
        try:
            cur.execute("SELECT id FROM projects WHERE id=%s", (raw,))
            row = cur.fetchone()
            if row:
                return str(row['id'])
            return None
        except psycopg2.errors.UndefinedTable:
            conn.rollback(); return raw
        except Exception:
            conn.rollback(); return raw
    # non-UUID -> resolve by key
    try:
        cur.execute("SELECT id FROM projects WHERE key=%s", (raw,))
        row = cur.fetchone()
        return str(row['id']) if row else None
    except Exception:
        conn.rollback(); return None

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get('action') or transport.get('action')
    conn = _conn()
    try:
        _init(conn)
        cur = conn.cursor()
        if action == 'create_issue':
            title = _clean(inputs.get('title'))
            if not title:
                return _err("title is required")
            if inputs.get('project_id') is None or (isinstance(inputs.get('project_id'), str) and not inputs.get('project_id').strip()) or (isinstance(inputs.get('project_id'), dict) and not (inputs.get('project_id').get('id') or inputs.get('project_id').get('key'))):
                return _err("project_id is required")
            project_id = _resolve_project(cur, conn, inputs.get('project_id'))
            if not project_id:
                return _err("project not found")
            # status
            status_raw = _clean(inputs.get('status'))
            if status_raw is None:
                status = 'backlog'
            else:
                status = str(status_raw).strip().lower().replace('-', '_').replace(' ', '_')
                if status not in ('backlog', 'in_progress', 'review', 'done'):
                    return _err("invalid status")
            priority_raw = _clean(inputs.get('priority'))
            if priority_raw is None:
                priority = 'medium'
            else:
                priority = str(priority_raw).strip().lower().replace('-', '_').replace(' ', '_')
                if priority not in ('low', 'medium', 'high', 'urgent'):
                    return _err("invalid priority")
            description = _clean(inputs.get('description'))
            assignee = _clean(inputs.get('assignee'))
            assignee_id = _uuid(inputs.get('assignee_id'))
            creator_id = _uuid(inputs.get('creator_id'))
            try:
                cur.execute("""INSERT INTO issues (project_id,title,description,status,priority,assignee,assignee_id,creator_id)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *""",
                    (project_id, title, description, status, priority, assignee, assignee_id, creator_id))
                row = _plain(cur.fetchone()); conn.commit()
            except (psycopg2.errors.ForeignKeyViolation, psycopg2.errors.CheckViolation,
                    psycopg2.errors.InvalidTextRepresentation, psycopg2.errors.StringDataRightTruncation,
                    psycopg2.errors.NotNullViolation, psycopg2.errors.UniqueViolation) as e:
                conn.rollback(); return _err(str(e).strip() or "invalid issue data")
            except psycopg2.Error as e:
                conn.rollback()
                # Map known invalid-data DB errors to 400, re-raise unexpected by returning 400 only for constraint-like
                msg = str(e)
                if any(k in msg for k in ('foreign key', 'violates check', 'invalid input syntax', 'null value', 'duplicate key')):
                    return _err(msg.strip())
                raise
            return {"id": str(row.get('id', '')), "issue": row}
        if action == 'get_issue':
            cur.execute("SELECT * FROM issues WHERE id=%s", (inputs.get('id'),))
            row = cur.fetchone()
            return {"issue": _plain(row) if row else {}}
        if action == 'list_issues':
            clauses, params = [], []
            for field in ('project_id', 'status', 'priority', 'assignee_id', 'creator_id'):
                if inputs.get(field):
                    clauses.append(f"{field}=%s"); params.append(inputs.get(field))
            if inputs.get('search'):
                clauses.append("(title ILIKE %s OR description ILIKE %s)")
                like = f"%{inputs.get('search')}%"; params += [like, like]
            sql = "SELECT * FROM issues" + (f" WHERE {' AND '.join(clauses)}" if clauses else "") + " ORDER BY created_at DESC"
            cur.execute(sql, params)
            rows = [_plain(r) for r in cur.fetchall()]
            return {"issues": rows, "count": len(rows)}
        if action == 'update_issue':
            fields, params = [], []
            for field in ('title', 'description', 'status', 'priority', 'assignee', 'assignee_id', 'creator_id', 'project_id'):
                if field in inputs and inputs.get(field) is not None:
                    fields.append(f"{field}=%s")
                    params.append(_uuid(inputs.get(field)) if field in ('assignee_id', 'creator_id', 'project_id') else inputs.get(field))
            if fields:
                params.append(inputs.get('id'))
                cur.execute(f"UPDATE issues SET {', '.join(fields)}, updated_at=now() WHERE id=%s RETURNING *", params)
                row = cur.fetchone(); conn.commit()
                if row:
                    row = _plain(row); return {"id": str(row.get('id', '')), "issue": row}
            cur.execute("SELECT * FROM issues WHERE id=%s", (inputs.get('id'),))
            row = cur.fetchone(); row = _plain(row) if row else {}
            return {"id": str(row.get('id', inputs.get('id', ''))), "issue": row}
        if action == 'delete_issue':
            cur.execute("DELETE FROM issues WHERE id=%s RETURNING id", (inputs.get('id'),))
            row = cur.fetchone(); conn.commit()
            return {"id": str(inputs.get('id', '')), "success": bool(row)}
        return {"error": f"unknown action: {action}"}
    finally:
        conn.close()
