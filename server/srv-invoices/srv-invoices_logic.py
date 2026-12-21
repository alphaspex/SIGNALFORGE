import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'invoice_id': 'string?', 'customer_id': 'string?', 'amount': 'float?', 'status': 'string?', 'due_date': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'invoice': 'dict?', 'invoices': 'list?'})
    ctx.uses('json')
    ctx.data('invoices-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    # RBAC (documented): Administrator/Manager full access.
    # Staff assigned-only and Regular user own-only cannot be enforced
    # because no actor_id is available in the frozen contract (do not invent one).
    # Fallback: Staff/Regular user are read-only (403 on create/update);
    # unknown/missing role denied (401 missing, 403 unknown).
    # Presence-inference dispatch (no route/method knowledge):
    #  invoice_id + mutating fields = update; invoice_id alone = get;
    #  no invoice_id + customer_id/amount = create; otherwise = list.
    # Lifecycle: draft->{draft,sent,overdue,cancelled}, sent->{sent,paid,overdue,cancelled},
    #  overdue->{overdue,paid,sent,cancelled}, paid->{paid}, cancelled->{cancelled}.
    #  Terminal paid/cancelled: changing status away -> 400; same-status edits allowed.
    def _err(status, msg):
        return {'ok': False, 'status': status, 'error': msg, 'invoice': None, 'invoices': None}
    def _ok(status, invoice=None, invoices=None):
        return {'ok': True, 'status': status, 'error': None, 'invoice': invoice, 'invoices': invoices}
    try:
        if not isinstance(inputs, dict):
            return _err(400, 'invalid inputs')
        allowed_status = {'draft', 'sent', 'paid', 'overdue', 'cancelled'}
        transitions = {'draft': {'draft', 'sent', 'overdue', 'cancelled'}, 'sent': {'sent', 'paid', 'overdue', 'cancelled'}, 'overdue': {'overdue', 'paid', 'sent', 'cancelled'}, 'paid': {'paid'}, 'cancelled': {'cancelled'}}
        assets = inputs.get('_assets') if isinstance(inputs.get('_assets'), dict) else {}
        raw = assets.get('invoices-store.json') if isinstance(assets, dict) else None
        store = None
        raw_dict = None
        if isinstance(raw, dict):
            raw_dict = raw
            store = raw
        elif isinstance(raw, str) and raw.strip():
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    store = parsed
            except Exception:
                store = None
        if not isinstance(store, dict):
            store = {'invoices': {}}
        if not isinstance(store.get('invoices'), dict):
            store['invoices'] = {}
        invoices_map = store['invoices']
        def _persist():
            try:
                if isinstance(raw_dict, dict):
                    raw_dict['invoices'] = invoices_map
                if isinstance(assets, dict):
                    assets['invoices-store.json'] = store
            except Exception:
                pass
        role_raw = inputs.get('actor_role')
        if role_raw is None or (isinstance(role_raw, str) and not role_raw.strip()):
            return _err(401, 'missing actor_role')
        if not isinstance(role_raw, str):
            return _err(403, 'unknown actor_role')
        role = role_raw.strip().lower()
        full_roles = {'administrator', 'manager'}
        readonly_roles = {'staff', 'regular user', 'regular', 'user'}
        if role in full_roles:
            can_write = True
        elif role in readonly_roles:
            can_write = False
        else:
            return _err(403, 'unknown actor_role')
        def _present(k):
            return k in inputs and inputs.get(k) is not None
        for field in ('customer_id', 'due_date', 'invoice_id', 'status'):
            if _present(field):
                v = inputs.get(field)
                if not isinstance(v, str) or not v.strip():
                    return _err(400, field + ' must be a non-empty string')
        if _present('amount'):
            t = inputs.get('amount')
            if isinstance(t, bool) or not isinstance(t, (int, float)):
                return _err(400, 'amount must be a number')
            if t < 0:
                return _err(400, 'amount must not be negative')
        status_val = None
        if _present('status'):
            status_val = inputs.get('status').strip().lower()
            if status_val not in allowed_status:
                return _err(400, 'invalid status')
        has_invoice_id = _present('invoice_id')
        mutating = _present('customer_id') or _present('amount') or _present('due_date') or _present('status')
        if has_invoice_id:
            inv_id = inputs.get('invoice_id').strip()
            if mutating:
                if not can_write:
                    return _err(403, 'read-only role cannot update invoices')
                existing = invoices_map.get(inv_id)
                if not isinstance(existing, dict):
                    return _err(404, 'invoice not found')
                if _present('status'):
                    cur = existing.get('status')
                    cur_norm = cur.strip().lower() if isinstance(cur, str) else None
                    if cur_norm in transitions and status_val not in transitions[cur_norm]:
                        return _err(400, 'invalid status transition')
                updated = dict(existing)
                if _present('customer_id'):
                    updated['customer_id'] = inputs.get('customer_id').strip()
                if _present('amount'):
                    updated['amount'] = float(inputs.get('amount'))
                if _present('due_date'):
                    updated['due_date'] = inputs.get('due_date').strip()
                if _present('status'):
                    updated['status'] = status_val
                updated['invoice_id'] = inv_id
                invoices_map[inv_id] = updated
                _persist()
                return _ok(200, invoice=dict(updated))
            else:
                existing = invoices_map.get(inv_id)
                if not isinstance(existing, dict):
                    return _err(404, 'invoice not found')
                return _ok(200, invoice=dict(existing))
        elif _present('customer_id') or _present('amount'):
            if not can_write:
                return _err(403, 'read-only role cannot create invoices')
            n = len(invoices_map) + 1
            new_id = 'inv-' + str(n)
            while new_id in invoices_map:
                n += 1
                new_id = 'inv-' + str(n)
            record = {'invoice_id': new_id, 'customer_id': inputs.get('customer_id').strip() if _present('customer_id') else None, 'amount': float(inputs.get('amount')) if _present('amount') else None, 'due_date': inputs.get('due_date').strip() if _present('due_date') else None, 'status': status_val if _present('status') else 'draft'}
            invoices_map[new_id] = record
            _persist()
            return _ok(201, invoice=dict(record))
        else:
            result = []
            for key in sorted(invoices_map.keys(), key=str):
                rec = invoices_map.get(key)
                if not isinstance(rec, dict):
                    continue
                if _present('status'):
                    rec_status = rec.get('status')
                    rec_status_norm = rec_status.strip().lower() if isinstance(rec_status, str) else rec_status
                    if rec_status_norm != status_val:
                        continue
                if _present('customer_id') and rec.get('customer_id') != inputs.get('customer_id').strip():
                    continue
                result.append(dict(rec))
            return _ok(200, invoices=result)
    except Exception as e:
        return {'ok': False, 'status': 500, 'error': str(e), 'invoice': None, 'invoices': None}
# <<< handle
