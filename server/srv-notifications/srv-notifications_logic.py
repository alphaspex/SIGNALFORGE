import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'due_date': 'string?', 'message': 'string?', 'notification_id': 'string?', 'status': 'string?', 'title': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'notification': 'dict?', 'notifications': 'list?'})
    ctx.uses('json')
    ctx.data('notifications-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    def clean(v):
        if v is None:
            return None
        if not isinstance(v, str):
            v = str(v)
        v = v.strip()
        return v if v else None
    def fail(status, error):
        return {'ok': False, 'status': status, 'error': error, 'notification': None, 'notifications': None}
    actor_role = clean(inputs.get('actor_role'))
    notification_id = clean(inputs.get('notification_id'))
    title = clean(inputs.get('title'))
    message = clean(inputs.get('message'))
    status_val = clean(inputs.get('status'))
    due_date = clean(inputs.get('due_date'))
    read_roles = {'admin', 'manager', 'viewer', 'user', 'employee'}
    if not actor_role or actor_role not in read_roles:
        return fail(403, 'forbidden')
    mutable_present = title is not None or message is not None or status_val is not None or due_date is not None
    if notification_id is not None and mutable_present:
        op = 'update'
    elif notification_id is not None:
        op = 'read'
    elif title is not None or message is not None:
        op = 'create'
    else:
        op = 'list'
    if op in ('create', 'update') and actor_role != 'admin':
        return fail(403, 'forbidden')
    raw = None
    try:
        raw = inputs.get('_assets', {}).get('notifications-store.json')
    except Exception:
        raw = None
    is_dict_asset = isinstance(raw, dict)
    if isinstance(raw, dict):
        store = raw
    elif isinstance(raw, str):
        try:
            parsed = json.loads(raw) if raw.strip() else {}
            store = parsed if isinstance(parsed, dict) else {}
        except Exception:
            store = {}
    else:
        store = {}
    notifications_obj = store.get('notifications') if isinstance(store, dict) else None
    if not isinstance(notifications_obj, dict):
        notifications_obj = {}
    def write_back():
        try:
            store['notifications'] = notifications_obj
        except Exception:
            pass
        if not is_dict_asset:
            try:
                inputs['_assets']['notifications-store.json'] = store
            except Exception:
                pass
    if op == 'list':
        items = [notifications_obj[k] for k in sorted(notifications_obj.keys(), key=str)]
        return {'ok': True, 'status': 200, 'error': None, 'notification': None, 'notifications': items}
    if op == 'read':
        if notification_id not in notifications_obj:
            return fail(404, 'notification not found')
        return {'ok': True, 'status': 200, 'error': None, 'notification': notifications_obj[notification_id], 'notifications': None}
    if op == 'create':
        if title is None and message is None:
            return fail(400, 'title or message required')
        n = 1
        while f'notif-{n}' in notifications_obj:
            n += 1
        nid = f'notif-{n}'
        notif = {'id': nid, 'title': title or '', 'message': message or '', 'status': status_val or '', 'due_date': due_date or ''}
        notifications_obj[nid] = notif
        write_back()
        return {'ok': True, 'status': 201, 'error': None, 'notification': notif, 'notifications': None}
    if op == 'update':
        if notification_id not in notifications_obj:
            return fail(404, 'notification not found')
        notif = notifications_obj[notification_id]
        if not isinstance(notif, dict):
            notif = {'id': notification_id}
            notifications_obj[notification_id] = notif
        if title is not None:
            notif['title'] = title
        if message is not None:
            notif['message'] = message
        if status_val is not None:
            notif['status'] = status_val
        if due_date is not None:
            notif['due_date'] = due_date
        write_back()
        return {'ok': True, 'status': 200, 'error': None, 'notification': notif, 'notifications': None}
    return fail(400, 'invalid operation')
# <<< handle
