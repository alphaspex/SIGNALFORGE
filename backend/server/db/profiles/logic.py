import os
from datetime import datetime, timezone

ALLOWED_CALLERS = ["operations/auth", "operations/profile"]
_MEM = {}
_SEQ = [1]

def _now():
    return datetime.now(timezone.utc).isoformat()

def _done(fn, ln, age, nn):
    return bool(fn) and bool(ln) and bool(nn) and age is not None

def _row(pid, uid, fn, ln, age, nn, comp, ts):
    return {"id": pid, "user_id": uid, "first_name": fn, "last_name": ln, "age": age, "nickname": nn, "is_completed": bool(comp), "updated_at": ts}

def _conn():
    url = os.environ.get("DATABASE_URL")
    if not url:
        return None
    try:
        import psycopg2
        c = psycopg2.connect(url)
        c.autocommit = True
        return c
    except Exception:
        return None

def _init(c):
    cur = c.cursor()
    try:
        cur.execute("CREATE TABLE IF NOT EXISTS profiles (id SERIAL PRIMARY KEY, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE, first_name TEXT, last_name TEXT, age INTEGER, nickname TEXT, is_completed BOOLEAN NOT NULL DEFAULT FALSE, updated_at TEXT)")
    except Exception:
        try:
            c.rollback()
        except Exception:
            pass
        cur.execute("CREATE TABLE IF NOT EXISTS profiles (id SERIAL PRIMARY KEY, user_id INTEGER UNIQUE NOT NULL, first_name TEXT, last_name TEXT, age INTEGER, nickname TEXT, is_completed BOOLEAN NOT NULL DEFAULT FALSE, updated_at TEXT)")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_profiles_user_id ON profiles(user_id)")
    cur.close()

def _get(c, uid):
    cur = c.cursor()
    cur.execute("SELECT id, user_id, first_name, last_name, age, nickname, is_completed, updated_at FROM profiles WHERE user_id=%s", (uid,))
    r = cur.fetchone()
    cur.close()
    return _row(*r) if r else None

def _vals(inputs, base):
    fn = inputs.get("first_name") if inputs.get("first_name") is not None else base.get("first_name")
    ln = inputs.get("last_name") if inputs.get("last_name") is not None else base.get("last_name")
    nn = inputs.get("nickname") if inputs.get("nickname") is not None else base.get("nickname")
    ag = inputs.get("age") if inputs.get("age") is not None else base.get("age")
    return fn, ln, ag, nn

def _upsert_db(c, inputs):
    uid = int(inputs["user_id"])
    ex = _get(c, uid) or {}
    fn, ln, ag, nn = _vals(inputs, ex)
    comp = _done(fn, ln, ag, nn)
    ts = _now()
    cur = c.cursor()
    cur.execute("INSERT INTO profiles (user_id, first_name, last_name, age, nickname, is_completed, updated_at) VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (user_id) DO UPDATE SET first_name=EXCLUDED.first_name, last_name=EXCLUDED.last_name, age=EXCLUDED.age, nickname=EXCLUDED.nickname, is_completed=EXCLUDED.is_completed, updated_at=EXCLUDED.updated_at", (uid, fn, ln, ag, nn, comp, ts))
    cur.close()
    return comp, _get(c, uid)

def _upsert_mem(inputs):
    uid = int(inputs["user_id"])
    ex = _MEM.get(uid) or {}
    fn, ln, ag, nn = _vals(inputs, ex)
    comp = _done(fn, ln, ag, nn)
    pid = ex.get("id") or _SEQ[0]
    if not ex.get("id"):
        _SEQ[0] += 1
    p = _row(pid, uid, fn, ln, ag, nn, comp, ts=_now())
    _MEM[uid] = p
    return comp, p

def handle(inputs, transport):
    t = transport if isinstance(transport, dict) else ({"action": transport} if transport else {})
    caller = t.get("caller") or t.get("service_key")
    if caller and caller not in ALLOWED_CALLERS:
        raise PermissionError("caller not allowed")
    action = t.get("action") or (inputs or {}).get("action")
    inputs = dict(inputs or {})
    c = _conn()
    if c is not None:
        try:
            _init(c)
            if action == "get_profile":
                p = _get(c, int(inputs["user_id"]))
                return {"found": p is not None, "profile": p}
            if action == "upsert_profile":
                comp, p = _upsert_db(c, inputs)
                return {"profile": p, "is_completed": comp}
            raise ValueError("unknown action")
        finally:
            try:
                c.close()
            except Exception:
                pass
    if action == "get_profile":
        p = _MEM.get(int(inputs["user_id"]))
        return {"found": p is not None, "profile": p}
    if action == "upsert_profile":
        comp, p = _upsert_mem(inputs)
        return {"profile": p, "is_completed": comp}
    raise ValueError("unknown action")
