import os
import json
import datetime

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'operation': 'string?', 'user_id': 'string?', 'user_role': 'string?', 'booking_id': 'string?', 'provider_id': 'string?', 'service_id': 'string?', 'appointment_date': 'string?', 'appointment_time': 'string?', 'status': 'string?', 'date': 'string?', 'time': 'string?', 'providerId': 'string?', 'serviceId': 'string?', 'bookingId': 'string?', 'id': 'string?', 'notes': 'string?', 'name': 'string?', 'email': 'string?', 'location': 'string?'})
    ctx.outputs({'success': 'boolean', 'data': 'any?', 'error': 'string?'})
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
# <<< declare_contract

# >>> _now
def _now():
    return datetime.datetime.utcnow().isoformat() + 'Z'
# <<< _now

# >>> _db_path
def _db_path():
    try:
        asset_path = getattr(_memory_store, '_asset_db_path', None)
        if asset_path:
            return str(asset_path)
    except Exception:
        pass
    try:
        settings_path = os.environ.get('PROJECT_SETTINGS_PATH', 'project_settings.json')
        with open(settings_path, 'r') as f:
            settings = json.load(f)
        if isinstance(settings, dict):
            p = settings.get('db_path') or settings.get('bookings_db_path')
            if p:
                return str(p)
    except Exception:
        pass
    try:
        return os.environ.get('BOOKINGS_DB_PATH', 'data/bookings.json')
    except Exception:
        return 'data/bookings.json'
# <<< _db_path

# >>> _load_bookings
def _load_bookings():
    try:
        path = _db_path()
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            if isinstance(data, list):
                try:
                    _memory_store()[:] = list(data)
                except Exception:
                    pass
                return list(data)
        except Exception:
            pass
        try:
            return list(_memory_store())
        except Exception:
            return []
    except Exception:
        try:
            return list(_memory_store())
        except Exception:
            return []
# <<< _load_bookings

# >>> _save_bookings
def _save_bookings(bookings):
    try:
        safe = list(bookings) if isinstance(bookings, list) else []
    except Exception:
        safe = []
    try:
        _memory_store()[:] = list(safe)
    except Exception:
        pass
    try:
        db_path = _db_path()
        directory = os.path.dirname(db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        tmp_path = db_path + '.tmp'
        with open(tmp_path, 'w') as f:
            json.dump(safe, f, indent=2)
        os.replace(tmp_path, db_path)
    except Exception:
        pass
# <<< _save_bookings

# >>> _generate_booking_id
def _generate_booking_id(bookings):
    existing = set(str(b.get('id')) for b in bookings if isinstance(b, dict))
    stamp = datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S%f')
    base = 'booking_' + stamp + '_' + str(os.getpid())
    candidate = base
    n = 1
    while candidate in existing:
        n += 1
        candidate = base + '_' + str(n)
    return candidate
# <<< _generate_booking_id

# >>> _valid_date
def _valid_date(value):
    if not isinstance(value, str) or not value.strip():
        return False
    v = value.strip()
    try:
        datetime.date.fromisoformat(v[:10])
        return len(v) == 10 and v[4] == '-' and v[7] == '-'
    except Exception:
        return False
# <<< _valid_date

# >>> _valid_time
def _valid_time(value):
    if not isinstance(value, str) or not value.strip():
        return False
    v = value.strip()
    for fmt in ('%H:%M:%S', '%H:%M'):
        try:
            datetime.datetime.strptime(v, fmt)
            return True
        except Exception:
            continue
    try:
        datetime.time.fromisoformat(v)
        return True
    except Exception:
        return False
# <<< _valid_time

# >>> _find_booking
def _find_booking(bookings, booking_id):
    for i, b in enumerate(bookings):
        if isinstance(b, dict) and b.get('id') == booking_id:
            return b, i
    return None, None
# <<< _find_booking

# >>> _is_owner
def _is_owner(booking, user_id, user_role):
    if not user_id:
        return True
    if user_role == 'admin':
        return True
    if user_role == 'customer':
        return booking.get('customer_id') == user_id
    if user_role == 'provider':
        return booking.get('provider_id') == user_id
    return booking.get('customer_id') == user_id or booking.get('provider_id') == user_id
# <<< _is_owner

# >>> _create_booking
def _create_booking(user_id, provider_id, service_id, appointment_date, appointment_time, extras=None):
    try:
        bookings = _load_bookings()
        for b in bookings:
            if isinstance(b, dict) and b.get('provider_id') == provider_id and b.get('appointment_date') == appointment_date and b.get('appointment_time') == appointment_time and b.get('status') in ('pending', 'accepted', 'confirmed'):
                return {'success': False, 'error': 'Provider is not available at the selected date and time'}
        now = _now()
        booking = {'id': _generate_booking_id(bookings), 'customer_id': user_id, 'provider_id': provider_id, 'service_id': service_id, 'appointment_date': appointment_date, 'appointment_time': appointment_time, 'status': 'pending', 'created_at': now, 'updated_at': now}
        if isinstance(extras, dict):
            for _k in ('notes', 'name', 'email', 'location'):
                if extras.get(_k) is not None:
                    booking[_k] = extras[_k]
        bookings.append(booking)
        _save_bookings(bookings)
        return {'success': True, 'data': booking}
    except Exception as e:
        return {'success': False, 'error': 'Failed to create appointment: ' + str(e)}
# <<< _create_booking

# >>> _get_bookings
def _get_bookings(user_id, user_role, booking_id, provider_id, status):
    try:
        bookings = [b for b in _load_bookings() if isinstance(b, dict)]
        if booking_id:
            booking, _idx = _find_booking(bookings, booking_id)
            if not booking:
                return {'success': False, 'error': 'Booking not found'}
            if not _is_owner(booking, user_id, user_role):
                return {'success': False, 'error': 'Unauthorized: you do not own this booking'}
            return {'success': True, 'data': booking}
        result = bookings
        if user_id and user_role == 'customer':
            result = [b for b in result if b.get('customer_id') == user_id]
        elif user_id and user_role == 'provider':
            result = [b for b in result if b.get('provider_id') == user_id]
        if provider_id:
            result = [b for b in result if b.get('provider_id') == provider_id]
        if status:
            result = [b for b in result if b.get('status') == status]
        result = sorted(result, key=lambda b: b.get('created_at', ''), reverse=True)
        return {'success': True, 'data': result}
    except Exception as e:
        return {'success': False, 'error': 'Failed to fetch bookings: ' + str(e)}
# <<< _get_bookings

# >>> _update_booking
def _update_booking(user_id, user_role, booking_id, status, extras=None):
    try:
        bookings = _load_bookings()
        booking, idx = _find_booking(bookings, booking_id)
        if not booking:
            return {'success': False, 'error': 'Booking not found'}
        if user_id and user_role == 'provider':
            if booking.get('provider_id') != user_id:
                return {'success': False, 'error': 'Unauthorized: provider does not own this booking'}
            if status not in ('accepted', 'rejected', 'confirmed', 'cancelled'):
                return {'success': False, 'error': 'Invalid status for provider: must be accepted, rejected, confirmed or cancelled'}
        elif user_id and user_role == 'customer':
            if booking.get('customer_id') != user_id:
                return {'success': False, 'error': 'Unauthorized: you do not own this booking'}
            if status != 'cancelled':
                return {'success': False, 'error': 'Invalid status for customer: must be cancelled'}
        elif user_id and user_role not in ('admin',):
            if not _is_owner(booking, user_id, user_role):
                return {'success': False, 'error': 'Unauthorized: you do not own this booking'}
        current = booking.get('status')
        if current in ('cancelled', 'rejected', 'completed'):
            return {'success': False, 'error': 'Booking is already ' + str(current) + ', cannot update'}
        if current == status:
            return {'success': False, 'error': 'Booking is already ' + str(status)}
        allowed = {'pending': ('accepted', 'rejected', 'confirmed', 'cancelled'), 'accepted': ('confirmed', 'cancelled', 'completed'), 'confirmed': ('cancelled', 'completed')}
        if current in allowed and status not in allowed[current]:
            return {'success': False, 'error': 'Cannot transition booking from ' + str(current) + ' to ' + str(status)}
        booking['status'] = status
        booking['updated_at'] = _now()
        if isinstance(extras, dict):
            for _k in ('notes', 'name', 'email', 'location'):
                if extras.get(_k) is not None:
                    booking[_k] = extras[_k]
        bookings[idx] = booking
        _save_bookings(bookings)
        return {'success': True, 'data': booking}
    except Exception as e:
        return {'success': False, 'error': 'Failed to update booking: ' + str(e)}
# <<< _update_booking

# >>> _cancel_booking
def _cancel_booking(user_id, user_role, booking_id):
    try:
        bookings = _load_bookings()
        booking, idx = _find_booking(bookings, booking_id)
        if not booking:
            return {'success': False, 'error': 'Booking not found'}
        if not _is_owner(booking, user_id, user_role):
            return {'success': False, 'error': 'Unauthorized: you do not own this booking'}
        if booking.get('status') == 'cancelled':
            return {'success': False, 'error': 'Booking is already cancelled'}
        if booking.get('status') in ('rejected', 'completed'):
            return {'success': False, 'error': 'Booking is already ' + str(booking.get('status')) + ', cannot cancel'}
        booking['status'] = 'cancelled'
        booking['updated_at'] = _now()
        bookings[idx] = booking
        _save_bookings(bookings)
        return {'success': True, 'data': booking}
    except Exception as e:
        return {'success': False, 'error': 'Failed to cancel booking: ' + str(e)}
# <<< _cancel_booking

# >>> _memory_store
def _memory_store():
    if not hasattr(_memory_store, '_data'):
        _memory_store._data = []
    if not hasattr(_memory_store, '_asset_db_path'):
        _memory_store._asset_db_path = None
    return _memory_store._data
# <<< _memory_store

# >>> _capture_asset_settings
def _capture_asset_settings(inputs):
    try:
        if not isinstance(inputs, dict):
            return
        assets = inputs.get('_assets')
        if not isinstance(assets, dict):
            return
        raw = assets.get('project_settings.json')
        if raw is None:
            return
        settings = raw
        if isinstance(raw, str):
            try:
                settings = json.loads(raw)
            except Exception:
                return
        if isinstance(settings, dict):
            p = settings.get('db_path') or settings.get('bookings_db_path')
            if p:
                try:
                    _memory_store()
                    _memory_store._asset_db_path = str(p)
                except Exception:
                    pass
    except Exception:
        pass
# <<< _capture_asset_settings

# >>> handle
def handle(inputs):
    try:
        if not isinstance(inputs, dict):
            return {'success': False, 'error': 'Invalid inputs'}
        try:
            _capture_asset_settings(inputs)
        except Exception:
            pass
        def _pick(*keys):
            for _k in keys:
                _v = inputs.get(_k)
                if _v is not None and not (isinstance(_v, str) and _v.strip() == ''):
                    return _v
            return None
        operation_raw = inputs.get('operation')
        if operation_raw is None or (isinstance(operation_raw, str) and operation_raw.strip() == ''):
            operation = 'create'
        else:
            operation = str(operation_raw).strip().lower()
        synonyms = {'create': 'create', 'create_booking': 'create', 'create_appointment': 'create', 'get': 'get', 'get_bookings': 'get', 'get_customer_history': 'get', 'list': 'get', 'update': 'update', 'update_booking': 'update', 'provider_accept_reject': 'update', 'cancel': 'cancel', 'cancel_booking': 'cancel', 'delete': 'cancel'}
        operation = synonyms.get(operation, operation)
        user_id = inputs.get('user_id')
        user_role = inputs.get('user_role')
        booking_id = _pick('booking_id', 'bookingId', 'id')
        provider_id = _pick('provider_id', 'providerId')
        service_id = _pick('service_id', 'serviceId')
        appointment_date = _pick('appointment_date', 'date')
        appointment_time = _pick('appointment_time', 'time')
        status = inputs.get('status')
        extras = {}
        for _k in ('notes', 'name', 'email', 'location'):
            if inputs.get(_k) is not None:
                extras[_k] = inputs.get(_k)
        if operation not in ('create', 'get', 'update', 'cancel'):
            return {'success': False, 'error': 'Invalid operation'}
        if operation == 'create':
            if user_role and user_role != 'customer':
                return {'success': False, 'error': 'Unauthorized: customer role required'}
            if not user_id or not provider_id or not service_id or not appointment_date or not appointment_time:
                return {'success': False, 'error': 'Missing required fields: user_id, provider_id, service_id, appointment_date, appointment_time'}
            if not _valid_date(appointment_date):
                return {'success': False, 'error': 'Invalid appointment_date: must be ISO date YYYY-MM-DD'}
            if not _valid_time(appointment_time):
                return {'success': False, 'error': 'Invalid appointment_time: must be ISO time HH:MM or HH:MM:SS'}
            return _create_booking(user_id, provider_id, service_id, appointment_date, appointment_time, extras)
        if operation == 'get':
            if status and status not in ('pending', 'accepted', 'rejected', 'confirmed', 'cancelled', 'completed'):
                return {'success': False, 'error': 'Invalid status filter'}
            return _get_bookings(user_id, user_role, booking_id, provider_id, status)
        if operation == 'update':
            if not booking_id or not status:
                return {'success': False, 'error': 'Missing required fields: booking_id, status'}
            if status not in ('pending', 'accepted', 'rejected', 'confirmed', 'cancelled', 'completed'):
                return {'success': False, 'error': 'Invalid status'}
            return _update_booking(user_id, user_role, booking_id, status, extras)
        if operation == 'cancel':
            if not booking_id:
                return {'success': False, 'error': 'Missing required field: booking_id'}
            return _cancel_booking(user_id, user_role, booking_id)
        return {'success': False, 'error': 'Unhandled operation'}
    except Exception as e:
        return {'success': False, 'error': 'Failed to process booking operation: ' + str(e)}
# <<< handle
