import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'booking_id': 'string?', 'customer_id': 'string?', 'date': 'string?', 'status': 'string?', 'title': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'booking': 'dict?', 'bookings': 'list?'})
    ctx.uses('json')
    ctx.data('bookings-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    if not isinstance(inputs, dict):
        inputs = {}
    def _present(v):
        return v is not None and str(v).strip() != ''
    def _val(k):
        v = inputs.get(k)
        return str(v).strip() if _present(v) else None
    def _result(ok, status, error=None, booking=None, bookings=None):
        return {'ok': ok, 'status': status, 'error': error, 'booking': booking, 'bookings': bookings}
    def _norm(b):
        c = dict(b)
        if not _present(c.get('date')) and _present(c.get('due_date')):
            c['date'] = c.get('due_date')
        if not _present(c.get('due_date')) and _present(c.get('date')):
            c['due_date'] = c.get('date')
        return c
    store = {'bookings': {}}
    assets = inputs.get('_assets') if isinstance(inputs, dict) else None
    raw = assets.get('bookings-store.json') if isinstance(assets, dict) else None
    parsed = None
    if isinstance(raw, dict):
        parsed = raw
    elif isinstance(raw, str) and raw.strip() != '':
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = None
    if isinstance(parsed, dict) and isinstance(parsed.get('bookings'), dict):
        store = {'bookings': parsed.get('bookings')}
    bookings_map = store['bookings']
    def _persist():
        try:
            if isinstance(assets, dict):
                cur = assets.get('bookings-store.json')
                if isinstance(cur, dict):
                    cur.clear()
                    cur.update(store)
                elif isinstance(cur, str):
                    assets['bookings-store.json'] = json.dumps(store)
                else:
                    assets['bookings-store.json'] = store
        except Exception:
            pass
    role = _val('actor_role')
    role = role.lower() if role else ''
    can_write = role in ('admin', 'staff')
    if 'status' in inputs and inputs.get('status') is not None and str(inputs.get('status')).strip() == '':
        return _result(False, 400, 'status must not be empty')
    booking_id = _val('booking_id')
    title = _val('title')
    customer_id = _val('customer_id')
    date_val = _val('date') or _val('due_date')
    status_val = _val('status')
    status_norm = status_val.lower() if status_val else None
    has_mutable = title is not None or customer_id is not None or date_val is not None or status_norm is not None
    if booking_id is not None:
        if has_mutable:
            if not can_write:
                return _result(False, 403, 'forbidden: write requires admin or staff role')
            existing = bookings_map.get(booking_id)
            if not isinstance(existing, dict):
                return _result(False, 404, 'booking not found')
            updated = dict(existing)
            if title is not None:
                updated['title'] = title
            if customer_id is not None:
                updated['customer_id'] = customer_id
            if date_val is not None:
                updated['date'] = date_val
                updated['due_date'] = date_val
            if status_norm is not None:
                updated['status'] = status_norm
            updated['booking_id'] = booking_id
            bookings_map[booking_id] = updated
            _persist()
            return _result(True, 200, None, _norm(updated), None)
        else:
            existing = bookings_map.get(booking_id)
            if not isinstance(existing, dict):
                return _result(False, 404, 'booking not found')
            return _result(True, 200, None, _norm(existing), None)
    if title is not None:
        if not can_write:
            return _result(False, 403, 'forbidden: write requires admin or staff role')
        max_n = 0
        for k in bookings_map.keys():
            ks = str(k)
            if ks.startswith('booking-'):
                suffix = ks[len('booking-'):]
                if suffix.isdigit():
                    n = int(suffix)
                    if n > max_n:
                        max_n = n
        n = max_n + 1
        new_id = 'booking-' + str(n)
        while new_id in bookings_map:
            n += 1
            new_id = 'booking-' + str(n)
        booking = {'booking_id': new_id, 'title': title, 'customer_id': customer_id, 'date': date_val, 'due_date': date_val, 'status': status_norm if status_norm else 'pending'}
        bookings_map[new_id] = booking
        _persist()
        return _result(True, 201, None, dict(booking), None)
    result_list = []
    for bid in sorted(bookings_map.keys(), key=lambda x: str(x)):
        b = bookings_map.get(bid)
        if not isinstance(b, dict):
            continue
        if customer_id is not None and str(b.get('customer_id') or '') != customer_id:
            continue
        if status_norm is not None and str(b.get('status') or '').lower() != status_norm:
            continue
        result_list.append(_norm(b))
    return _result(True, 200, None, None, result_list)
# <<< handle
