import stripe
import os
import json
import datetime

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({
        'booking_id': 'string?',
        'payload': 'string?',
        'signature_header': 'string?'
    })
    ctx.outputs({
        'client_secret': 'string?',
        'payment_intent_id': 'string?',
        'amount': 'int?',
        'currency': 'string?',
        'status': 'string?',
        'booking_id': 'string?',
        'event_type': 'string?',
        'payment_id': 'string?',
        'created_at': 'string?',
        'error': 'string?'
    })
    ctx.uses('stripe')
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
    ctx.data('project_settings')
# <<< declare_contract

# >>> handle
def handle(inputs):
    import stripe
    import os
    import json
    from datetime import datetime, timezone

    _ = inputs.get('_assets', {})
    settings_raw = inputs.get('_assets', {}).get('project_settings')
    settings = json.loads(settings_raw) if isinstance(settings_raw, str) else (settings_raw or {})
    stripe_keys = settings.get('stripe', {}) if isinstance(settings, dict) else {}
    stripe_secret_key = stripe_keys.get('secret_key') or os.environ.get('STRIPE_SECRET_KEY')
    webhook_secret = stripe_keys.get('webhook_secret') or os.environ.get('STRIPE_WEBHOOK_SECRET')
    if not stripe_secret_key:
        return {'error': 'Stripe secret key not configured'}
    stripe.api_key = stripe_secret_key

    booking_id = inputs.get('booking_id')
    payload = inputs.get('payload')
    signature_header = inputs.get('signature_header')

    if booking_id and not payload and not signature_header:
        return _create_payment_intent(booking_id)
    elif payload and signature_header:
        return _handle_stripe_webhook(payload, signature_header, webhook_secret)
    elif booking_id:
        return _get_payment_by_booking(booking_id)
    else:
        return {'error': 'Invalid inputs: provide booking_id, or payload + signature_header'}


def _create_payment_intent(booking_id):
    try:
        from server.bookings_api.bookings_api_logic import get_booking_amount
        booking = get_booking_amount(booking_id)
        if not booking:
            return {'error': f'Booking {booking_id} not found'}
        amount = int(booking.get('amount', 0))
        currency = booking.get('currency', 'usd')
        if amount <= 0:
            return {'error': 'Invalid booking amount'}
        intent = stripe.PaymentIntent.create(
            amount=amount,
            currency=currency,
            metadata={'booking_id': booking_id}
        )
        payment_record = {
            'payment_id': intent.id,
            'booking_id': booking_id,
            'amount': amount,
            'currency': currency,
            'status': 'pending',
            'client_secret': intent.client_secret,
            'created_at': datetime.now(timezone.utc).isoformat()
        }
        _persist_payment(payment_record)
        return {
            'client_secret': intent.client_secret,
            'payment_intent_id': intent.id,
            'amount': amount,
            'currency': currency
        }
    except Exception as e:
        return {'error': str(e)}


def _handle_stripe_webhook(payload, signature_header, webhook_secret):
    try:
        event = stripe.Webhook.construct_event(
            payload, signature_header, webhook_secret
        )
    except Exception as e:
        return {'error': f'Webhook signature verification failed: {str(e)}'}

    event_type = event.get('type', '')
    data_object = event.get('data', {}).get('object', {})
    payment_intent_id = data_object.get('id', '')
    metadata = data_object.get('metadata', {})
    booking_id = metadata.get('booking_id', '')

    if not booking_id:
        return {'error': 'No booking_id in webhook metadata'}

    existing = _get_payment_by_intent_id(payment_intent_id)
    if existing:
        return {
            'status': existing.get('status', ''),
            'booking_id': booking_id,
            'payment_intent_id': payment_intent_id,
            'event_type': event_type,
            'idempotent': True
        }

    status_map = {
        'payment_intent.succeeded': 'succeeded',
        'payment_intent.payment_failed': 'failed',
        'payment_intent.canceled': 'canceled',
        'payment_intent.processing': 'processing',
        'payment_intent.requires_action': 'requires_action'
    }
    new_status = status_map.get(event_type, 'unknown')

    payment_record = {
        'payment_id': payment_intent_id,
        'booking_id': booking_id,
        'amount': int(data_object.get('amount', 0)),
        'currency': data_object.get('currency', 'usd'),
        'status': new_status,
        'client_secret': data_object.get('client_secret', ''),
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    _persist_payment(payment_record)

    return {
        'status': new_status,
        'booking_id': booking_id,
        'payment_intent_id': payment_intent_id,
        'event_type': event_type
    }


def _get_payment_by_booking(booking_id):
    try:
        record = _query_payment_by_booking(booking_id)
        if not record:
            return {'error': f'No payment found for booking {booking_id}'}
        return {
            'payment_id': record.get('payment_id', ''),
            'booking_id': record.get('booking_id', ''),
            'amount': record.get('amount', 0),
            'currency': record.get('currency', ''),
            'status': record.get('status', ''),
            'client_secret': record.get('client_secret', ''),
            'created_at': record.get('created_at', '')
        }
    except Exception as e:
        return {'error': str(e)}


def _persist_payment(record):
    import sqlite3
    db_path = os.environ.get('PAYMENTS_DB_PATH', 'payments.db')
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                payment_id TEXT PRIMARY KEY,
                booking_id TEXT NOT NULL,
                amount INTEGER NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL,
                client_secret TEXT,
                created_at TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            INSERT OR REPLACE INTO payments (payment_id, booking_id, amount, currency, status, client_secret, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            record['payment_id'],
            record['booking_id'],
            record['amount'],
            record['currency'],
            record['status'],
            record.get('client_secret', ''),
            record['created_at']
        ))
        conn.commit()
    finally:
        conn.close()


def _get_payment_by_intent_id(payment_intent_id):
    import sqlite3
    db_path = os.environ.get('PAYMENTS_DB_PATH', 'payments.db')
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                payment_id TEXT PRIMARY KEY,
                booking_id TEXT NOT NULL,
                amount INTEGER NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL,
                client_secret TEXT,
                created_at TEXT NOT NULL
            )
        ''')
        cursor.execute('SELECT * FROM payments WHERE payment_id = ?', (payment_intent_id,))
        row = cursor.fetchone()
        if not row:
            return None
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))
    finally:
        conn.close()


def _query_payment_by_booking(booking_id):
    import sqlite3
    db_path = os.environ.get('PAYMENTS_DB_PATH', 'payments.db')
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                payment_id TEXT PRIMARY KEY,
                booking_id TEXT NOT NULL,
                amount INTEGER NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL,
                client_secret TEXT,
                created_at TEXT NOT NULL
            )
        ''')
        cursor.execute('SELECT * FROM payments WHERE booking_id = ? ORDER BY created_at DESC LIMIT 1', (booking_id,))
        row = cursor.fetchone()
        if not row:
            return None
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))
    finally:
        conn.close()
# <<< handle
