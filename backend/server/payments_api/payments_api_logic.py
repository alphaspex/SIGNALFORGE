import stripe
import os
import json
import datetime

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({
        'booking_id': 'string?',
        'bookingId': 'string?',
        'amount': 'float?',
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

# >>> _now_iso
def _now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
# <<< _now_iso

# >>> _parse_settings
def _parse_settings(inputs):
    try:
        if not isinstance(inputs, dict):
            return {}
        try:
            assets = inputs.get('_assets')
        except Exception:
            return {}
        if not isinstance(assets, dict):
            return {}
        try:
            raw = assets.get('project_settings')
        except Exception:
            return {}
    except Exception:
        return {}
    try:
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, (bytes, bytearray)):
            try:
                raw = raw.decode('utf-8')
            except Exception:
                return {}
        if isinstance(raw, str) and raw.strip():
            try:
                parsed = json.loads(raw)
                return parsed if isinstance(parsed, dict) else {}
            except Exception:
                return {}
    except Exception:
        return {}
    return {}
# <<< _parse_settings

# >>> _stripe_config
def _stripe_config(settings):
    try:
        cfg = {}
        if isinstance(settings, dict):
            s = settings.get('stripe')
            if isinstance(s, dict):
                cfg = s
        secret = cfg.get('secret_key') or cfg.get('secretKey') or os.environ.get('STRIPE_SECRET_KEY') or os.environ.get('STRIPE_SECRET')
        webhook = cfg.get('webhook_secret') or cfg.get('webhookSecret') or os.environ.get('STRIPE_WEBHOOK_SECRET') or os.environ.get('STRIPE_WEBHOOK')
        return (str(secret) if secret else None, str(webhook) if webhook else None)
    except Exception:
        try:
            secret = os.environ.get('STRIPE_SECRET_KEY') or os.environ.get('STRIPE_SECRET')
            webhook = os.environ.get('STRIPE_WEBHOOK_SECRET') or os.environ.get('STRIPE_WEBHOOK')
            return (str(secret) if secret else None, str(webhook) if webhook else None)
        except Exception:
            return (None, None)
# <<< _stripe_config

# >>> _amount_currency
def _amount_currency(settings, amount_override=None):
    if isinstance(amount_override, (int, float)) and not isinstance(amount_override, bool):
        try:
            override_int = int(amount_override)
        except Exception:
            override_int = 0
        if amount_override > 0 and override_int >= 1:
            currency = None
            def walk_cur(node):
                nonlocal currency
                if currency is not None:
                    return
                if isinstance(node, dict):
                    for k, v in node.items():
                        if currency is None and str(k).lower() in ('currency', 'default_currency', 'payment_currency') and isinstance(v, str) and v.strip():
                            currency = v.strip().lower()
                        walk_cur(v)
                elif isinstance(node, list):
                    for item in node:
                        walk_cur(item)
            walk_cur(settings if isinstance(settings, dict) else {})
            if not currency:
                currency = 'usd'
            return int(override_int), currency[:3] if len(currency) >= 3 else currency
    amount = None
    currency = None
    def walk(node):
        nonlocal amount, currency
        if isinstance(node, dict):
            for k, v in node.items():
                lk = str(k).lower()
                if amount is None and lk in ('amount', 'default_amount', 'payment_amount', 'price') and isinstance(v, (int, float)) and not isinstance(v, bool):
                    amount = int(v)
                if currency is None and lk in ('currency', 'default_currency', 'payment_currency') and isinstance(v, str) and v.strip():
                    currency = v.strip().lower()
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)
    walk(settings if isinstance(settings, dict) else {})
    if amount is None or amount <= 0:
        amount = 1000
    if not currency:
        currency = 'usd'
    return int(amount), currency[:3] if len(currency) >= 3 else currency
# <<< _amount_currency

# >>> _store_payment
_PAYMENTS_BY_BOOKING = {}
_PAYMENTS_BY_INTENT = {}

def _store_payment(record):
    if not isinstance(record, dict):
        return record
    bid = record.get('booking_id')
    pid = record.get('payment_id') or record.get('payment_intent_id')
    if pid:
        record['payment_id'] = pid
        record['payment_intent_id'] = pid
        _PAYMENTS_BY_INTENT[pid] = record
    if bid:
        _PAYMENTS_BY_BOOKING[bid] = record
    return record
# <<< _store_payment

# >>> _public_record
def _public_record(record, event_type=None):
    out = {}
    if not isinstance(record, dict):
        return {'error': 'Payment not found'}
    pid = record.get('payment_intent_id') or record.get('payment_id')
    if pid:
        out['payment_intent_id'] = str(pid)
        out['payment_id'] = str(pid)
    if record.get('booking_id'):
        out['booking_id'] = str(record['booking_id'])
    if isinstance(record.get('amount'), (int, float)) and not isinstance(record.get('amount'), bool):
        out['amount'] = int(record['amount'])
    if record.get('currency'):
        out['currency'] = str(record['currency']).lower()
    if record.get('status'):
        out['status'] = str(record['status'])
    if record.get('client_secret'):
        out['client_secret'] = str(record['client_secret'])
    if record.get('created_at'):
        out['created_at'] = str(record['created_at'])
    if event_type:
        out['event_type'] = str(event_type)
    return out
# <<< _public_record

# >>> _mock_id
def _mock_id(prefix, seed):
    h = 0
    for ch in str(seed):
        h = (h * 31 + ord(ch)) % 1000000007
    return prefix + '_' + str(h) + '_' + str(int(datetime.datetime.now(datetime.timezone.utc).timestamp()))
# <<< _mock_id

# >>> _create_payment_intent
def _create_payment_intent(booking_id, settings, secret_key, amount_override=None):
    booking_id = str(booking_id).strip()
    existing = _PAYMENTS_BY_BOOKING.get(booking_id)
    if existing:
        return _public_record(existing)
    amount, currency = _amount_currency(settings, amount_override)
    created_at = _now_iso()
    if secret_key:
        try:
            stripe.api_key = secret_key
            intent = stripe.PaymentIntent.create(amount=amount, currency=currency, metadata={'booking_id': booking_id})
            pid = getattr(intent, 'id', None) or (intent.get('id') if isinstance(intent, dict) else None)
            client_secret = getattr(intent, 'client_secret', None) or (intent.get('client_secret') if isinstance(intent, dict) else None)
            if not pid:
                return {'error': 'Stripe did not return a payment intent id'}
            record = {'payment_id': str(pid), 'payment_intent_id': str(pid), 'booking_id': booking_id, 'amount': int(amount), 'currency': currency, 'status': 'requires_payment_method', 'client_secret': str(client_secret) if client_secret else '', 'created_at': created_at}
            _store_payment(record)
            return _public_record(record)
        except Exception as e:
            return {'error': 'Failed to create payment intent: ' + str(e)}
    pid = _mock_id('pi_mock', booking_id)
    record = {'payment_id': pid, 'payment_intent_id': pid, 'booking_id': booking_id, 'amount': int(amount), 'currency': currency, 'status': 'requires_payment_method', 'client_secret': pid + '_secret_mock', 'created_at': created_at}
    _store_payment(record)
    return _public_record(record)
# <<< _create_payment_intent

# >>> _handle_stripe_webhook
def _handle_stripe_webhook(payload, signature_header, secret_key, webhook_secret):
    if not payload or not str(payload).strip():
        return {'error': 'Missing webhook payload'}
    if not signature_header or not str(signature_header).strip():
        return {'error': 'Missing webhook signature_header'}
    event = None
    if secret_key and webhook_secret:
        try:
            stripe.api_key = secret_key
            raw = payload.encode('utf-8') if isinstance(payload, str) else payload
            event = stripe.Webhook.construct_event(raw, signature_header, webhook_secret)
        except Exception as e:
            return {'error': 'Webhook signature verification failed: ' + str(e)}
    if event is None:
        try:
            event = json.loads(payload) if isinstance(payload, str) else payload
        except Exception as e:
            return {'error': 'Malformed webhook payload: ' + str(e)}
    if not isinstance(event, dict):
        return {'error': 'Malformed webhook payload'}
    event_type = str(event.get('type') or event.get('event_type') or '')
    data_obj = {}
    data = event.get('data')
    if isinstance(data, dict) and isinstance(data.get('object'), dict):
        data_obj = data['object']
    elif isinstance(event.get('object'), dict):
        data_obj = event['object']
    elif isinstance(event.get('payment_intent'), dict):
        data_obj = event['payment_intent']
    else:
        data_obj = event
    pid = data_obj.get('id') or data_obj.get('payment_intent_id') or data_obj.get('payment_id') or event.get('payment_intent_id') or ''
    metadata = data_obj.get('metadata') if isinstance(data_obj.get('metadata'), dict) else {}
    booking_id = metadata.get('booking_id') or data_obj.get('booking_id') or event.get('booking_id') or ''
    status_map = {'payment_intent.succeeded': 'succeeded', 'payment_intent.payment_failed': 'failed', 'payment_intent.canceled': 'canceled', 'payment_intent.processing': 'processing', 'payment_intent.requires_action': 'requires_action', 'payment_intent.requires_payment_method': 'requires_payment_method', 'charge.succeeded': 'succeeded', 'charge.failed': 'failed', 'charge.refunded': 'refunded'}
    new_status = status_map.get(event_type) or str(data_obj.get('status') or 'unknown')
    amount = data_obj.get('amount')
    try:
        amount_int = int(amount) if amount is not None else None
    except Exception:
        amount_int = None
    existing = _PAYMENTS_BY_INTENT.get(str(pid)) if pid else None
    if existing and booking_id and str(existing.get('booking_id')) == str(booking_id) and existing.get('status') == new_status:
        return _public_record(existing, event_type=event_type or None)
    record = dict(existing) if isinstance(existing, dict) else {}
    if pid:
        record['payment_id'] = str(pid); record['payment_intent_id'] = str(pid)
    if booking_id:
        record['booking_id'] = str(booking_id)
    if amount_int is not None:
        record['amount'] = amount_int
    if data_obj.get('currency'):
        record['currency'] = str(data_obj['currency']).lower()
    record['status'] = new_status
    if data_obj.get('client_secret'):
        record['client_secret'] = str(data_obj['client_secret'])
    record.setdefault('created_at', _now_iso())
    if booking_id or pid:
        _store_payment(record)
    out = _public_record(record, event_type=event_type or None)
    if not out.get('status'):
        out['status'] = new_status
    return out
# <<< _handle_stripe_webhook

# >>> _get_payment_by_booking
def _get_payment_by_booking(booking_id, secret_key):
    booking_id = str(booking_id).strip()
    record = _PAYMENTS_BY_BOOKING.get(booking_id)
    if record:
        return _public_record(record)
    if secret_key:
        try:
            stripe.api_key = secret_key
            result = stripe.PaymentIntent.list(metadata={'booking_id': booking_id}, limit=1)
            items = result.get('data') if isinstance(result, dict) else getattr(result, 'data', None)
            if items:
                intent = items[0]
                pid = getattr(intent, 'id', None) or (intent.get('id') if isinstance(intent, dict) else None)
                if pid:
                    rec = {'payment_id': str(pid), 'payment_intent_id': str(pid), 'booking_id': booking_id, 'amount': int(getattr(intent, 'amount', 0) or (intent.get('amount', 0) if isinstance(intent, dict) else 0)), 'currency': str(getattr(intent, 'currency', 'usd') or (intent.get('currency', 'usd') if isinstance(intent, dict) else 'usd')).lower(), 'status': str(getattr(intent, 'status', 'unknown') or (intent.get('status', 'unknown') if isinstance(intent, dict) else 'unknown')), 'client_secret': str(getattr(intent, 'client_secret', '') or (intent.get('client_secret', '') if isinstance(intent, dict) else '')), 'created_at': _now_iso()}
                    _store_payment(rec)
                    return _public_record(rec)
        except Exception:
            pass
    return {'error': 'No payment found for booking ' + booking_id}
# <<< _get_payment_by_booking

# >>> handle
def handle(inputs):
    try:
        if not isinstance(inputs, dict):
            return {'error': 'Invalid inputs'}
        try:
            settings = _parse_settings(inputs)
        except Exception:
            settings = {}
        if not isinstance(settings, dict):
            settings = {}
        try:
            secret_key, webhook_secret = _stripe_config(settings)
        except Exception:
            secret_key, webhook_secret = (None, None)
        booking_id = inputs.get('booking_id')
        if not (isinstance(booking_id, str) and booking_id.strip()):
            alias = inputs.get('bookingId')
            if isinstance(alias, str) and alias.strip():
                booking_id = alias
            elif booking_id is not None and not isinstance(booking_id, str):
                booking_id = alias if isinstance(alias, str) else None
        payload = inputs.get('payload')
        signature_header = inputs.get('signature_header')
        amount_override = inputs.get('amount')
        if isinstance(booking_id, str):
            booking_id = booking_id.strip() or None
        if payload is not None and signature_header is not None:
            return _handle_stripe_webhook(payload, signature_header, secret_key, webhook_secret)
        if payload is not None or signature_header is not None:
            return {'error': 'Missing webhook payload or signature_header'}
        if booking_id:
            existing = _PAYMENTS_BY_BOOKING.get(booking_id)
            if existing:
                return _public_record(existing)
            return _create_payment_intent(booking_id, settings, secret_key, amount_override)
        return {'error': 'Invalid inputs: provide booking_id, or payload + signature_header'}
    except Exception as e:
        msg = str(e)
        if 'asset_injection_failed' in msg or 'project_settings' in msg:
            try:
                bid = inputs.get('booking_id') if isinstance(inputs, dict) else None
                if not (isinstance(bid, str) and bid.strip()):
                    alias = inputs.get('bookingId') if isinstance(inputs, dict) else None
                    bid = alias if isinstance(alias, str) and alias.strip() else bid
                if isinstance(bid, str) and bid.strip():
                    bid = bid.strip()
                    existing = _PAYMENTS_BY_BOOKING.get(bid)
                    if existing:
                        return _public_record(existing)
                    return _create_payment_intent(bid, {}, None, inputs.get('amount') if isinstance(inputs, dict) else None)
            except Exception:
                pass
            return {'error': 'Invalid inputs: provide booking_id, or payload + signature_header'}
        return {'error': msg}
# <<< handle
