import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'email': 'string?', 'employee_id': 'string?', 'name': 'string?', 'role': 'string?', 'status': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'employee': 'dict?', 'employees': 'list?'})
    ctx.uses('json')
    ctx.data('employees-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    def clean(v):
        if isinstance(v, str):
            s = v.strip()
            return s if s else None
        return None
    def result(ok, status, error, employee, employees):
        return {'ok': ok, 'status': status, 'error': error, 'employee': employee, 'employees': employees}
    def err(status, msg):
        return result(False, status, msg, None, None)
    def valid_email(e):
        if not e or '@' not in e:
            return False
        domain = e.split('@', 1)[1]
        return '.' in domain and not domain.startswith('.') and not domain.endswith('.')
    assets = inputs.get('_assets') if isinstance(inputs, dict) else None
    if not isinstance(assets, dict):
        assets = {}
    raw = assets.get('employees-store.json')
    parsed = None
    is_string_asset = isinstance(raw, str)
    if isinstance(raw, str):
        try:
            p = json.loads(raw) if raw.strip() else {}
            parsed = p if isinstance(p, dict) else {}
        except Exception:
            parsed = {}
    elif isinstance(raw, dict):
        parsed = raw
    else:
        parsed = {}
    if isinstance(parsed.get('employees'), dict):
        employees_dict = parsed['employees']
    else:
        employees_dict = {}
    actor_role = clean(inputs.get('actor_role'))
    email = clean(inputs.get('email'))
    employee_id = clean(inputs.get('employee_id'))
    name = clean(inputs.get('name'))
    role = clean(inputs.get('role'))
    status_val = clean(inputs.get('status'))
    has_mutable = name is not None or email is not None or role is not None or status_val is not None
    def sorted_list():
        out = []
        for k in sorted(employees_dict.keys()):
            rec = employees_dict[k]
            if isinstance(rec, dict):
                out.append(rec)
        return out
    def write_back():
        try:
            parsed['employees'] = employees_dict
            if is_string_asset:
                assets['employees-store.json'] = json.dumps(parsed)
            elif not isinstance(raw, dict):
                assets['employees-store.json'] = parsed
        except Exception:
            pass
    if not has_mutable:
        if employee_id is None:
            return result(True, 200, None, None, sorted_list())
        rec = employees_dict.get(employee_id)
        if not isinstance(rec, dict):
            return err(404, 'employee not found: ' + employee_id)
        return result(True, 200, None, rec, [rec])
    if actor_role != 'Administrator':
        return err(403, 'forbidden: only Administrator may create, update, or assign role')
    existing = employees_dict.get(employee_id) if employee_id else None
    if isinstance(existing, dict):
        if email is not None and not valid_email(email):
            return err(400, 'invalid email')
        updated = dict(existing)
        updated['employee_id'] = employee_id
        if name is not None:
            updated['name'] = name
        if email is not None:
            updated['email'] = email
        if role is not None:
            updated['role'] = role
        if status_val is not None:
            updated['status'] = status_val
        employees_dict[employee_id] = updated
        write_back()
        return result(True, 200, None, updated, None)
    if employee_id is not None:
        if name is not None and email is not None and role is not None:
            if not valid_email(email):
                return err(400, 'invalid email')
        else:
            return err(404, 'employee not found: ' + employee_id)
        new_id = employee_id
    else:
        if name is None:
            return err(400, 'missing required field: name')
        if email is None:
            return err(400, 'missing required field: email')
        if not valid_email(email):
            return err(400, 'invalid email')
        if role is None:
            return err(400, 'missing required field: role')
        n = 1
        while ('emp-' + str(n)) in employees_dict:
            n += 1
        new_id = 'emp-' + str(n)
    record = {'employee_id': new_id, 'name': name, 'email': email, 'role': role, 'status': status_val if status_val is not None else 'active'}
    employees_dict[new_id] = record
    write_back()
    return result(True, 201, None, record, None)
# <<< handle
