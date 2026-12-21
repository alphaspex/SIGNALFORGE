import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'customer_id': 'string?', 'order_id': 'string?', 'quantity': 'float?', 'status': 'string?', 'total': 'float?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'order': 'dict?', 'orders': 'list?'})
    ctx.uses('json')
    ctx.data('orders-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    # Assumption (per instructions): actor_role='admin' has full access; actor_role='customer' is restricted to own orders (customer_id must match order's customer_id). Other/missing roles denied.
    # Assumption: mutating the injected asset dict (and reassigning serialized form if it was a string) triggers write-back persistence by the framework.
    assets = inputs.get('_assets') or {}
    raw = assets.get('orders-store.json')
    store = None
    was_string = False
    if isinstance(raw, str):
        was_string = True
        try:
            store = json.loads(raw) if raw.strip() else {'orders': {}}
        except Exception:
            store = {'orders': {}}
    elif isinstance(raw, dict):
        store = raw
    else:
        store = {'orders': {}}
    if not isinstance(store, dict):
        store = {'orders': {}}
    orders = store.get('orders')
    if not isinstance(orders, dict):
        orders = {}
        store['orders'] = orders
    def persist():
        store['orders'] = orders
        try:
            if was_string:
                assets['orders-store.json'] = json.dumps(store)
            elif isinstance(raw, dict):
                raw.clear()
                raw.update(store)
            else:
                assets['orders-store.json'] = store
        except Exception:
            pass
    def err(status, msg):
        return {'ok': False, 'status': status, 'error': msg}
    actor_role = inputs.get('actor_role')
    if actor_role not in ('admin', 'customer'):
        return err(403, 'forbidden: actor_role must be admin or customer')
    order_id = inputs.get('order_id')
    customer_id = inputs.get('customer_id')
    quantity = inputs.get('quantity')
    total = inputs.get('total')
    status_in = inputs.get('status')
    valid_statuses = ('pending', 'confirmed', 'fulfilled', 'cancelled', 'deleted')
    transitions = {'pending': ('confirmed', 'cancelled', 'deleted'), 'confirmed': ('fulfilled', 'cancelled', 'deleted'), 'fulfilled': (), 'cancelled': ('deleted',), 'deleted': ()}
    def valid_quantity(q):
        return isinstance(q, (int, float)) and not isinstance(q, bool) and q > 0
    def valid_total(t):
        return isinstance(t, (int, float)) and not isinstance(t, bool) and t >= 0
    # UPDATE: order_id present
    if order_id is not None:
        if not isinstance(order_id, str) or not order_id.strip():
            return err(400, 'order_id must be a non-empty string')
        order = orders.get(order_id)
        if order is None:
            return err(404, 'order not found')
        if actor_role == 'customer':
            if not customer_id or customer_id != order.get('customer_id'):
                return err(403, 'forbidden: customer may only update own orders')
        if quantity is not None and not valid_quantity(quantity):
            return err(400, 'quantity must be a number > 0')
        if total is not None and not valid_total(total):
            return err(400, 'total must be a number >= 0')
        if customer_id is not None and (not isinstance(customer_id, str) or not customer_id.strip()):
            return err(400, 'customer_id must be a non-empty string')
        if status_in is not None and status_in not in valid_statuses:
            return err(400, 'invalid status')
        current = order.get('status', 'pending')
        if status_in is not None and status_in != current:
            if status_in not in transitions.get(current, ()):
                return err(409, 'invalid status transition from ' + str(current) + ' to ' + str(status_in))
        else:
            # No status change: reject field edits on terminal orders
            if current in ('fulfilled', 'deleted') and (quantity is not None or total is not None or customer_id is not None):
                return err(409, 'order is terminal and cannot be modified')
            if current == 'cancelled' and (quantity is not None or total is not None or customer_id is not None):
                return err(409, 'cancelled order cannot be modified except deletion')
        if customer_id is not None:
            order['customer_id'] = customer_id
        if quantity is not None:
            order['quantity'] = quantity
        if total is not None:
            order['total'] = total
        if status_in is not None:
            order['status'] = status_in
        order['order_id'] = order_id
        persist()
        return {'ok': True, 'status': 200, 'order': dict(order)}
    # CREATE: quantity/total present without order_id
    if quantity is not None or total is not None:
        if not customer_id or not isinstance(customer_id, str) or not customer_id.strip():
            return err(400, 'customer_id is required for create')
        if quantity is None or not valid_quantity(quantity):
            return err(400, 'quantity is required and must be a number > 0')
        if total is None or not valid_total(total):
            return err(400, 'total is required and must be a number >= 0')
        if status_in is not None and status_in not in valid_statuses:
            return err(400, 'invalid status')
        if status_in is not None and status_in not in ('pending', 'confirmed'):
            return err(409, 'initial status must be pending or confirmed')
        if actor_role == 'customer' and customer_id is None:
            return err(403, 'forbidden')
        n = len(orders) + 1
        new_id = 'ord-' + str(n)
        while new_id in orders:
            n += 1
            new_id = 'ord-' + str(n)
        order = {'order_id': new_id, 'customer_id': customer_id, 'quantity': quantity, 'total': total, 'status': status_in or 'pending'}
        orders[new_id] = order
        persist()
        return {'ok': True, 'status': 201, 'order': dict(order)}
    # LIST: no identifying update/create fields, or customer_id-only filter
    if customer_id is not None and (not isinstance(customer_id, str) or not customer_id.strip()):
        return err(400, 'customer_id must be a non-empty string')
    if status_in is not None and status_in not in valid_statuses:
        return err(400, 'invalid status')
    result = []
    for o in orders.values():
        if not isinstance(o, dict):
            continue
        if actor_role == 'customer':
            # Customer list requires customer_id filter matching own orders; without it, return empty (cannot prove ownership)
            if not customer_id or o.get('customer_id') != customer_id:
                continue
        elif customer_id is not None and o.get('customer_id') != customer_id:
            continue
        if status_in is not None and o.get('status') != status_in:
            continue
        result.append(dict(o))
    return {'ok': True, 'status': 200, 'orders': result}
# <<< handle
