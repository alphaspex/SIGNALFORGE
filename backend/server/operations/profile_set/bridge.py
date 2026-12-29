import os
import time
import hmac
import hashlib
import base64
import json

ROUTES = [
    {
        "route_id": "profile_set",
        "method": "POST",
        "path": "/api/profile/set",
        "action": "update_profile",
        "auth": "session",
        "rules": [
            {"fn": "validate_session_auth"},
            {"fn": "validate_profile_fields"},
            {"fn": "enforce_rate_limit"}
        ]
    }
]

OUTBOUND_BRIDGES = ["db/users"]

ALLOWED_CALLERS = []

RULES = [
    {"action": "update_profile", "fn": "validate_session_auth"},
    {"action": "update_profile", "fn": "validate_profile_fields"},
    {"action": "update_profile", "fn": "enforce_rate_limit"}
]

_rate_limit_store = {}


def validate_session_auth(inputs, transport):
    secret = os.environ.get('SESSION_SECRET')
    if not secret:
        return False, 'session secret not configured'

    session_token = inputs.get('session_token') or transport.get('session_token')
    if not session_token:
        return False, 'session token required'

    try:
        parts = session_token.split('.')
        if len(parts) != 3:
            return False, 'invalid or expired session'
        payload_b64 = parts[1]
        padding = '=' * (-len(payload_b64) % 4)
        payload_json = base64.urlsafe_b64decode(payload_b64 + padding).decode('utf-8')
        payload = json.loads(payload_json)
        user_id = payload.get('user_id')
        sig_input = parts[0] + '.' + parts[1]
        expected_sig = hmac.new(secret.encode('utf-8'), sig_input.encode('utf-8'), hashlib.sha256).digest()
        actual_sig = base64.urlsafe_b64decode(parts[2] + '=' * (-len(parts[2]) % 4))
        if not hmac.compare_digest(expected_sig, actual_sig):
            return False, 'invalid or expired session'
        transport['_verified_user_id'] = user_id
        return True, ''
    except Exception:
        return False, 'invalid or expired session'


def validate_profile_fields(inputs, transport):
    first_name = inputs.get('first_name')
    last_name = inputs.get('last_name')
    age = inputs.get('age')
    nickname = inputs.get('nickname')

    if not isinstance(first_name, str) or not first_name.strip():
        return False, 'first_name is required'
    if not isinstance(last_name, str) or not last_name.strip():
        return False, 'last_name is required'
    if not isinstance(age, int) or isinstance(age, bool) or age < 1 or age > 120:
        return False, 'age must be an integer between 1 and 120'
    if not isinstance(nickname, str) or not nickname.strip():
        return False, 'nickname is required'

    transport['_validated_profile'] = {
        'first_name': first_name.strip(),
        'last_name': last_name.strip(),
        'age': age,
        'nickname': nickname.strip()
    }
    return True, ''


def enforce_rate_limit(inputs, transport):
    user_id = transport.get('_verified_user_id')
    if not user_id:
        return False, 'session not verified'

    now = time.time()
    window_start = now - 60
    timestamps = [t for t in _rate_limit_store.get(user_id, []) if t > window_start]
    if len(timestamps) >= 10:
        return False, 'rate limit exceeded'
    timestamps.append(now)
    _rate_limit_store[user_id] = timestamps
    return True, ''
