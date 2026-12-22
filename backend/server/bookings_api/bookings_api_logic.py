import os
import json
import datetime

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({
        'operation': 'string',
        'user_id': 'string?',
        'user_role': 'string?',
        'booking_id': 'string?',
        'provider_id': 'string?',
        'service_id': 'string?',
        'appointment_date': 'string?',
        'appointment_time': 'string?',
        'status': 'string?'
    })
    ctx.outputs({
        'success': 'boolean',
        'data': 'any?',
        'error': 'string?'
    })
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
    ctx.data('project_settings.json')
# <<< declare_contract

# >>> _get_customer_history
def _get_customer_history(user_id):
    try:
        bookings = _load_bookings()
        customer_bookings = [b for b in bookings if b.get('customer_id') == user_id]
        customer_bookings.sort(key=lambda b: b.get('created_at', ''), reverse=True)
        return {'success': True, 'data': customer_bookings}
    except Exception as e:
        return {'success': False, 'error': f'Failed to fetch booking history: {str(e)}'}
# <<< _get_customer_history

# >>> _create_appointment
def _create_appointment(customer_id, provider_id, service_id, appointment_date, appointment_time):
    try:
        bookings = _load_bookings()

        # Check provider availability: no conflicting booking at same date/time
        for b in bookings:
            if (b.get('provider_id') == provider_id
                    and b.get('appointment_date') == appointment_date
                    and b.get('appointment_time') == appointment_time
                    and b.get('status') in ('pending', 'accepted')):
                return {'success': False, 'error': 'Provider is not available at the selected date and time'}

        new_booking = {
            'id': _generate_booking_id(),
            'customer_id': customer_id,
            'provider_id': provider_id,
            'service_id': service_id,
            'appointment_date': appointment_date,
            'appointment_time': appointment_time,
            'status': 'pending',
            'created_at': datetime.datetime.utcnow().isoformat() + 'Z',
            'updated_at': datetime.datetime.utcnow().isoformat() + 'Z'
        }

        bookings.append(new_booking)
        _save_bookings(bookings)
        return {'success': True, 'data': new_booking}
    except Exception as e:
        return {'success': False, 'error': f'Failed to create appointment: {str(e)}'}
# <<< _create_appointment

# >>> _provider_accept_reject
def _provider_accept_reject(provider_id, booking_id, status):
    try:
        bookings = _load_bookings()
        booking = None
        booking_index = None
        for i, b in enumerate(bookings):
            if b.get('id') == booking_id:
                booking = b
                booking_index = i
                break

        if not booking:
            return {'success': False, 'error': 'Booking not found'}

        if booking.get('provider_id') != provider_id:
            return {'success': False, 'error': 'Unauthorized: provider does not own this booking'}

        if booking.get('status') != 'pending':
            return {'success': False, 'error': f"Booking is already {booking.get('status')}, cannot accept or reject"}

        booking['status'] = status
        booking['updated_at'] = datetime.datetime.utcnow().isoformat() + 'Z'
        bookings[booking_index] = booking
        _save_bookings(bookings)
        return {'success': True, 'data': booking}
    except Exception as e:
        return {'success': False, 'error': f'Failed to update booking: {str(e)}'}
# <<< _provider_accept_reject

# >>> _cancel_booking
def _cancel_booking(user_id, user_role, booking_id):
    try:
        bookings = _load_bookings()
        booking = None
        booking_index = None
        for i, b in enumerate(bookings):
            if b.get('id') == booking_id:
                booking = b
                booking_index = i
                break

        if not booking:
            return {'success': False, 'error': 'Booking not found'}

        is_customer = user_role == 'customer' and booking.get('customer_id') == user_id
        is_provider = user_role == 'provider' and booking.get('provider_id') == user_id

        if not is_customer and not is_provider:
            return {'success': False, 'error': 'Unauthorized: you do not own this booking'}

        if booking.get('status') == 'cancelled':
            return {'success': False, 'error': 'Booking is already cancelled'}

        booking['status'] = 'cancelled'
        booking['updated_at'] = datetime.datetime.utcnow().isoformat() + 'Z'
        bookings[booking_index] = booking
        _save_bookings(bookings)
        return {'success': True, 'data': booking}
    except Exception as e:
        return {'success': False, 'error': f'Failed to cancel booking: {str(e)}'}
# <<< _cancel_booking

# >>> _load_bookings
def _load_bookings():
    import os
    import json

    settings_path = os.environ.get('PROJECT_SETTINGS_PATH', 'project_settings.json')
    try:
        with open(settings_path, 'r') as f:
            settings = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        settings = {}

    db_path = settings.get('db_path', 'data/bookings.json')
    try:
        with open(db_path, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []
# <<< _load_bookings

# >>> _save_bookings
def _save_bookings(bookings):
    import os
    import json

    settings_path = os.environ.get('PROJECT_SETTINGS_PATH', 'project_settings.json')
    try:
        with open(settings_path, 'r') as f:
            settings = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        settings = {}

    db_path = settings.get('db_path', 'data/bookings.json')
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    with open(db_path, 'w') as f:
        json.dump(bookings, f, indent=2)
# <<< _save_bookings

# >>> _generate_booking_id
def _generate_booking_id():
    import os
    import json

    settings_path = os.environ.get('PROJECT_SETTINGS_PATH', 'project_settings.json')
    try:
        with open(settings_path, 'r') as f:
            settings = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        settings = {}

    db_path = settings.get('db_path', 'data/bookings.json')
    try:
        with open(db_path, 'r') as f:
            bookings = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        bookings = []

    if not bookings:
        return 'booking_1'
    max_id = 0
    for b in bookings:
        try:
            num = int(str(b.get('id', 'booking_0')).split('_')[-1])
            if num > max_id:
                max_id = num
        except (ValueError, AttributeError):
            continue
    return f'booking_{max_id + 1}'
# <<< _generate_booking_id

# >>> handle
def handle(inputs):
    operation = inputs.get('operation')
    user_id = inputs.get('user_id')
    user_role = inputs.get('user_role')
    booking_id = inputs.get('booking_id')
    provider_id = inputs.get('provider_id')
    service_id = inputs.get('service_id')
    appointment_date = inputs.get('appointment_date')
    appointment_time = inputs.get('appointment_time')
    status = inputs.get('status')

    if operation not in ('get_customer_history', 'create_appointment', 'provider_accept_reject', 'cancel_booking'):
        return {'success': False, 'error': 'Invalid operation'}

    if operation == 'get_customer_history':
        if not user_id or user_role != 'customer':
            return {'success': False, 'error': 'Unauthorized: customer role required'}
        return _get_customer_history(user_id)

    if operation == 'create_appointment':
        if not user_id or user_role != 'customer':
            return {'success': False, 'error': 'Unauthorized: customer role required'}
        if not provider_id or not service_id or not appointment_date or not appointment_time:
            return {'success': False, 'error': 'Missing required fields: provider_id, service_id, appointment_date, appointment_time'}
        return _create_appointment(user_id, provider_id, service_id, appointment_date, appointment_time)

    if operation == 'provider_accept_reject':
        if not user_id or user_role != 'provider':
            return {'success': False, 'error': 'Unauthorized: provider role required'}
        if not booking_id or not status:
            return {'success': False, 'error': 'Missing required fields: booking_id, status'}
        if status not in ('accepted', 'rejected'):
            return {'success': False, 'error': 'Invalid status: must be accepted or rejected'}
        return _provider_accept_reject(user_id, booking_id, status)

    if operation == 'cancel_booking':
        if not user_id:
            return {'success': False, 'error': 'Unauthorized: user_id required'}
        if not booking_id:
            return {'success': False, 'error': 'Missing required field: booking_id'}
        return _cancel_booking(user_id, user_role, booking_id)

    return {'success': False, 'error': 'Unhandled operation'}
# <<< handle
