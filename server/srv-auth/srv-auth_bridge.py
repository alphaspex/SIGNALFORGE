# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/api/auth/signup', 'POST', 'auth-signup')
    ctx.route('/api/auth/login', 'POST', 'auth-login')
    ctx.feeds('srv-auth')
    ctx.validate({'field': 'email', 'required': True, 'type': 'string'})
    ctx.validate({'field': 'password', 'required': True, 'type': 'string'})
    ctx.validate({'field': 'name', 'required': False, 'type': 'string'})
# <<< declare_bridge
