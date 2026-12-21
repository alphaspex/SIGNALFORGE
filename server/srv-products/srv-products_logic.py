import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'product_id': 'string?', 'name': 'string?', 'price': 'float?', 'status': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'product': 'dict?', 'products': 'list?'})
    ctx.uses('json')
    ctx.data('products-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    # Assumptions documented:
    # - Presence-inference dispatch: list when no product_id/name, create when name without product_id, update when product_id present.
    # - Staff assigned ops interpreted as read+update but not create/delete due to no assignment field.
    # - Asset write-back via mutation/reassignment of inputs['_assets']['products-store.json'].
    # - Delete intentionally unsupported: no delete signal in shared inputs.
    def _err(status, msg):
        return {'ok': False, 'status': status, 'error': msg}
    def _norm_store(raw):
        # Defensive normalization: handle double .json.json artifacts, string/double-encoded JSON, malformed, missing products, non-dict entries
        val = raw
        for _ in range(4):
            if isinstance(val, str):
                s = val.strip()
                if not s:
                    val = {}
                    break
                try:
                    val = json.loads(s)
                except Exception:
                    val = {}
                    break
            else:
                break
        if not isinstance(val, dict):
            return {'products': {}}
        prods = val.get('products')
        # products may itself be string-encoded
        for _ in range(3):
            if isinstance(prods, str):
                try:
                    prods = json.loads(prods.strip())
                except Exception:
                    prods = {}
                    break
            else:
                break
        if not isinstance(prods, dict):
            prods = {}
        clean = {}
        for k, v in prods.items():
            if isinstance(v, dict):
                clean[str(k)] = dict(v)
            # non-dict entries dropped defensively without crashing
        return {'products': clean}
    def _get_raw_asset():
        try:
            assets = inputs.get('_assets') if isinstance(inputs, dict) else None
        except Exception:
            assets = None
        if not isinstance(assets, dict):
            return None, None
        # Canonical key first, then double .json.json artifact, then any products-store key
        for key in ('products-store.json', 'products-store.json.json'):
            if key in assets:
                return key, assets.get(key)
        for k in list(assets.keys()):
            ks = str(k)
            if 'products-store' in ks:
                return k, assets.get(k)
        return 'products-store.json', None
    def _write_back(store):
        try:
            if not isinstance(inputs.get('_assets'), dict):
                inputs['_assets'] = {}
            inputs['_assets']['products-store.json'] = store
        except Exception:
            pass
    def _present(v):
        return isinstance(v, str) and v.strip() != ''
    def _validate_price():
        # returns (ok, value_or_None, error)
        if 'price' not in inputs or inputs.get('price') is None:
            return True, None, None
        p = inputs.get('price')
        if isinstance(p, bool) or not isinstance(p, (int, float)):
            return False, None, 'price must be a number >= 0'
        try:
            pf = float(p)
        except Exception:
            return False, None, 'price must be a number >= 0'
        if pf < 0:
            return False, None, 'price must be >= 0'
        return True, pf, None
    def _validate_opt_str(field):
        if field not in inputs or inputs.get(field) is None:
            return True, None, None
        v = inputs.get(field)
        if not isinstance(v, str) or v.strip() == '':
            return False, None, field + ' must be a non-empty string'
        return True, v.strip(), None
    role_raw = inputs.get('actor_role') if isinstance(inputs, dict) else None
    role = role_raw.strip() if isinstance(role_raw, str) else ''
    is_admin_mgr = role in ('Administrator', 'Manager')
    is_staff = role == 'Staff'
    # Regular and unknown/missing roles are read-only
    can_read = True
    can_create = is_admin_mgr
    can_update = is_admin_mgr or is_staff
    _, raw_asset = _get_raw_asset()
    store = _norm_store(raw_asset)
    products = store['products']
    product_id_raw = inputs.get('product_id')
    name_raw = inputs.get('name')
    has_pid = _present(product_id_raw)
    has_name = _present(name_raw)
    # Presence-inference dispatch
    if has_pid:
        # UPDATE
        if not can_update:
            return _err(403, 'forbidden')
        okp, price_val, perr = _validate_price()
        if not okp:
            return _err(400, perr)
        okn, name_val, nerr = _validate_opt_str('name')
        if not okn:
            return _err(400, nerr)
        oks, status_val, serr = _validate_opt_str('status')
        if not oks:
            return _err(400, serr)
        pid = product_id_raw.strip()
        if pid not in products:
            return _err(404, 'product not found')
        prod = dict(products[pid])
        if name_val is not None:
            prod['name'] = name_val
        if price_val is not None:
            prod['price'] = price_val
        if status_val is not None:
            prod['status'] = status_val
        prod['id'] = pid
        products[pid] = prod
        store['products'] = products
        _write_back(store)
        return {'ok': True, 'status': 200, 'product': dict(prod)}
    elif has_name:
        # CREATE (name present without product_id; whitespace-only name falls through to list per dispatch, but guard here)
        if not can_create:
            return _err(403, 'forbidden')
        okn, name_val, nerr = _validate_opt_str('name')
        if not okn or name_val is None:
            return _err(400, 'name is required')
        okp, price_val, perr = _validate_price()
        if not okp:
            return _err(400, perr)
        oks, status_val, serr = _validate_opt_str('status')
        if not oks:
            return _err(400, serr)
        # collision-checked prod-<n> id
        max_n = 0
        for k in products.keys():
            ks = str(k)
            if ks.startswith('prod-'):
                suffix = ks[5:]
                if suffix.isdigit():
                    try:
                        n = int(suffix)
                        if n > max_n:
                            max_n = n
                    except Exception:
                        pass
        n = max_n + 1
        while ('prod-' + str(n)) in products:
            n += 1
        pid = 'prod-' + str(n)
        prod = {'id': pid, 'name': name_val, 'price': price_val if price_val is not None else 0.0, 'status': status_val if status_val is not None else 'active'}
        products[pid] = prod
        store['products'] = products
        _write_back(store)
        return {'ok': True, 'status': 201, 'product': dict(prod)}
    else:
        # LIST (no product_id/name, including missing/None/empty/whitespace)
        if not can_read:
            return _err(403, 'forbidden')
        lst = []
        for k in sorted(products.keys()):
            item = dict(products[k])
            if 'id' not in item:
                item['id'] = k
            lst.append(item)
        return {'ok': True, 'status': 200, 'products': lst}
# <<< handle
