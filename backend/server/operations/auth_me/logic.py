def handle(inputs, transport):
    result = transport['call_db']('users', 'auth_me', {})
    return {
        'id': result['id'],
        'email': result['email'],
        'created_at': result['created_at']
    }
