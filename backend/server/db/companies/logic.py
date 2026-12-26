import os
import json
import psycopg2
from psycopg2.extras import RealDictCursor


def get_connection():
    return psycopg2.connect(os.environ.get("DATABASE_URL"))


def init_schema():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS companies (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL,
                    domain TEXT,
                    industry TEXT,
                    revenue_range TEXT,
                    employee_count INTEGER,
                    qualification_score INTEGER,
                    qualification_reasoning TEXT,
                    sources JSONB DEFAULT '[]',
                    status TEXT DEFAULT 'prospect',
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                )
            """)
        conn.commit()


def handle(inputs, transport):
    init_schema()
    action = transport.get('action') or inputs.get('action')

    if action == 'create':
        return create_company(inputs)
    elif action == 'read':
        return read_company(inputs)
    elif action == 'update':
        return update_company(inputs)
    elif action == 'delete':
        return delete_company(inputs)
    elif action == 'list':
        return list_companies(inputs)
    else:
        return {"error": f"Unknown action: {action}"}


def create_company(inputs):
    name = inputs.get('name')
    domain = inputs.get('domain')
    industry = inputs.get('industry')
    revenue_range = inputs.get('revenue_range')
    employee_count = inputs.get('employee_count')
    qualification_score = inputs.get('qualification_score')
    qualification_reasoning = inputs.get('qualification_reasoning')
    sources = json.dumps(inputs.get('sources', []))
    status = inputs.get('status', 'prospect')

    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                INSERT INTO companies (
                    name, domain, industry, revenue_range,
                    employee_count, qualification_score,
                    qualification_reasoning, sources, status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING *
            """, (name, domain, industry, revenue_range,
                   employee_count, qualification_score,
                   qualification_reasoning, sources, status))
            row = cur.fetchone()
        conn.commit()
    return dict(row) if row else {"error": "Create failed"}


def read_company(inputs):
    company_id = inputs.get('id')
    if not company_id:
        return {"error": "Missing id"}

    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT * FROM companies WHERE id = %s", (company_id,))
            row = cur.fetchone()
    if not row:
        return {"error": "Company not found"}
    return dict(row)


def update_company(inputs):
    company_id = inputs.get('id')
    if not company_id:
        return {"error": "Missing id"}

    fields = []
    params = []
    allowed = [
        'name', 'domain', 'industry', 'revenue_range',
        'employee_count', 'qualification_score',
        'qualification_reasoning', 'sources', 'status'
    ]
    for field in allowed:
        if field in inputs:
            fields.append(f"{field} = %s")
            val = inputs[field]
            if field == 'sources':
                val = json.dumps(val)
            params.append(val)

    if not fields:
        return {"error": "No fields to update"}

    fields.append("updated_at = NOW()")
    params.append(company_id)

    sql = f"UPDATE companies SET {', '.join(fields)} WHERE id = %s RETURNING *"

    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, tuple(params))
            row = cur.fetchone()
        conn.commit()
    if not row:
        return {"error": "Company not found"}
    return dict(row)


def delete_company(inputs):
    company_id = inputs.get('id')
    if not company_id:
        return {"error": "Missing id"}

    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("DELETE FROM companies WHERE id = %s RETURNING *", (company_id,))
            row = cur.fetchone()
        conn.commit()
    if not row:
        return {"error": "Company not found"}
    return {"deleted": True, "id": company_id}


def list_companies(inputs):
    limit = int(inputs.get('limit', 50))
    offset = int(inputs.get('offset', 0))

    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT * FROM companies
                ORDER BY id
                LIMIT %s OFFSET %s
            """, (limit, offset))
            rows = cur.fetchall()
    return [dict(r) for r in rows]
