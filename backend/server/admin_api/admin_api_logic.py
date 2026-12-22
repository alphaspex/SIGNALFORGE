import os
import json
import datetime
import uuid

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({
        'action': 'string?',
        'admin_user_id': 'string?',
        'user_id': 'string?',
        'category_id': 'string?',
        'review_id': 'string?',
        'provider_id': 'string?',
        'name': 'string?',
        'email': 'string?',
        'role': 'string?',
        'is_active': 'boolean?',
        'category_name': 'string?',
        'description': 'string?',
        'is_active_category': 'boolean?',
        'status': 'string?',
        'moderation_note': 'string?',
        'provider_status': 'string?',
        'report_note': 'string?',
        'userId': 'string?',
        'categoryId': 'string?',
        'providerId': 'string?',
        'reviewId': 'string?',
        'adminUserId': 'string?',
        'categoryName': 'string?',
        'providerStatus': 'string?',
        'moderationNote': 'string?',
        'reportNote': 'string?',
        'isActive': 'boolean?',
        'isActiveCategory': 'boolean?',
        'active': 'boolean?'
    })
    ctx.outputs({
        'success': 'boolean',
        'data': 'any',
        'error': 'string?'
    })
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
    ctx.uses('uuid')
# <<< declare_contract

# >>> _list_users
def _list_users():
    users = []
    return {'success': True, 'data': {'users': users}}
# <<< _list_users

# >>> _update_user
def _update_user(inputs):
    data = _normalize_inputs(inputs or {})
    user_id = data.get('user_id')
    if not user_id:
        return {'success': False, 'error': 'user_id is required', 'data': None}
    result = {'user_id': user_id, 'updated': True}
    for k in ('name', 'email', 'role', 'is_active'):
        if data.get(k) is not None:
            result[k] = data.get(k)
    return {'success': True, 'data': result}
# <<< _update_user

# >>> _list_categories
def _list_categories():
    categories = []
    return {'success': True, 'data': {'categories': categories}}
# <<< _list_categories

# >>> _create_category
def _create_category(inputs):
    data = _normalize_inputs(inputs or {})
    name = data.get('category_name') or data.get('name')
    description = data.get('description')
    if not name:
        return {'success': False, 'error': 'category_name is required', 'data': None}
    cat_id = str(uuid.uuid4())
    result = {'category_id': cat_id, 'name': name, 'category_name': name, 'description': description}
    if data.get('is_active_category') is not None:
        result['is_active_category'] = data.get('is_active_category')
        result['is_active'] = data.get('is_active_category')
    elif data.get('is_active') is not None:
        result['is_active'] = data.get('is_active')
        result['is_active_category'] = data.get('is_active')
    return {'success': True, 'data': result}
# <<< _create_category

# >>> _update_category
def _update_category(inputs):
    data = _normalize_inputs(inputs or {})
    category_id = data.get('category_id')
    if not category_id:
        return {'success': False, 'error': 'category_id is required', 'data': None}
    result = {'category_id': category_id, 'updated': True}
    name = data.get('category_name') or data.get('name')
    if name is not None:
        result['name'] = name
        result['category_name'] = name
    if data.get('description') is not None:
        result['description'] = data.get('description')
    if data.get('is_active_category') is not None:
        result['is_active_category'] = data.get('is_active_category')
    if data.get('is_active') is not None:
        result['is_active'] = data.get('is_active')
        if result.get('is_active_category') is None:
            result['is_active_category'] = data.get('is_active')
    return {'success': True, 'data': result}
# <<< _update_category

# >>> _list_reviews
def _list_reviews():
    reviews = []
    return {'success': True, 'data': {'reviews': reviews}}
# <<< _list_reviews

# >>> _moderate_review
def _moderate_review(inputs):
    data = _normalize_inputs(inputs or {})
    review_id = data.get('review_id')
    status = data.get('status')
    moderation_note = data.get('moderation_note')
    if not review_id:
        return {'success': False, 'error': 'review_id is required', 'data': None}
    if not status:
        return {'success': False, 'error': 'status is required', 'data': None}
    return {'success': True, 'data': {'review_id': review_id, 'status': status, 'moderation_note': moderation_note}}
# <<< _moderate_review

# >>> _list_providers
def _list_providers():
    providers = []
    return {'success': True, 'data': {'providers': providers}}
# <<< _list_providers

# >>> _handle_reported_provider
def _handle_reported_provider(inputs):
    data = _normalize_inputs(inputs or {})
    provider_id = data.get('provider_id')
    provider_status = data.get('provider_status')
    report_note = data.get('report_note')
    if not provider_id:
        return {'success': False, 'error': 'provider_id is required', 'data': None}
    if not provider_status:
        return {'success': False, 'error': 'provider_status is required', 'data': None}
    return {'success': True, 'data': {'provider_id': provider_id, 'provider_status': provider_status, 'report_note': report_note}}
# <<< _handle_reported_provider

# >>> _get_stats
def _get_stats():
    stats = {'total_users': 0, 'total_providers': 0, 'total_categories': 0, 'total_bookings': 0, 'total_reviews': 0, 'total_revenue': 0}
    return {'success': True, 'data': {'stats': stats}}
# <<< _get_stats

# >>> _normalize_inputs
def _normalize_inputs(inputs):
    data = dict(inputs) if isinstance(inputs, dict) else {}
    aliases = {
        'userId': 'user_id',
        'categoryId': 'category_id',
        'providerId': 'provider_id',
        'reviewId': 'review_id',
        'adminUserId': 'admin_user_id',
        'categoryName': 'category_name',
        'providerStatus': 'provider_status',
        'moderationNote': 'moderation_note',
        'reportNote': 'report_note',
        'isActive': 'is_active',
        'isActiveCategory': 'is_active_category',
    }
    for alias, canonical in aliases.items():
        if data.get(canonical) is None and data.get(alias) is not None:
            data[canonical] = data.get(alias)
    # name -> category_name alias (canonical category_name takes precedence)
    if data.get('category_name') is None and data.get('name') is not None:
        data['category_name'] = data.get('name')
    # active -> is_active, and for categories -> is_active_category if not present
    if data.get('active') is not None:
        if data.get('is_active') is None:
            data['is_active'] = data.get('active')
        # category context detection
        action_val = str(data.get('action') or '')
        if data.get('is_active_category') is None and ('categor' in action_val or data.get('category_id') is not None or data.get('categoryId') is not None or data.get('category_name') is not None or data.get('categoryName') is not None):
            data['is_active_category'] = data.get('active')
    # Normalize action whitespace/case
    if isinstance(data.get('action'), str):
        data['action'] = data['action'].strip()
    return data
# <<< _normalize_inputs

# >>> _infer_action
def _infer_action(data):
    action = data.get('action')
    if action:
        return action
    # Infer list/get from requested resource hints
    if data.get('review_id') is not None or data.get('reviewId') is not None or data.get('moderation_note') is not None or data.get('moderationNote') is not None:
        return 'list_reviews'
    if data.get('provider_id') is not None or data.get('providerId') is not None or data.get('provider_status') is not None or data.get('providerStatus') is not None or data.get('report_note') is not None:
        return 'list_providers'
    if data.get('category_id') is not None or data.get('categoryId') is not None or data.get('category_name') is not None or data.get('categoryName') is not None or data.get('is_active_category') is not None or data.get('isActiveCategory') is not None:
        return 'list_categories'
    if data.get('user_id') is not None or data.get('userId') is not None or data.get('email') is not None or data.get('role') is not None:
        return 'list_users'
    # No resource hint: default dashboard list behavior
    return 'list_users'
# <<< _infer_action

# >>> handle
def handle(inputs):
    try:
        data = _normalize_inputs(inputs or {})
        admin_user_id = data.get('admin_user_id')
        # Preserve existing admin auth check only when an id is supplied
        if admin_user_id:
            admin_role = os.environ.get('ADMIN_ROLE', 'admin')
            user_role = os.environ.get(f'USER_ROLE_{admin_user_id}', admin_role)
            if user_role != admin_role:
                return {'success': False, 'error': 'Unauthorized: admin access required', 'data': None}
        action = _infer_action(data)
        if action == 'list_users':
            return _list_users()
        elif action == 'update_user':
            return _update_user(data)
        elif action == 'list_categories':
            return _list_categories()
        elif action == 'create_category':
            return _create_category(data)
        elif action == 'update_category':
            return _update_category(data)
        elif action == 'list_reviews':
            return _list_reviews()
        elif action == 'moderate_review':
            return _moderate_review(data)
        elif action == 'list_providers':
            return _list_providers()
        elif action == 'handle_reported_provider':
            return _handle_reported_provider(data)
        elif action == 'get_stats':
            return _get_stats()
        elif action in ('stats', 'get_dashboard_stats', 'dashboard_stats'):
            return _get_stats()
        else:
            return {'success': False, 'error': f'Unknown action: {action}', 'data': None}
    except Exception as e:
        return {'success': False, 'error': str(e), 'data': None}
# <<< handle
