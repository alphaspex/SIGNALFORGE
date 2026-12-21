import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'customer_id': 'string?', 'email': 'string?', 'name': 'string?', 'phone': 'string?', 'status': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'customers': 'list?', 'customer': 'dict?'})
    ctx.uses('json')
    ctx.data('customers-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    def err(status, msg):
        return {'ok': False, 'status': status, 'error': msg}
    def clean(v):
        if v is None:
            return None
        s = v.strip()
        return s if s != '' else None
    raw = {}
    for k in ('actor_role', 'customer_id', 'name', 'email', 'phone', 'status'):
        v = inputs.get(k)
        if v is not None and not isinstance(v, str):
            return err(400, 'invalid field type: ' + k)
        raw[k] = clean(v)
    role = raw['actor_role']
    customer_id = raw['customer_id']
    name = raw['name']
    email = raw['email']
    phone = raw['phone']
    status_val = raw['status']
    if role not in ('Administrator', 'Manager', 'Staff', 'Regular'):
        return err(403, 'forbidden')
    is_admin_mgr = role in ('Administrator', 'Manager')
    is_regular = role == 'Regular'
    store = {'customers': {}}
    assets = inputs.get('_assets') or {}
    text = assets.get('customers-store.json') if isinstance(assets, dict) else None
    if isinstance(text, dict):
        text = text.get('text') or text.get('content') or text.get('data')
        if isinstance(text, dict):
            parsed = text
            if isinstance(parsed.get('customers'), dict):
                store = {'customers': parsed['customers']}
            text = None
    if isinstance(text, str) and text.strip() != '':
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict) and isinstance(parsed.get('customers'), dict):
                store = {'customers': parsed['customers']}
        except Exception:
            store = {'customers': {}}
    customers = store['customers']
    def write_back():
        try:
            serialized = json.dumps(store)
            a = inputs.get('_assets')
            if isinstance(a, dict):
                entry = a.get('customers-store.json')
                if isinstance(entry, dict):
                    if 'text' in entry:
                        entry['text'] = serialized
                    elif 'content' in entry:
                        entry['content'] = serialized
                    else:
                        entry['text'] = serialized
                else:
                    a['customers-store.json'] = serialized
        except Exception:
            pass
    def valid_email(e):
        if '@' not in e:
            return False
        after = e.split('@', 1)[1]
        return '.' in after
    def find_active(cid):
        rec = customers.get(cid)
        if not isinstance(rec, dict):
            return None
        if rec.get('status') == 'deleted':
            return None
        return rec
    def dup_email(e, exclude_id=None):
        low = e.lower()
        for cid, rec in customers.items():
            if exclude_id is not None and cid == exclude_id:
                continue
            if not isinstance(rec, dict):
                continue
            if rec.get('status') == 'deleted':
                continue
            existing = rec.get('email')
            if isinstance(existing, str) and existing.strip().lower() == low:
                return True
        return False
    def pub(rec, cid):
        return {'id': cid, 'name': rec.get('name'), 'email': rec.get('email'), 'phone': rec.get('phone'), 'status': rec.get('status', 'active')}
    if not customer_id:
        if name is not None or email is not None or phone is not None:
            if not is_admin_mgr:
                return err(403, 'forbidden')
            if not name or not email:
                return err(400, 'name and email are required')
            if not valid_email(email):
                return err(400, 'invalid email')
            st = status_val if status_val is not None else 'active'
            if st not in ('active', 'inactive', 'deleted'):
                return err(400, 'invalid status')
            if st == 'deleted':
                return err(400, 'invalid status')
            if dup_email(email):
                return err(409, 'duplicate email')
            max_n = 0
            for cid in customers.keys():
                if isinstance(cid, str) and cid.startswith('cust-'):
                    suffix = cid[5:]
                    if suffix.isdigit():
                        n = int(suffix)
                        if n > max_n:
                            max_n = n
            new_id = 'cust-' + str(max_n + 1)
            rec = {'name': name, 'email': email, 'phone': phone, 'status': st}
            customers[new_id] = rec
            write_back()
            return {'ok': True, 'status': 201, 'customer': pub(rec, new_id)}
        else:
            if is_regular:
                return err(403, 'forbidden')
            if status_val is not None and status_val not in ('active', 'inactive', 'deleted'):
                return err(400, 'invalid status')
            out = []
            for cid in sorted(customers.keys()):
                rec = customers[cid]
                if not isinstance(rec, dict):
                    continue
                if rec.get('status') == 'deleted':
                    continue
                if status_val is not None and rec.get('status', 'active') != status_val:
                    continue
                out.append(pub(rec, cid))
            return {'ok': True, 'status': 200, 'customers': out}
    else:
        if status_val is not None and status_val not in ('active', 'inactive', 'deleted'):
            return err(400, 'invalid status')
        if status_val == 'deleted':
            if not is_admin_mgr:
                return err(403, 'forbidden')
            rec = find_active(customer_id)
            if rec is None:
                return err(404, 'customer not found')
            rec['status'] = 'deleted'
            write_back()
            return {'ok': True, 'status': 200, 'customer': pub(rec, customer_id)}
        has_mutable = name is not None or email is not None or phone is not None or status_val is not None
        if not has_mutable:
            rec = find_active(customer_id)
            if rec is None:
                return err(404, 'customer not found')
            return {'ok': True, 'status': 200, 'customer': pub(rec, customer_id)}
        rec = find_active(customer_id)
        if rec is None:
            return err(404, 'customer not found')
        if email is not None and not valid_email(email):
            return err(400, 'invalid email')
        if email is not None and dup_email(email, exclude_id=customer_id):
            return err(409, 'duplicate email')
        if name is not None:
            rec['name'] = name
        if email is not None:
            rec['email'] = email
        if phone is not None:
            rec['phone'] = phone
        if status_val is not None:
            rec['status'] = status_val
        write_back()
        return {'ok': True, 'status': 200, 'customer': pub(rec, customer_id)}
# <<< handle
