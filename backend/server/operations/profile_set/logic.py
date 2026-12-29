import os
import time
import hmac
import hashlib
import base64
import json

_rate_limit_store = {}


def _verify_session_token(token, secret):
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        payload_b64 = parts[1]
        padding = '=' * (-len(payload_b64) % 4)
        payload_json = base64.urlsafe_b64decode(payload_b64 + padding).decode('utf-8')
        payload = json.loads(payload_json)
        user_id = payload.get('user_id')
        sig_input = parts[0] + '.' + parts[1]
        expected_sig = hmac.new(secret.encode('utf-8'), sig_input.encode('utf-8'), hashlib.sha256).digest()
        actual_sig = base64.urlsafe_b64decode(parts[2] + '=' * (-len(parts[2]) % 4))
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        return user_id
    except Exception:
        return None


def handle(inputs, transport):
    action = transport.get('action') or inputs.get('action')
    if action != 'update_profile':
        return {'success': False, 'error': 'invalid action'}

    secret = os.environ.get('SESSION_SECRET')
    if not secret:
        return {'success': False, 'error': 'session secret not configured'}

    session_token = inputs.get('session_token') or transport.get('session_token')
    if not session_token:
        return {'success': False, 'error': 'session token required'}

    user_id = _verify_session_token(session_token, secret)
    if not user_id:
        return {'success': False, 'error': 'invalid or expired session'}

    now = time.time()
    window_start = now - 60
    timestamps = [t for t in _rate_limit_store.get(user_id, []) if t > window_start]
    if len(timestamps) >= 10:
        return {'success': False, 'error': 'rate limit exceeded'}
    timestamps.append(now)
    _rate_limit_store[user_id] = timestamps

    first_name = inputs.get('first_name')
    last_name = inputs.get('last_name')
    age = inputs.get('age')
    nickname = inputs.get('nickname')

    if not isinstance(first_name, str) or not first_name.strip():
        return {'success': False, 'error': 'first_name is required'}
    if not isinstance(last_name, str) or not last_name.strip():
        return {'success': False, 'error': 'last_name is required'}
    if not isinstance(age, int) or isinstance(age, bool) or age < 1 or age > 120:
        return {'success': False, 'error': 'age must be an integer between 1 and 120'}
    if not isinstance(nickname, str) or not nickname.strip():
        return {'success': False, 'error': 'nickname is required'}

    update_result = transport['call_db']('db/users', 'update_profile', {
        'id': user_id,
        'first_name': first_name.strip(),
        'last_name': last_name.strip(),
        'age': age,
        'nickname': nickname.strip()
    })

    if not update_result or update_result.get('error'):
        return {'success': False, 'error': update_result.get('error', 'update failed') if update_result else 'update failed'}

    mark_result = transport['call_db']('db/users', 'mark_profile_filled', {'id': user_id})

    if not mark_result or mark_result.get('error'):
        return {'success': False, 'error': mark_result.get('error', 'mark_profile_filled failed') if mark_result else 'mark_profile_filled failed'}

    return {
        'success': True,
        'profile': {
            'id': user_id,
            'first_name': first_name.strip(),
            'last_name': last_name.strip(),
            'age': age,
            'nickname': nickname.strip(),
            'profile_filled': True
        }
    }
