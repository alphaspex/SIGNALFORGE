import os
import json
import datetime
import uuid

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'operation': 'string?', 'service_id': 'string?', 'serviceId': 'string?', 'review_id': 'string?', 'reviewId': 'string?', 'customer_id': 'string?', 'customerId': 'string?', 'rating': 'int?', 'comment': 'string?', 'path_id': 'string?'})
    ctx.outputs({'success': 'boolean', 'data': 'any?', 'error': 'string?'})
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
    ctx.uses('uuid')
# <<< declare_contract

# >>> _get_reviews_by_service_id
def _get_reviews_by_service_id(inputs):
    try:
        service_id = inputs.get('service_id') or inputs.get('path_id') or inputs.get('review_id')
        if not service_id or not isinstance(service_id, str):
            return {'success': False, 'error': 'service_id is required'}
        reviews_db, err = _load_db(inputs, 'reviews_db')
        if err:
            reviews_db = []
        reviews = [dict(r) for r in (reviews_db or []) if isinstance(r, dict) and r.get('service_id') == service_id]
        reviews.sort(key=lambda r: r.get('created_at', '') or '', reverse=True)
        return {'success': True, 'data': reviews}
    except Exception as e:
        return {'success': False, 'error': str(e)}
# <<< _get_reviews_by_service_id

# >>> _create_review
def _create_review(inputs):
    try:
        service_id = inputs.get('service_id')
        customer_id = inputs.get('customer_id')
        rating = inputs.get('rating')
        comment = inputs.get('comment')
        if not service_id or not isinstance(service_id, str):
            return {'success': False, 'error': 'service_id is required'}
        if not customer_id or not isinstance(customer_id, str):
            return {'success': False, 'error': 'customer_id is required'}
        rerr = _validate_rating(rating)
        if rerr:
            return {'success': False, 'error': rerr}
        if comment is None:
            return {'success': False, 'error': 'comment is required'}
        if not isinstance(comment, str):
            return {'success': False, 'error': 'comment must be a string'}
        try:
            bookings_db, err = _load_db(inputs, 'bookings_db')
        except Exception:
            bookings_db = []
        if bookings_db:
            has_booking = any(isinstance(b, dict) and b.get('customer_id') == customer_id and b.get('service_id') == service_id for b in bookings_db)
            if not has_booking:
                return {'success': False, 'error': 'No booking found for this customer and service'}
        reviews_db, err = _load_db(inputs, 'reviews_db')
        if err or not isinstance(reviews_db, list):
            reviews_db = []
        now = _now_iso()
        new_review = {'id': str(uuid.uuid4()), 'review_id': None, 'service_id': service_id, 'customer_id': customer_id, 'rating': rating, 'comment': comment, 'created_at': now, 'updated_at': now}
        new_review['review_id'] = new_review['id']
        reviews_db.append(new_review)
        _save_db(inputs, 'reviews_db', reviews_db)
        return {'success': True, 'data': dict(new_review)}
    except Exception as e:
        return {'success': False, 'error': str(e)}
# <<< _create_review

# >>> _update_review
def _update_review(inputs):
    try:
        review_id = inputs.get('review_id') or inputs.get('id') or inputs.get('path_id')
        customer_id = inputs.get('customer_id')
        rating = inputs.get('rating')
        comment = inputs.get('comment')
        if not review_id or not isinstance(review_id, str):
            return {'success': False, 'error': 'review_id is required'}
        rerr = _validate_rating(rating)
        if rerr:
            return {'success': False, 'error': rerr}
        if comment is None:
            return {'success': False, 'error': 'comment is required'}
        if not isinstance(comment, str):
            return {'success': False, 'error': 'comment must be a string'}
        reviews_db, err = _load_db(inputs, 'reviews_db')
        if err or not isinstance(reviews_db, list):
            reviews_db = []
        review = next((r for r in reviews_db if isinstance(r, dict) and (r.get('id') == review_id or r.get('review_id') == review_id)), None)
        if not review:
            return {'success': False, 'error': 'Review not found'}
        if customer_id is not None and review.get('customer_id') != customer_id:
            return {'success': False, 'error': 'Not authorized to update this review'}
        review['rating'] = rating
        review['comment'] = comment
        review['updated_at'] = _now_iso()
        _save_db(inputs, 'reviews_db', reviews_db)
        return {'success': True, 'data': dict(review)}
    except Exception as e:
        return {'success': False, 'error': str(e)}
# <<< _update_review

# >>> _delete_review
def _delete_review(inputs):
    try:
        review_id = inputs.get('review_id') or inputs.get('id') or inputs.get('path_id')
        customer_id = inputs.get('customer_id')
        if not review_id or not isinstance(review_id, str):
            return {'success': False, 'error': 'review_id is required'}
        reviews_db, err = _load_db(inputs, 'reviews_db')
        if err or not isinstance(reviews_db, list):
            reviews_db = []
        idx = next((i for i, r in enumerate(reviews_db) if isinstance(r, dict) and (r.get('id') == review_id or r.get('review_id') == review_id)), None)
        if idx is None:
            return {'success': False, 'error': 'Review not found'}
        review = reviews_db[idx]
        if customer_id is not None and review.get('customer_id') != customer_id:
            return {'success': False, 'error': 'Not authorized to delete this review'}
        deleted = reviews_db.pop(idx)
        _save_db(inputs, 'reviews_db', reviews_db)
        return {'success': True, 'data': {'id': deleted.get('id') or deleted.get('review_id'), 'review_id': deleted.get('review_id') or deleted.get('id'), 'message': 'Review deleted successfully'}}
    except Exception as e:
        return {'success': False, 'error': str(e)}
# <<< _delete_review

# >>> _now_iso
def _now_iso():
    return datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')
# <<< _now_iso

# >>> _validate_rating
def _validate_rating(rating):
    if rating is None:
        return 'rating is required'
    if isinstance(rating, bool) or not isinstance(rating, int):
        return 'rating must be an integer between 1 and 5'
    if rating < 1 or rating > 5:
        return 'rating must be an integer between 1 and 5'
    return None
# <<< _validate_rating

# >>> _load_db
def _load_db(inputs, key):
    try:
        assets = inputs.get('_assets') if isinstance(inputs, dict) else None
        if isinstance(assets, dict) and key in assets:
            val = assets.get(key)
            if val is None:
                return ([], None)
            if isinstance(val, list):
                return (val, None)
            if isinstance(val, dict):
                inner = val.get(key) or val.get('data') or val.get('items')
                if isinstance(inner, list):
                    return (inner, None)
                return ([], None)
            if isinstance(val, str):
                if not val.strip():
                    return ([], None)
                try:
                    parsed = json.loads(val)
                except Exception:
                    return ([], None)
                return (parsed, None) if isinstance(parsed, list) else ([], None)
            return ([], None)
    except Exception:
        pass
    try:
        store = getattr(_load_db, '_memory_store', None)
        if isinstance(store, dict) and isinstance(store.get(key), list):
            return (store.get(key), None)
    except Exception:
        pass
    try:
        path = os.environ.get(key.upper() + '_PATH') or os.environ.get(key.upper() + '_FILE')
        if path and os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    parsed = json.load(f)
            except Exception:
                parsed = None
            if isinstance(parsed, list):
                return (parsed, None)
            if isinstance(parsed, dict):
                inner = parsed.get(key) or parsed.get('data') or parsed.get('items')
                if isinstance(inner, list):
                    return (inner, None)
    except Exception:
        pass
    return ([], None)
# <<< _load_db

# >>> _save_db
def _save_db(inputs, key, db):
    try:
        if not isinstance(db, list):
            db = []
        try:
            store = getattr(_load_db, '_memory_store', None)
            if not isinstance(store, dict):
                store = {}
                _load_db._memory_store = store
            store[key] = db
        except Exception:
            pass
        try:
            assets = inputs.get('_assets') if isinstance(inputs, dict) else None
            if isinstance(assets, dict) and key in assets and isinstance(assets.get(key), list):
                return None
        except Exception:
            pass
        try:
            path = os.environ.get(key.upper() + '_PATH') or os.environ.get(key.upper() + '_FILE')
            if not path:
                return None
            tmp = path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(db, f)
            os.replace(tmp, path)
        except Exception:
            pass
    except Exception:
        pass
    return None
# <<< _save_db

# >>> _normalize_inputs
def _normalize_inputs(inputs):
    normalized = dict(inputs)
    for alias, snake in (('serviceId', 'service_id'), ('customerId', 'customer_id'), ('reviewId', 'review_id'), ('path_id', 'review_id')):
        snake_val = normalized.get(snake)
        alias_val = normalized.get(alias)
        if (snake_val is None or snake_val == '') and alias_val is not None and alias_val != '':
            normalized[snake] = alias_val
    return normalized
# <<< _normalize_inputs

# >>> handle
def handle(inputs):
    try:
        if not isinstance(inputs, dict):
            return {'success': False, 'error': 'inputs must be an object'}
        normalized = _normalize_inputs(inputs)
        operation = normalized.get('operation')
        if operation is None or (isinstance(operation, str) and operation.strip() == ''):
            service_id = normalized.get('service_id')
            customer_id = normalized.get('customer_id')
            review_id = normalized.get('review_id')
            rating = normalized.get('rating')
            comment = normalized.get('comment')
            has_rating = rating is not None
            has_comment = comment is not None
            if review_id and (has_rating or has_comment):
                operation = 'update'
            elif review_id and customer_id:
                operation = 'delete'
            elif review_id and not service_id:
                operation = 'delete'
            elif service_id and customer_id and has_rating and has_comment:
                operation = 'create'
            elif service_id and not review_id and not customer_id and not has_rating and not has_comment:
                operation = 'get'
            elif normalized.get('path_id') and not customer_id and not has_rating and not has_comment:
                operation = 'get'
            else:
                return {'success': False, 'error': 'Unknown operation'}
        elif not isinstance(operation, str):
            return {'success': False, 'error': 'Unknown operation'}
        else:
            operation = operation.strip()
        if operation in ('get', 'get_reviews_by_service_id', 'list', 'get_reviews'):
            return _get_reviews_by_service_id(normalized)
        elif operation in ('create', 'create_review'):
            return _create_review(normalized)
        elif operation in ('update', 'update_review'):
            return _update_review(normalized)
        elif operation in ('delete', 'delete_review'):
            return _delete_review(normalized)
        else:
            return {'success': False, 'error': 'Unknown operation'}
    except Exception as e:
        return {'success': False, 'error': str(e)}
# <<< handle
