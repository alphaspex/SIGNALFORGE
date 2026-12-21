# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.route('/api/employees', 'GET', 'employees-list')
    ctx.route('/api/employees', 'POST', 'employees-create')
    ctx.route('/api/employees/:employee_id', 'PUT', 'employees-update')
    ctx.feeds('srv-employees')
    ctx.validate({'route_id': 'employees-update', 'field': 'employee_id', 'required': True, 'type': 'string', 'non_empty': True})
    ctx.validate({'field': 'actor_role', 'type': 'string', 'required': False})
    ctx.validate({'field': 'employee_id', 'type': 'string', 'required': False})
    ctx.validate({'field': 'name', 'type': 'string', 'required': False})
    ctx.validate({'field': 'email', 'type': 'string', 'required': False})
    ctx.validate({'field': 'role', 'type': 'string', 'required': False})
    ctx.validate({'field': 'status', 'type': 'string', 'required': False})
# <<< declare_bridge
