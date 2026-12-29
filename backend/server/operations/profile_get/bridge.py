import os
import hashlib
import hmac
import base64


ROUTES = [
    {
        "action": "profile_get",
        "auth": "session_or_token",
        "method": "GET",
        "path": "/api/profile/get",
        "route_id": "profile_get",
        "rules": [],
    }
]

OUTBOUND_BRIDGES = []

ALLOWED_CALLERS = []

RULES = []


def _verify_session_token(token, secret):
    """Verify a session token signed with SESSION_SECRET.

    Expected token format: base64url(user_id:timestamp:signature)
    where signature = HMAC-SHA256(secret, user_id:timestamp).
    Returns the user id string if valid, else None.
    """
    if not token or not secret:
        return None
    try:
        decoded = base64.urlsafe_b64decode(token + '==').decode('utf-8')
        parts = decoded.split(':')
        if len(parts) != 3:
            return None
        user_id, timestamp, signature = parts
        expected = hmac.new(
            secret.encode('utf-8'),
            f'{user_id}:{timestamp}'.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        return user_id
    except Exception:
        return None


def _extract_token(transport):
    """Extract bearer token from Authorization header or session cookie."""
    headers = transport.get('headers') or {}
    auth_header = headers.get('Authorization') or headers.get('authorization') or ''
    if auth_header.startswith('Bearer '):
        return auth_header[7:].strip()
    cookies = transport.get('cookies') or {}
    session_cookie = cookies.get('session') or cookies.get('session_token')
    if session_cookie:
        return session_cookie
    return None


def auth_guard(inputs, transport):
    """Validate session_or_token auth for profile_get route."""
    secret = os.environ.get('SESSION_SECRET')
    if not secret:
        return False, 'auth_failure'
    token = _extract_token(transport)
    user_id = _verify_session_token(token, secret) if token else None
    if not user_id:
        return False, 'auth_failure'
    return True, ''


def validate_inputs(inputs, transport):
    """Validate profile_get inputs."""
    if not isinstance(inputs, dict):
        return False, 'invalid_inputs'
    target_id = inputs.get('id')
    if target_id is not None and not isinstance(target_id, str):
        return False, 'invalid_id'
    return True, ''
