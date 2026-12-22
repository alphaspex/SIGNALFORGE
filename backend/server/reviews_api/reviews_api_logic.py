import os
import json
import datetime
import uuid

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({
        'operation': 'string',
        'service_id': 'string?',
        'review_id': 'string?',
        'customer_id': 'string?',
        'rating': 'int?',
        'comment': 'string?'
    })
    ctx.outputs({
        'success': 'boolean',
        'data': 'any?',
        'error': 'string?'
    })
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
    ctx.uses('uuid')
    ctx.data('reviews_db')
    ctx.data('bookings_db')
# <<< declare_contract

# >>> _get_reviews_by_service_id
def _get_reviews_by_service_id(inputs):
    service_id = inputs.get('service_id')
    if not service_id:
        return {'success': False, 'error': 'service_id is required'}
    
    reviews_db = inputs.get('_assets', {}).get('reviews_db', [])
    reviews = [r for r in reviews_db if r.get('service_id') == service_id]
    reviews.sort(key=lambda r: r.get('created_at', ''), reverse=True)
    
    return {'success': True, 'data': reviews}
# <<< _get_reviews_by_service_id

# >>> _create_review
def _create_review(inputs):
    service_id = inputs.get('service_id')
    customer_id = inputs.get('customer_id')
    rating = inputs.get('rating')
    comment = inputs.get('comment', '')
    
    if not service_id:
        return {'success': False, 'error': 'service_id is required'}
    if not customer_id:
        return {'success': False, 'error': 'customer_id is required'}
    if rating is None or not isinstance(rating, int) or rating < 1 or rating > 5:
        return {'success': False, 'error': 'rating must be an integer between 1 and 5'}
    
    bookings_db = inputs.get('_assets', {}).get('bookings_db', [])
    has_completed_booking = any(
        b.get('customer_id') == customer_id and
        b.get('service_id') == service_id and
        b.get('status') == 'completed'
        for b in bookings_db
    )
    
    if not has_completed_booking:
        return {'success': False, 'error': 'Customer must have a completed booking for this service before leaving a review'}
    
    reviews_db = inputs.get('_assets', {}).get('reviews_db', [])
    
    # Check for existing review from this customer for this service
    existing = next((r for r in reviews_db if r.get('customer_id') == customer_id and r.get('service_id') == service_id), None)
    if existing:
        return {'success': False, 'error': 'Review already exists for this service by this customer'}
    
    new_review = {
        'id': str(uuid.uuid4()),
        'service_id': service_id,
        'customer_id': customer_id,
        'rating': rating,
        'comment': comment,
        'created_at': datetime.datetime.utcnow().isoformat() + 'Z',
        'updated_at': datetime.datetime.utcnow().isoformat() + 'Z'
    }
    
    reviews_db.append(new_review)
    
    return {'success': True, 'data': new_review}
# <<< _create_review

# >>> _update_review
def _update_review(inputs):
    review_id = inputs.get('review_id')
    customer_id = inputs.get('customer_id')
    rating = inputs.get('rating')
    comment = inputs.get('comment', '')
    
    if not review_id:
        return {'success': False, 'error': 'review_id is required'}
    if not customer_id:
        return {'success': False, 'error': 'customer_id is required'}
    
    reviews_db = inputs.get('_assets', {}).get('reviews_db', [])
    review = next((r for r in reviews_db if r.get('id') == review_id), None)
    
    if not review:
        return {'success': False, 'error': 'Review not found'}
    
    if review.get('customer_id') != customer_id:
        return {'success': False, 'error': 'Not authorized to update this review'}
    
    if rating is not None:
        if not isinstance(rating, int) or rating < 1 or rating > 5:
            return {'success': False, 'error': 'rating must be an integer between 1 and 5'}
        review['rating'] = rating
    
    if comment is not None:
        review['comment'] = comment
    
    review['updated_at'] = datetime.datetime.utcnow().isoformat() + 'Z'
    
    return {'success': True, 'data': review}
# <<< _update_review

# >>> _delete_review
def _delete_review(inputs):
    review_id = inputs.get('review_id')
    customer_id = inputs.get('customer_id')
    
    if not review_id:
        return {'success': False, 'error': 'review_id is required'}
    if not customer_id:
        return {'success': False, 'error': 'customer_id is required'}
    
    reviews_db = inputs.get('_assets', {}).get('reviews_db', [])
    review_index = next((i for i, r in enumerate(reviews_db) if r.get('id') == review_id), None)
    
    if review_index is None:
        return {'success': False, 'error': 'Review not found'}
    
    review = reviews_db[review_index]
    
    if review.get('customer_id') != customer_id:
        return {'success': False, 'error': 'Not authorized to delete this review'}
    
    deleted_review = reviews_db.pop(review_index)
    
    return {'success': True, 'data': {'id': deleted_review.get('id'), 'message': 'Review deleted successfully'}}
# <<< _delete_review

# >>> handle
def handle(inputs):
    operation = inputs.get('operation')
    
    if operation == 'get_reviews_by_service_id':
        return _get_reviews_by_service_id(inputs)
    elif operation == 'create_review':
        return _create_review(inputs)
    elif operation == 'update_review':
        return _update_review(inputs)
    elif operation == 'delete_review':
        return _delete_review(inputs)
    else:
        return {'success': False, 'error': 'Unknown operation'}
# <<< handle
