import hashlib
from datetime import datetime, timezone


def _unauth(msg="unauthenticated"):
    return {"_response": {"status": 401, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _extract_token(transport):
    cookies = transport.get("cookies") or {}
    for name in ("sid", "session", "session_id", "session_token", "token"):
        v = cookies.get(name)
        if v:
            return str(v).strip()
    headers = transport.get("headers") or {}
    # headers keys are lowercase/raw per cheat-sheet; check variants
    auth = headers.get("authorization") or headers.get("Authorization") or ""
    if auth:
        parts = str(auth).split(None, 1)
        if len(parts) == 2 and parts[0].lower() == "bearer" and parts[1].strip():
            return parts[1].strip()
        if len(parts) == 1 and parts[0].strip():
            return parts[0].strip()
    return None


def _is_expired(expires_at):
    if not expires_at:
        return True
    if isinstance(expires_at, datetime):
        exp = expires_at
    else:
        s = str(expires_at).strip()
        try:
            exp = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return False
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    return exp <= datetime.now(timezone.utc)


def handle(inputs, transport):
    action = transport.get("action") or "get_current_user"
    if action != "get_current_user":
        return _unauth("unknown action")

    token = _extract_token(transport)
    if not token:
        return _unauth()

    token_hash = hashlib.sha256(token.encode()).hexdigest()

    session = None
    # Try hashed token first, then raw token as fallback for compatibility
    for candidate in (token_hash, token):
        try:
            res = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": candidate})
        except Exception:
            continue
        if res and res.get("found") and res.get("user_id"):
            session = res
            break
        if candidate == token_hash and token == token_hash:
            break

    if not session:
        return _unauth()

    if _is_expired(session.get("expires_at")):
        return _unauth("session expired")

    try:
        user_res = transport["call_db"]("users", "get_user_by_id", {"id": session["user_id"]})
    except Exception:
        return _unauth()

    if not user_res or not user_res.get("id"):
        return _unauth()

    user = {k: v for k, v in user_res.items() if k != "password_hash"}
    return {"user": user}
