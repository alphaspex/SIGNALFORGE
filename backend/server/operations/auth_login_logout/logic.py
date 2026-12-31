import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

COOKIE_NAMES = ["sid", "session_token", "token", "session"]


def _sha256(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _verify(password, stored):
    if not stored or not password:
        return False
    try:
        if stored.startswith("pbkdf2_sha256$"):
            parts = stored.split("$")
            if len(parts) == 4:
                iters = int(parts[1])
                salt = parts[2]
                expected = parts[3]
                calc = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), iters).hex()
                # expected may be hex or base64
                if hmac.compare_digest(calc, expected):
                    return True
                try:
                    import base64
                    calc_b64 = base64.b64encode(bytes.fromhex(calc)).decode()
                    return hmac.compare_digest(calc_b64, expected)
                except Exception:
                    return False
        if "$" in stored:
            salt, expected = stored.split("$", 1)
            calc = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000).hex()
            if hmac.compare_digest(calc, expected):
                return True
        if hmac.compare_digest(_sha256(password), stored):
            return True
        return hmac.compare_digest(password, stored)
    except Exception:
        return False


def _token_from_request(transport):
    cookies = transport.get("cookies") or {}
    for name in COOKIE_NAMES:
        if cookies.get(name):
            return cookies[name]
    headers = transport.get("headers") or {}
    auth = headers.get("authorization") or headers.get("Authorization") or ""
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def _cookies(value, max_age=None):
    out = []
    for name in COOKIE_NAMES[:3]:
        c = {"name": name, "value": value, "http_only": True, "path": "/"}
        if max_age is not None:
            c["max_age"] = max_age
        out.append(c)
    return out


def _err(msg="Invalid email or password"):
    return {"_response": {"status": 401, "body": {"error": msg}, "headers": {}, "cookies": []}}


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action")
    if action == "login":
        email = (inputs.get("email") or "").strip()
        password = inputs.get("password") or ""
        if not email or not password:
            return _err()
        try:
            user = transport["call_db"]("users", "get_user_by_email", {"email": email})
        except Exception:
            return _err()
        if not user or not _verify(password, user.get("password_hash") or ""):
            return _err()
        token = secrets.token_urlsafe(32)
        token_hash = _sha256(token)
        expires_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
        transport["call_db"]("sessions", "create_session", {
            "user_id": str(user["id"]),
            "token_hash": token_hash,
            "expires_at": expires_at,
        })
        safe_user = {k: v for k, v in user.items() if k != "password_hash"}
        return {
            "user": safe_user,
            "_response": {"status": 200, "body": {"user": safe_user}, "headers": {}, "cookies": _cookies(token)},
        }
    if action == "logout":
        token = _token_from_request(transport)
        if token:
            try:
                transport["call_db"]("sessions", "delete_session_by_token_hash", {"token_hash": _sha256(token)})
            except Exception:
                pass
        return {
            "ok": True,
            "_response": {"status": 200, "body": {"ok": True}, "headers": {}, "cookies": _cookies("", max_age=0)},
        }
    return _err("Unknown action")
