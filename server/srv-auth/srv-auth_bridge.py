# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/api/auth/register', 'POST', 'auth-register')
    ctx.route('/api/auth/login', 'POST', 'auth-login')
    ctx.route('/api/auth/session', 'GET', 'auth-session')
    ctx.feeds('srv-auth')
    ctx.validate({'route_id': 'auth-register', 'require': ['email', 'password'], 'optional': ['name', 'actor_role'], 'types': {'email': 'string', 'password': 'string', 'name': 'string', 'actor_role': 'string'}, 'non_empty': ['email', 'password'], 'forbid': ['password_hash'], 'pass_through_plaintext': ['email', 'password', 'name', 'actor_role'], 'hashing': 'logic_only'})
    ctx.validate({'route_id': 'auth-login', 'require': ['email', 'password'], 'optional': ['name', 'actor_role'], 'types': {'email': 'string', 'password': 'string', 'name': 'string', 'actor_role': 'string'}, 'non_empty': ['email', 'password'], 'forbid': ['password_hash'], 'pass_through_plaintext': ['email', 'password', 'name', 'actor_role'], 'hashing': 'logic_only'})
    ctx.validate({'route_id': 'auth-session', 'require': ['token'], 'types': {'token': 'string'}, 'non_empty': ['token'], 'forbid': ['password_hash'], 'token_source': ['Authorization header', 'query param token'], 'token_from_body': False, 'bearer_handling': 'strip Bearer prefix if present, trim whitespace, empty after Bearer is missing'})
# <<< declare_bridge
