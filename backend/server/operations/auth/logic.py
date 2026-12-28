import base64
import hashlib
import hmac
import os
import time

ITERATIONS = 210000
TOKEN_TTL = 86400


def _response(status, body):
    result = {"statusCode": status, "body": body}
    for key, value in body.items():
        result[key] = value
    return result


def _error(status, message):
    return _response(status, {"error": message})


def _get_secret():
    return os.environ.get("AUTH_SECRET", "")


def _mint_token(user_id):
    secret = _get_secret()
    if not secret:
        return None
    expiry = int(time.time()) + TOKEN_TTL
    payload = f"{user_id}:{expiry}"
    sig = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    token = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=") + "." + base64.urlsafe_b64encode(sig).decode().rstrip("=")
    return token


def _verify_token(token):
    secret = _get_secret()
    if not secret or not isinstance(token, str) or "." not in token:
        return None
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        payload = base64.urlsafe_b64decode(payload_b64 + "=" * (-len(payload_b64) % 4)).decode()
        sig = base64.urlsafe_b64decode(sig_b64 + "=" * (-len(sig_b64) % 4))
        expected = hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(sig, expected):
            return None
        user_id_str, expiry_str = payload.split(":", 1)
        if int(expiry_str) < int(time.time()):
            return None
        return int(user_id_str)
    except Exception:
        return None


def _call(transport, service, action, payload):
    fn = None
    if isinstance(transport, dict):
        fn = transport.get("call_db") or transport.get("call_service")
    if fn is None:
        raise RuntimeError("transport call function unavailable")
    try:
        return fn(service, action, payload)
    except TypeError:
        pass
    try:
        return fn(f"{service}.{action}", payload)
    except TypeError:
        pass
    return fn(f"{service}.{action}", action, payload)


def _extract_row(result):
    if result is None:
        return None
    if isinstance(result, list):
        return _extract_row(result[0]) if result else None
    if isinstance(result, int):
        return {"id": result}
    if isinstance(result, dict):
        for key in ("user", "row", "data", "result"):
            nested = result.get(key)
            if isinstance(nested, (dict, list)):
                extracted = _extract_row(nested)
                if extracted is not None:
                    return extracted
        if "id" in result or "email" in result or "password_hash" in result:
            return result
        return result
    return None


def _validate(inputs):
    email = inputs.get("email")
    password = inputs.get("password")
    if not isinstance(email, str) or not email.strip():
        return None, None, _error(400, "email is required")
    if not isinstance(password, str) or not password:
        return None, None, _error(400, "password is required")
    if "@" not in email:
        return None, None, _error(400, "invalid email")
    return email, password, None


def _is_duplicate(exc):
    text = str(exc).lower()
    return any(k in text for k in ("duplicate", "unique", "23505", "already exists", "conflict"))


def _handle_register(inputs, transport):
    email, password, err = _validate(inputs)
    if err:
        return err
    if not _get_secret():
        return _error(500, "server configuration error")
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    stored_hash = f"pbkdf2${ITERATIONS}${salt.hex()}${digest.hex()}"
    try:
        result = _call(transport, "db/users", "users.create", {"email": email, "password_hash": stored_hash})
    except Exception as exc:
        if _is_duplicate(exc):
            return _error(409, "email already registered")
        return _error(500, "registration failed")
    row = _extract_row(result)
    user_id = row.get("id") if isinstance(row, dict) else None
    user_email = (row.get("email") if isinstance(row, dict) else None) or email
    if user_id is None:
        try:
            fetched = _extract_row(_call(transport, "db/users", "users.get_by_email", {"email": email}))
            if fetched:
                user_id = fetched.get("id")
                user_email = fetched.get("email") or user_email
        except Exception:
            pass
    if user_id is None:
        return _error(500, "registration failed")
    try:
        user_id = int(user_id)
    except Exception:
        return _error(500, "registration failed")
    token = _mint_token(user_id)
    if not token:
        return _error(500, "server configuration error")
    return _response(201, {"token": token, "user": {"id": user_id, "email": user_email}, "profile_completed": False})


def _handle_login(inputs, transport):
    email, password, err = _validate(inputs)
    if err:
        return err
    if not _get_secret():
        return _error(500, "server configuration error")
    try:
        result = _call(transport, "db/users", "users.get_by_email", {"email": email})
    except Exception:
        return _error(401, "invalid credentials")
    row = _extract_row(result)
    if not row or not isinstance(row, dict):
        return _error(401, "invalid credentials")
    stored = row.get("password_hash")
    if not isinstance(stored, str) or not stored:
        return _error(401, "invalid credentials")
    try:
        parts = stored.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2":
            return _error(401, "invalid credentials")
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_hex = parts[3]
        computed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
        if not hmac.compare_digest(computed.hex(), expected_hex):
            return _error(401, "invalid credentials")
    except Exception:
        return _error(401, "invalid credentials")
    user_id = row.get("id")
    if user_id is None:
        return _error(401, "invalid credentials")
    try:
        user_id = int(user_id)
    except Exception:
        return _error(401, "invalid credentials")
    user_email = row.get("email") or email
    profile_completed = False
    try:
        profile_result = _call(transport, "db/profiles", "profiles.get_by_user_id", {"user_id": user_id})
        profile = _extract_row(profile_result)
        if isinstance(profile, dict) and profile:
            def _nonempty(v):
                return isinstance(v, str) and bool(v.strip())
            age = profile.get("age")
            try:
                age_ok = age is not None and float(age) > 0
            except Exception:
                age_ok = False
            profile_completed = bool(_nonempty(profile.get("first_name")) and _nonempty(profile.get("last_name")) and _nonempty(profile.get("nickname")) and age_ok)
    except Exception:
        profile_completed = False
    token = _mint_token(user_id)
    if not token:
        return _error(500, "server configuration error")
    return _response(200, {"token": token, "user": {"id": user_id, "email": user_email}, "profile_completed": profile_completed})


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        return _error(400, "invalid request")
    action = inputs.get("action")
    if not action and isinstance(transport, dict):
        action = transport.get("action")
    if action == "register":
        return _handle_register(inputs, transport)
    if action == "login":
        return _handle_login(inputs, transport)
    return _error(400, "unknown action")
