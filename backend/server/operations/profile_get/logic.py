import os
import hashlib
import hmac
import base64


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


def handle(inputs, transport):
    """Handle GET /api/profile/get (route_id: profile_get).

    Inputs: id (string)
    Outputs: {success: bool, profile?: {id, email, first_name, last_name, age, nickname, profile_filled}, error?: string}
    """
    secret = os.environ.get('SESSION_SECRET')
    if not secret:
        return {'success': False, 'error': 'auth_failure'}

    token = _extract_token(transport)
    user_id = _verify_session_token(token, secret) if token else None
    if not user_id:
        return {'success': False, 'error': 'auth_failure'}

    target_id = inputs.get('id') or user_id

    db_result = transport['call_db']('db/users', 'get_user_by_id', {'id': target_id})

    if not db_result or not db_result.get('success'):
        return {'success': False, 'error': 'user_not_found'}

    user = db_result.get('user') or db_result.get('profile') or {}
    profile = {
        'id': user.get('id') or target_id,
        'email': user.get('email', ''),
        'first_name': user.get('first_name'),
        'last_name': user.get('last_name'),
        'age': user.get('age'),
        'nickname': user.get('nickname'),
        'profile_filled': bool(user.get('profile_filled', False)),
    }

    return {'success': True, 'profile': profile}
