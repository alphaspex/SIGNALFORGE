import os
import json
import datetime

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({
        'action': 'string?',
        'provider_id': 'string?',
        'providerId': 'string?',
        'route_id': 'string?',
        'updates': 'dict?',
        'service_data': 'dict?'
    })
    ctx.outputs({
        'result': 'any'
    })
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
    ctx.data('project_settings.json')
# <<< declare_contract

# >>> get_provider_profile
def get_provider_profile(provider_id, settings=None):
    """Fetch single provider profile by provider_id from settings store."""
    if not provider_id:
        return None
    settings = settings if isinstance(settings, dict) else {}
    for row in _provider_list(settings):
        if _matches_provider(row, provider_id):
            return dict(row)
        # Also match on generic id field
        if row.get('id') is not None and str(row.get('id')) == str(provider_id):
            return dict(row)
    return None
# <<< get_provider_profile

# >>> update_provider_profile
def update_provider_profile(provider_id, updates=None, settings=None):
    """Unsupported: update actions are not in supported providers_api list."""
    return {'error': 'unsupported_action', 'action': 'update_provider_profile', 'message': 'update_provider_profile is not supported by providers_api'}
# <<< update_provider_profile

# >>> create_provider_service
def create_provider_service(provider_id, service_data=None, settings=None):
    """Unsupported: create_service is not a supported providers_api action."""
    return {'error': 'unsupported_action', 'action': 'create_service', 'message': 'create_service is not supported by providers_api'}
# <<< create_provider_service

# >>> get_provider_bookings
def get_provider_bookings(provider_id, settings=None):
    """Return bookings for provider_id; missing store -> []."""
    if not provider_id:
        return []
    settings = settings if isinstance(settings, dict) else {}
    return [dict(r) for r in _booking_list(settings) if _matches_provider(r, provider_id)]
# <<< get_provider_bookings

# >>> get_provider_earnings
def get_provider_earnings(provider_id, settings=None):
    """Sum earnings from provider bookings; fallback to payments only if bookings carry no amounts."""
    if not provider_id:
        return {'total_earnings': 0, 'total': 0, 'earnings': 0, 'currency': 'USD', 'booking_count': 0, 'count': 0, 'breakdown': []}
    settings = settings if isinstance(settings, dict) else {}
    bookings = get_provider_bookings(provider_id, settings)
    breakdown = []
    total = 0.0
    currency = 'USD'
    for b in bookings:
        amt = _parse_amount(b)
        total += amt
        if b.get('currency'):
            currency = str(b.get('currency'))
        breakdown.append({'booking_id': b.get('booking_id') or b.get('id'), 'amount': amt, 'status': b.get('status'), 'currency': b.get('currency', currency)})
    source_count = len(bookings)
    if not bookings or all(_parse_amount(b) == 0.0 for b in bookings):
        payments = [r for r in _extract_collection(settings, ['payments', 'earnings']) if _matches_provider(r, provider_id)]
        # Only use payments if they carry amounts and bookings had none
        if payments and any(_parse_amount(p) != 0.0 for p in payments):
            total = 0.0
            breakdown = []
            for p in payments:
                amt = _parse_amount(p)
                total += amt
                if p.get('currency'):
                    currency = str(p.get('currency'))
                breakdown.append({'booking_id': p.get('booking_id') or p.get('id'), 'payment_id': p.get('payment_id') or p.get('id'), 'amount': amt, 'status': p.get('status'), 'currency': p.get('currency', currency)})
            source_count = len(payments) if not bookings else len(bookings)
    total_val = int(total) if float(total).is_integer() else round(float(total), 2)
    return {'total_earnings': total_val, 'total': total_val, 'earnings': total_val, 'currency': currency, 'booking_count': source_count, 'count': source_count, 'breakdown': breakdown}
# <<< get_provider_earnings

# >>> _load_settings
def _load_settings(inputs):
    """Safe load of project_settings.json: missing/unreadable/malformed -> {} defaults, never raise."""
    try:
        assets = inputs.get('_assets', {}) if isinstance(inputs, dict) else {}
        if not isinstance(assets, dict):
            return {}
        raw = assets.get('project_settings.json', None)
        if raw is None:
            return {}
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, list):
            return {'providers': raw}
        if isinstance(raw, (bytes, bytearray)):
            try:
                raw = bytes(raw).decode('utf-8')
            except Exception:
                return {}
        if isinstance(raw, str):
            if not raw.strip():
                return {}
            try:
                parsed = json.loads(raw)
            except Exception:
                return {}
            if isinstance(parsed, dict):
                return parsed
            if isinstance(parsed, list):
                return {'providers': parsed}
            return {}
        return {}
    except Exception:
        return {}
# <<< _load_settings

# >>> _extract_collection
def _extract_collection(settings, keys):
    """Find first list collection for keys in settings or nested store/data/db containers."""
    if not isinstance(settings, dict):
        return []
    containers = [settings]
    for nest_key in ('store', 'data', 'db', 'database', 'collections', 'tables'):
        nested = settings.get(nest_key)
        if isinstance(nested, dict):
            containers.append(nested)
    for container in containers:
        for key in keys:
            value = container.get(key)
            if isinstance(value, list):
                return [row for row in value if isinstance(row, dict)]
            if isinstance(value, dict):
                # Mapping id -> row
                rows = []
                for k, v in value.items():
                    if isinstance(v, dict):
                        row = dict(v)
                        row.setdefault('provider_id', k)
                        rows.append(row)
                if rows:
                    return rows
    return []
# <<< _extract_collection

# >>> _provider_list
def _provider_list(settings):
    return _extract_collection(settings, ['providers', 'provider_profiles', 'profiles', 'providerProfiles'])
# <<< _provider_list

# >>> _booking_list
def _booking_list(settings):
    return _extract_collection(settings, ['bookings', 'provider_bookings'])
# <<< _booking_list

# >>> _matches_provider
def _matches_provider(row, provider_id):
    if not isinstance(row, dict) or provider_id is None:
        return False
    pid = str(provider_id)
    for key in ('provider_id', 'providerId', 'provider', 'providerID'):
        val = row.get(key)
        if val is not None and str(val) == pid:
            return True
    # Nested provider dict
    prov = row.get('provider')
    if isinstance(prov, dict):
        for key in ('id', 'provider_id', 'providerId'):
            if prov.get(key) is not None and str(prov.get(key)) == pid:
                return True
    return False
# <<< _matches_provider

# >>> _parse_amount
def _parse_amount(row):
    """Parse monetary amount from row; missing/non-numeric/bool -> 0.0."""
    if not isinstance(row, dict):
        return 0.0
    for key in ('amount', 'earnings', 'total_amount', 'total', 'price', 'payment_amount', 'value'):
        if key in row:
            val = row.get(key)
            if isinstance(val, bool):
                return 0.0
            if isinstance(val, (int, float)):
                return float(val)
            if isinstance(val, str):
                try:
                    return float(val.strip().replace(',', '').replace('$', ''))
                except Exception:
                    return 0.0
            return 0.0
    return 0.0
# <<< _parse_amount

# >>> handle
def handle(inputs):
    try:
        inputs = inputs if isinstance(inputs, dict) else {}
        provider_id = inputs.get('provider_id')
        if provider_id is None or (isinstance(provider_id, str) and not provider_id.strip()):
            alias = inputs.get('providerId')
            if alias is not None and not (isinstance(alias, str) and not alias.strip()):
                provider_id = alias
        inputs.pop('providerId', None)
        action_raw = inputs.get('action')
        if action_raw is None or (isinstance(action_raw, str) and not action_raw.strip()):
            route_id = inputs.get('route_id')
            if route_id is not None and not (isinstance(route_id, str) and not route_id.strip()):
                action_raw = route_id
        action = str(action_raw).strip().lower() if action_raw is not None else ''
        _service_data = inputs.get('service_data')
        _updates = inputs.get('updates')
        try:
            settings = _load_settings(inputs)
        except Exception:
            settings = {}
        if not isinstance(settings, dict):
            settings = {}
        supported = ('get_provider', 'list_providers', 'get_provider_bookings', 'get_provider_earnings')
        if action not in supported:
            return {'result': {'error': 'unsupported_action', 'action': action_raw, 'message': 'Unsupported action: %s' % (action_raw,), 'supported_actions': list(supported)}}
        if action == 'list_providers':
            try:
                return {'result': [dict(r) for r in _provider_list(settings) if isinstance(r, dict)]}
            except Exception:
                return {'result': []}
        if action == 'get_provider':
            if not provider_id:
                return {'result': {'error': 'provider_id_required', 'message': 'provider_id is required for get_provider'}}
            try:
                profile = get_provider_profile(provider_id, settings)
            except Exception:
                profile = None
            if profile is None:
                return {'result': {'error': 'not_found', 'message': 'Provider not found', 'provider_id': provider_id}}
            return {'result': profile}
        if action == 'get_provider_bookings':
            if not provider_id:
                return {'result': {'error': 'provider_id_required', 'message': 'provider_id is required for get_provider_bookings'}}
            try:
                return {'result': get_provider_bookings(provider_id, settings)}
            except Exception:
                return {'result': []}
        if action == 'get_provider_earnings':
            if not provider_id:
                return {'result': {'error': 'provider_id_required', 'message': 'provider_id is required for get_provider_earnings'}}
            try:
                return {'result': get_provider_earnings(provider_id, settings)}
            except Exception:
                return {'result': {'total_earnings': 0, 'total': 0, 'earnings': 0, 'currency': 'USD', 'booking_count': 0, 'count': 0, 'breakdown': []}}
        return {'result': {'error': 'unsupported_action', 'action': action_raw}}
    except Exception as exc:
        try:
            _a = str(inputs.get('action') or inputs.get('route_id') or '').strip().lower() if isinstance(inputs, dict) else ''
        except Exception:
            _a = ''
        if _a == 'list_providers':
            return {'result': []}
        if _a == 'get_provider_bookings':
            return {'result': []}
        if _a == 'get_provider_earnings':
            return {'result': {'total_earnings': 0, 'total': 0, 'earnings': 0, 'currency': 'USD', 'booking_count': 0, 'count': 0, 'breakdown': []}}
        if _a == 'get_provider':
            _pid = inputs.get('provider_id') or inputs.get('providerId') if isinstance(inputs, dict) else None
            return {'result': {'error': 'not_found', 'message': 'Provider not found', 'provider_id': _pid}}
        return {'result': {'error': 'unsupported_action', 'action': _a or None, 'message': 'Unsupported action: %s' % (_a or None,), 'supported_actions': ['get_provider', 'list_providers', 'get_provider_bookings', 'get_provider_earnings']}}
# <<< handle
