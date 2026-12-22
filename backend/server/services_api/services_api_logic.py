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
    ctx.data('project_settings.json')
# <<< declare_contract

# >>> _load_db_schema
def _load_db_schema():
    """Load database schema from project_settings.json asset."""
    try:
        settings = inputs['_assets']['project_settings.json']
        if isinstance(settings, str):
            settings = json.loads(settings)
        return settings.get('db_schema', {})
    except Exception:
        return {}
# <<< _load_db_schema

# >>> _now_iso
def _now_iso():
    """Return current UTC timestamp in ISO format."""
    return datetime.datetime.utcnow().isoformat() + 'Z'
# <<< _now_iso

# >>> _validate_service_payload
def _validate_service_payload(payload):
    """Validate required fields for service create/update."""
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
def list_services(filters):
    """List services with optional filters: category?, price/maxPrice?, location?

    Args:
        filters: dict with optional keys category, price, maxPrice, location

    Returns:
        list of service domain objects
    """
    filters = filters or {}
    db_schema = _load_db_schema()
    services = db_schema.get('services', [])
    categories = db_schema.get('categories', [])

    category_map = {c['id']: c['name'] for c in categories}

    effective_price = filters.get('price')
    if effective_price is None:
        effective_price = filters.get('maxPrice')
    if effective_price is None:
        effective_price = filters.get('max_price')

    result = []
    for svc in services:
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
        result.append({
            'id': svc.get('id'),
            'provider_id': svc.get('provider_id'),
            'title': svc.get('title'),
            'description': svc.get('description'),
            'category_id': svc.get('category_id'),
            'category_name': category_map.get(svc.get('category_id')),
            'price': svc.get('price'),
            'location': svc.get('location'),
            'created_at': svc.get('created_at'),
            'updated_at': svc.get('updated_at')
        })
    return result
# <<< list_services

# >>> get_service
def get_service(service_id):
    """Get a single service by id.

    Args:
        service_id: service identifier

    Returns:
        service domain object or None if not found
    """
    db_schema = _load_db_schema()
    services = db_schema.get('services', [])
    categories = db_schema.get('categories', [])

    category_map = {c['id']: c['name'] for c in categories}

    for svc in services:
        if str(svc.get('id')) == str(service_id):
            return {
                'id': svc.get('id'),
                'provider_id': svc.get('provider_id'),
                'title': svc.get('title'),
                'description': svc.get('description'),
                'category_id': svc.get('category_id'),
                'category_name': category_map.get(svc.get('category_id')),
                'price': svc.get('price'),
                'location': svc.get('location'),
                'created_at': svc.get('created_at'),
                'updated_at': svc.get('updated_at')
            }
    return None
# <<< get_service

# >>> create_service
def create_service(provider_id, payload):
    """Create a new service for a provider.

    Args:
        provider_id: id of the provider creating the service
        payload: dict with title, description, category_id, price, location

    Returns:
        created service domain object or None on failure
    """
    valid, error = _validate_service_payload(payload)
    if not valid:
        return None

    db_schema = _load_db_schema()
    services = db_schema.get('services', [])
    categories = db_schema.get('categories', [])

    # Verify category exists
    category_exists = any(str(c.get('id')) == str(payload.get('category_id')) for c in categories)
    if not category_exists:
        return None

    # Generate new id
    existing_ids = [int(s.get('id', 0)) for s in services if str(s.get('id', '')).isdigit()]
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

    # Persist updated schema back to asset
    try:
        settings = inputs['_assets']['project_settings.json']
        if isinstance(settings, str):
            settings = json.loads(settings)
        settings['db_schema'] = db_schema
        inputs['_assets']['project_settings.json'] = json.dumps(settings)
    except Exception:
        pass

    return {
        'id': new_service['id'],
        'provider_id': new_service['provider_id'],
        'title': new_service['title'],
        'description': new_service['description'],
        'category_id': new_service['category_id'],
        'category_name': None,
        'price': new_service['price'],
        'location': new_service['location'],
        'created_at': new_service['created_at'],
        'updated_at': new_service['updated_at']
    }
# <<< create_service

# >>> update_service
def update_service(service_id, provider_id, payload):
    """Update an existing service if owned by the provider.

    Args:
        service_id: id of the service to update
        provider_id: id of the provider (ownership check)
        payload: dict with fields to update

    Returns:
        updated service domain object or None if not found/not owned
    """
    db_schema = _load_db_schema()
    services = db_schema.get('services', [])
    categories = db_schema.get('categories', [])

    category_map = {c['id']: c['name'] for c in categories}

    for idx, svc in enumerate(services):
        if str(svc.get('id')) == str(service_id):
            # Enforce provider ownership
            if str(svc.get('provider_id')) != str(provider_id):
                return None

            # Validate if price is being updated
            if 'price' in payload and payload['price'] is not None:
                try:
                    price = float(payload['price'])
                    if price < 0:
                        return None
                except (ValueError, TypeError):
                    return None

            # Verify category if being updated
            if 'category_id' in payload and payload['category_id'] is not None:
                category_exists = any(str(c.get('id')) == str(payload['category_id']) for c in categories)
                if not category_exists:
                    return None

            # Apply updates
            updated = dict(svc)
            for field in ['title', 'description', 'category_id', 'price', 'location']:
                if field in payload and payload[field] is not None:
                    updated[field] = payload[field]
            updated['updated_at'] = _now_iso()

            services[idx] = updated
            db_schema['services'] = services

            # Persist
            try:
                settings = inputs['_assets']['project_settings.json']
                if isinstance(settings, str):
                    settings = json.loads(settings)
                settings['db_schema'] = db_schema
                inputs['_assets']['project_settings.json'] = json.dumps(settings)
            except Exception:
                pass

            return {
                'id': updated['id'],
                'provider_id': updated['provider_id'],
                'title': updated['title'],
                'description': updated['description'],
                'category_id': updated['category_id'],
                'category_name': category_map.get(updated.get('category_id')),
                'price': updated['price'],
                'location': updated['location'],
                'created_at': updated['created_at'],
                'updated_at': updated['updated_at']
            }

    return None
# <<< update_service

# >>> delete_service
def delete_service(service_id, provider_id):
    """Delete a service if owned by the provider.

    Args:
        service_id: id of the service to delete
        provider_id: id of the provider (ownership check)

    Returns:
        True if deleted, False if not found or not owned
    """
    db_schema = _load_db_schema()
    services = db_schema.get('services', [])

    for idx, svc in enumerate(services):
        if str(svc.get('id')) == str(service_id):
            # Enforce provider ownership
            if str(svc.get('provider_id')) != str(provider_id):
                return False

            del services[idx]
            db_schema['services'] = services

            # Persist
            try:
                settings = inputs['_assets']['project_settings.json']
                if isinstance(settings, str):
                    settings = json.loads(settings)
                settings['db_schema'] = db_schema
                inputs['_assets']['project_settings.json'] = json.dumps(settings)
            except Exception:
                pass

            return True

    return False
# <<< delete_service

# >>> handle
def handle(inputs):
    operation = inputs.get('operation')
    filters = dict(inputs.get('filters') or {})
    service_id = inputs.get('service_id')
    # Normalize serviceId -> service_id only when service_id missing/empty/non-string
    service_alias = inputs.get('serviceId')
    if service_alias is not None and (not isinstance(service_id, str) or service_id.strip() == ''):
        service_id = service_alias
    provider_id = inputs.get('provider_id')
    payload = inputs.get('payload') or {}

    # Map top-level aliases into filters without overwriting explicit filters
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

    # Default operation when missing/None/empty
    if operation is None or (isinstance(operation, str) and operation.strip() == ''):
        operation = 'get_service' if service_id else 'list_services'

    if operation == 'list_services':
        return {'result': list_services(filters)}
    elif operation == 'get_service':
        if not service_id:
            return {'result': None}
        return {'result': get_service(service_id)}
    elif operation == 'create_service':
        if not provider_id:
            return {'result': None}
        return {'result': create_service(provider_id, payload)}
    elif operation == 'update_service':
        if not service_id or not provider_id:
            return {'result': None}
        return {'result': update_service(service_id, provider_id, payload)}
    elif operation == 'delete_service':
        if not service_id or not provider_id:
            return {'result': False}
        return {'result': delete_service(service_id, provider_id)}
    else:
        return {'result': None}
# <<< handle
