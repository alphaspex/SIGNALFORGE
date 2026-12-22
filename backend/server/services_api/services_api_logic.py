import os
import json
import datetime

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({
        'operation': 'string?',
        'filters': 'dict?',
        'service_id': 'string?',
        'serviceId': 'string?',
        'provider_id': 'string?',
        'payload': 'dict?',
        'category': 'string?',
        'location': 'string?',
        'maxPrice': 'any?'
    })
    ctx.outputs({
        'result': 'any'
    })
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
# <<< declare_contract

# >>> _load_db_schema
def _load_db_schema(inputs=None):
    # 1) Try injected asset if present (never require it)
    try:
        if isinstance(inputs, dict):
            assets = inputs.get('_assets')
            if isinstance(assets, dict) and 'project_settings.json' in assets:
                settings = assets.get('project_settings.json')
                if settings:
                    if isinstance(settings, str):
                        settings = json.loads(settings)
                    if isinstance(settings, dict):
                        normalized = _normalize_schema(settings.get('db_schema'))
                        if normalized is not None:
                            return normalized
    except Exception:
        pass
    # 2) Try file-local JSON persistence
    try:
        path = _store_file_path()
        if path and os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as fh:
                text = fh.read()
            if text and text.strip():
                data = json.loads(text)
                if isinstance(data, dict) and 'db_schema' in data:
                    normalized = _normalize_schema(data.get('db_schema'))
                else:
                    normalized = _normalize_schema(data)
                if normalized is not None:
                    return normalized
    except Exception:
        pass
    # 3) In-memory defaults (seed-able)
    try:
        normalized = _normalize_schema(_MEMORY_STORE)
        return normalized if normalized is not None else {'services': [], 'categories': []}
    except Exception:
        return {'services': [], 'categories': []}
# <<< _load_db_schema

# >>> _now_iso
def _now_iso():
    try:
        return datetime.datetime.utcnow().isoformat() + 'Z'
    except Exception:
        return ''
# <<< _now_iso

# >>> _validate_service_payload
def _validate_service_payload(payload):
    if not isinstance(payload, dict):
        return False, 'Payload must be a dict'
    required = ['title', 'description', 'category_id', 'price', 'location']
    for field in required:
        if field not in payload or payload[field] is None or payload[field] == '':
            return False, f'Missing or empty required field: {field}'
    try:
        price = float(payload['price'])
        if price < 0:
            return False, 'Price must be non-negative'
    except (ValueError, TypeError):
        return False, 'Price must be a valid number'
    return True, None
# <<< _validate_service_payload

# >>> list_services
def list_services(filters, inputs=None):
    try:
        filters = filters or {}
        if not isinstance(filters, dict):
            filters = {}
        db_schema = _load_db_schema(inputs)
        services = db_schema.get('services', []) if isinstance(db_schema, dict) else []
        categories = db_schema.get('categories', []) if isinstance(db_schema, dict) else []
        category_map = {}
        for c in categories:
            try:
                if isinstance(c, dict) and 'id' in c:
                    category_map[c['id']] = c.get('name')
            except Exception:
                continue
        effective_price = filters.get('price')
        if effective_price is None:
            effective_price = filters.get('maxPrice')
        if effective_price is None:
            effective_price = filters.get('max_price')
        result = []
        for svc in services:
            if not isinstance(svc, dict):
                continue
            if filters.get('category') is not None:
                if str(svc.get('category_id')) != str(filters['category']):
                    continue
            if effective_price is not None:
                try:
                    if float(svc.get('price', 0)) > float(effective_price):
                        continue
                except (ValueError, TypeError):
                    continue
            if filters.get('location') is not None:
                loc = str(svc.get('location', '')).lower()
                if str(filters['location']).lower() not in loc:
                    continue
            result.append(_to_domain(svc, category_map))
        return result
    except Exception:
        return []
# <<< list_services

# >>> get_service
def get_service(service_id, inputs=None):
    try:
        db_schema = _load_db_schema(inputs)
        services = db_schema.get('services', []) if isinstance(db_schema, dict) else []
        categories = db_schema.get('categories', []) if isinstance(db_schema, dict) else []
        category_map = {}
        for c in categories:
            try:
                if isinstance(c, dict) and 'id' in c:
                    category_map[c['id']] = c.get('name')
            except Exception:
                continue
        for svc in services:
            if isinstance(svc, dict) and str(svc.get('id')) == str(service_id):
                return _to_domain(svc, category_map)
        return None
    except Exception:
        return None
# <<< get_service

# >>> create_service
def create_service(provider_id, payload, inputs=None):
    try:
        if not isinstance(payload, dict):
            return None
        valid, error = _validate_service_payload(payload)
        if not valid:
            return None
        db_schema = _load_db_schema(inputs)
        services = db_schema.get('services', [])
        categories = db_schema.get('categories', [])
        if categories:
            category_exists = any(str(c.get('id')) == str(payload.get('category_id')) for c in categories if isinstance(c, dict))
            if not category_exists:
                return None
        existing_ids = []
        for s in services:
            try:
                if isinstance(s, dict) and str(s.get('id', '')).isdigit():
                    existing_ids.append(int(s.get('id')))
            except Exception:
                continue
        new_id = str(max(existing_ids) + 1) if existing_ids else '1'
        now = _now_iso()
        new_service = {
            'id': new_id,
            'provider_id': provider_id,
            'title': payload['title'],
            'description': payload['description'],
            'category_id': payload['category_id'],
            'price': payload['price'],
            'location': payload['location'],
            'created_at': now,
            'updated_at': now
        }
        services.append(new_service)
        db_schema['services'] = services
        _persist_db_schema(db_schema, inputs)
        category_map = {}
        for c in categories:
            try:
                if isinstance(c, dict) and 'id' in c:
                    category_map[c['id']] = c.get('name')
            except Exception:
                continue
        return _to_domain(new_service, category_map)
    except Exception:
        return None
# <<< create_service

# >>> update_service
def update_service(service_id, provider_id, payload, inputs=None):
    try:
        if not isinstance(payload, dict):
            payload = {}
        db_schema = _load_db_schema(inputs)
        services = db_schema.get('services', [])
        categories = db_schema.get('categories', [])
        category_map = {}
        for c in categories:
            try:
                if isinstance(c, dict) and 'id' in c:
                    category_map[c['id']] = c.get('name')
            except Exception:
                continue
        for idx, svc in enumerate(services):
            if not isinstance(svc, dict):
                continue
            if str(svc.get('id')) == str(service_id):
                if str(svc.get('provider_id')) != str(provider_id):
                    return None
                if 'price' in payload and payload['price'] is not None:
                    try:
                        price = float(payload['price'])
                        if price < 0:
                            return None
                    except (ValueError, TypeError):
                        return None
                if categories and 'category_id' in payload and payload['category_id'] is not None:
                    category_exists = any(str(c.get('id')) == str(payload['category_id']) for c in categories if isinstance(c, dict))
                    if not category_exists:
                        return None
                updated = dict(svc)
                for field in ['title', 'description', 'category_id', 'price', 'location']:
                    if field in payload and payload[field] is not None:
                        updated[field] = payload[field]
                updated['updated_at'] = _now_iso()
                services[idx] = updated
                db_schema['services'] = services
                _persist_db_schema(db_schema, inputs)
                return _to_domain(updated, category_map)
        return None
    except Exception:
        return None
# <<< update_service

# >>> delete_service
def delete_service(service_id, provider_id, inputs=None):
    try:
        db_schema = _load_db_schema(inputs)
        services = db_schema.get('services', [])
        for idx, svc in enumerate(services):
            if isinstance(svc, dict) and str(svc.get('id')) == str(service_id):
                if str(svc.get('provider_id')) != str(provider_id):
                    return False
                del services[idx]
                db_schema['services'] = services
                _persist_db_schema(db_schema, inputs)
                return True
        return False
    except Exception:
        return False
# <<< delete_service

# >>> _memory_store
_MEMORY_STORE = {'services': [], 'categories': []}

def _memory_store():
    return _MEMORY_STORE
# <<< _memory_store

# >>> _store_file_path
def _store_file_path():
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base = os.getcwd()
    try:
        override = os.environ.get('SERVICES_API_STORE_PATH')
        if override:
            return override
    except Exception:
        pass
    return os.path.join(base, 'services_api_store.json')
# <<< _store_file_path

# >>> _normalize_schema
def _normalize_schema(raw):
    if not isinstance(raw, dict):
        return None
    services = raw.get('services')
    categories = raw.get('categories')
    if not isinstance(services, list):
        services = []
    if not isinstance(categories, list):
        categories = []
    try:
        return json.loads(json.dumps({'services': services, 'categories': categories}))
    except Exception:
        return {'services': list(services), 'categories': list(categories)}
# <<< _normalize_schema

# >>> _persist_db_schema
def _persist_db_schema(db_schema, inputs=None):
    try:
        normalized = _normalize_schema(db_schema) or {'services': [], 'categories': []}
    except Exception:
        normalized = {'services': [], 'categories': []}
    # Update in-memory store
    try:
        _MEMORY_STORE['services'] = json.loads(json.dumps(normalized.get('services', [])))
        _MEMORY_STORE['categories'] = json.loads(json.dumps(normalized.get('categories', [])))
    except Exception:
        try:
            _MEMORY_STORE['services'] = list(normalized.get('services', []))
            _MEMORY_STORE['categories'] = list(normalized.get('categories', []))
        except Exception:
            pass
    # File-local persistence (best effort)
    try:
        path = _store_file_path()
        directory = os.path.dirname(path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump({'db_schema': normalized}, fh)
    except Exception:
        pass
    # Asset update only if asset container present (best effort)
    try:
        if isinstance(inputs, dict):
            assets = inputs.get('_assets')
            if isinstance(assets, dict) and 'project_settings.json' in assets:
                settings = assets.get('project_settings.json')
                if isinstance(settings, str):
                    try:
                        settings = json.loads(settings) if settings.strip() else {}
                    except Exception:
                        settings = {}
                if not isinstance(settings, dict):
                    settings = {}
                settings['db_schema'] = normalized
                assets['project_settings.json'] = json.dumps(settings)
    except Exception:
        pass
    return normalized
# <<< _persist_db_schema

# >>> _to_domain
def _to_domain(svc, category_map):
    try:
        return {
            'id': svc.get('id'),
            'provider_id': svc.get('provider_id'),
            'title': svc.get('title'),
            'description': svc.get('description'),
            'category_id': svc.get('category_id'),
            'category_name': category_map.get(svc.get('category_id')) if isinstance(category_map, dict) else None,
            'price': svc.get('price'),
            'location': svc.get('location'),
            'created_at': svc.get('created_at'),
            'updated_at': svc.get('updated_at')
        }
    except Exception:
        return dict(svc) if isinstance(svc, dict) else {}
# <<< _to_domain

# >>> handle
def handle(inputs):
    try:
        if not isinstance(inputs, dict):
            inputs = {}
        operation = inputs.get('operation')
        filters = dict(inputs.get('filters') or {}) if isinstance(inputs.get('filters'), dict) else {}
        service_id = inputs.get('service_id')
        service_alias = inputs.get('serviceId')
        if service_alias is not None and (not isinstance(service_id, str) or service_id.strip() == ''):
            service_id = service_alias
        provider_id = inputs.get('provider_id')
        payload = inputs.get('payload') or {}
        if not isinstance(payload, dict):
            payload = {}
        category = inputs.get('category')
        if category is not None and 'category' not in filters:
            filters['category'] = category
        location = inputs.get('location')
        if location is not None and 'location' not in filters:
            filters['location'] = location
        max_price = inputs.get('maxPrice')
        if max_price is not None and 'price' not in filters and 'maxPrice' not in filters:
            parsed = max_price
            if isinstance(max_price, str):
                text = max_price.strip()
                if text != '':
                    try:
                        parsed = int(text)
                    except (ValueError, TypeError):
                        try:
                            parsed = float(text)
                        except (ValueError, TypeError):
                            parsed = max_price
                else:
                    parsed = max_price
            filters['price'] = parsed
            filters['maxPrice'] = parsed
        if operation is None or (isinstance(operation, str) and operation.strip() == ''):
            operation = 'get_service' if service_id else 'list_services'
        if operation == 'list_services':
            return {'result': list_services(filters, inputs)}
        elif operation == 'get_service':
            if not service_id:
                return {'result': None}
            return {'result': get_service(service_id, inputs)}
        elif operation == 'create_service':
            if not provider_id:
                return {'result': None}
            return {'result': create_service(provider_id, payload, inputs)}
        elif operation == 'update_service':
            if not service_id or not provider_id:
                return {'result': None}
            return {'result': update_service(service_id, provider_id, payload, inputs)}
        elif operation == 'delete_service':
            if not service_id or not provider_id:
                return {'result': False}
            return {'result': delete_service(service_id, provider_id, inputs)}
        else:
            return {'result': None}
    except Exception:
        try:
            op = inputs.get('operation') if isinstance(inputs, dict) else None
        except Exception:
            op = None
        if op == 'list_services':
            return {'result': []}
        if op == 'delete_service':
            return {'result': False}
        return {'result': None}
# <<< handle
