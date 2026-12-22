# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/auth/signup', 'POST', 'auth_signup')
    ctx.route('/auth/login', 'POST', 'auth_login')
    ctx.route('/auth/google', 'POST', 'auth_google')
    ctx.route('/auth/forgot-password', 'POST', 'auth_forgot_password')
    ctx.route('/auth/me', 'GET', 'auth_me')
    ctx.route('/auth/logout', 'POST', 'auth_logout')
    ctx.feeds('auth_api')
    ctx.validate({'action': 'string?', 'email': 'string?', 'password': 'string?', 'role': 'string?', 'google_id': 'string?', 'reset_token': 'string?', 'confirm_password': 'string?'})
# <<< declare_bridge
