import hashlib
import hmac
import secrets


def _normalize_email(email):
    return email.strip().lower()


def _error(status, code):
    return {"error": code, "code": code, "status": status}


def _validate(inputs):
    if not isinstance(inputs, dict):
        return None, None, _error(400, "invalid_input")
    email = inputs.get("email")
    password = inputs.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return None, None, _error(400, "invalid_input")
    email = _normalize_email(email)
    if "@" not in email or "." not in email:
        return None, None, _error(400, "invalid_input")
    if len(password) < 6:
        return None, None, _error(400, "invalid_input")
    return email, password, None


def _hash_password(password):
    try:
        import bcrypt
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    except ImportError:
        salt_hex = secrets.token_hex(16)
        salt = bytes.fromhex(salt_hex)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000)
        return f"{salt_hex}${digest.hex()}"


def _verify_password(password, stored):
    try:
        if not stored or not isinstance(stored, str):
            return False
        if stored.startswith("$2"):
            try:
                import bcrypt
            except ImportError:
                return False
            return bool(bcrypt.checkpw(password.encode(), stored.encode()))
        if "$" not in stored:
            return False
        salt_hex, hash_hex = stored.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000)
        return hmac.compare_digest(digest.hex(), hash_hex)
    except Exception:
        return False


def _is_profile_complete(prof):
    if not prof or not isinstance(prof, dict):
        return False
    for field in ("first_name", "last_name", "nickname"):
        value = prof.get(field, "")
        if value is None or not str(value).strip():
            return False
    age = prof.get("age")
    if age is None:
        return False
    if isinstance(age, str) and not age.strip():
        return False
    return True


def _row_id(row):
    if not isinstance(row, dict) or not row:
        return None
    return row.get("id") or row.get("user_id") or row.get("userId")


def handle(inputs, transport):
    action = None
    try:
        if isinstance(transport, dict):
            action = transport.get("action")
    except Exception:
        action = None
    if not action and isinstance(inputs, dict):
        action = inputs.get("action")
    if action not in ("register", "login"):
        return _error(400, "invalid_input")
    email, password, err = _validate(inputs)
    if err is not None:
        return err
    call_db = transport["call_db"]
    if action == "register":
        res = call_db("db/users", "get_user_by_email", {"email": email})
        if _row_id(res) is not None:
            return {"error": "email_exists", "code": "duplicate", "status": 409}
        password_hash = _hash_password(password)
        created = call_db("db/users", "create_user", {"email": email, "password_hash": password_hash})
        user_id = None
        out_email = email
        if isinstance(created, dict):
            user_id = created.get("id") or created.get("user_id") or created.get("userId")
            out_email = created.get("email", email)
        return {"user_id": str(user_id), "email": out_email, "profile_complete": False, "next": "set-profile"}
    # login
    row = call_db("db/users", "get_user_by_email", {"email": email})
    if not row or not isinstance(row, dict):
        return _error(401, "invalid_credentials")
    stored = row.get("password_hash") or row.get("passwordHash")
    if not _verify_password(password, stored):
        return _error(401, "invalid_credentials")
    uid = row.get("id")
    if uid is None:
        uid = row.get("user_id") or row.get("userId")
    email_out = row.get("email", email)
    prof = call_db("db/user_profiles", "get_profile_by_user_id", {"user_id": str(uid)})
    if not prof:
        prof = None
    profile_complete = _is_profile_complete(prof)
    return {"user_id": str(uid), "email": email_out, "profile_complete": bool(profile_complete), "next": "home" if profile_complete else "set-profile"}
