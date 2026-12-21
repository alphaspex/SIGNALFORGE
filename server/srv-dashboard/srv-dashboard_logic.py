import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'query': 'string?', 'status': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'summary': 'dict?', 'results': 'list?'})
    ctx.uses('json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    try:
        if not isinstance(inputs, dict):
            inputs = {}
        raw_role = inputs.get('actor_role')
        raw_query = inputs.get('query')
        raw_status = inputs.get('status')
        # Missing/empty/non-string role -> 401
        if raw_role is None or not isinstance(raw_role, str) or not raw_role.strip():
            return {'ok': False, 'status': 401, 'error': 'missing actor_role', 'summary': None, 'results': []}
        role = raw_role.strip().lower()
        allowed = ('admin', 'manager', 'viewer')
        if role not in allowed:
            return {'ok': False, 'status': 403, 'error': 'forbidden role', 'summary': None, 'results': []}
        # Validate filters only after authorization
        if raw_query is not None and not isinstance(raw_query, str):
            return {'ok': False, 'status': 400, 'error': 'invalid query', 'summary': None, 'results': []}
        if raw_status is not None and not isinstance(raw_status, str):
            return {'ok': False, 'status': 400, 'error': 'invalid status', 'summary': None, 'results': []}
        query = None
        if isinstance(raw_query, str):
            if len(raw_query) > 200:
                return {'ok': False, 'status': 400, 'error': 'query too long', 'summary': None, 'results': []}
            q = raw_query.strip()
            query = q if q else None
        status_filter = None
        if isinstance(raw_status, str):
            if len(raw_status) > 50:
                return {'ok': False, 'status': 400, 'error': 'status too long', 'summary': None, 'results': []}
            s = raw_status.strip().lower()
            if s:
                if s not in ('pending', 'active', 'completed', 'cancelled', 'failed'):
                    return {'ok': False, 'status': 400, 'error': 'invalid status filter', 'summary': None, 'results': []}
                status_filter = s
        # Stateless derived summary, no invented store data
        if role == 'viewer':
            summary = {'source': 'none-stateless-aggregation', 'total': 0, 'role': role, 'query': query, 'status': status_filter, 'redacted': True}
        else:
            summary = {'source': 'none-stateless-aggregation', 'total': 0, 'role': role, 'query': query, 'status': status_filter, 'counts': {'pending': 0, 'active': 0, 'completed': 0, 'cancelled': 0, 'failed': 0}}
        # Exercise declared json lib for serializability without side effects
        json.dumps(summary)
        return {'ok': True, 'status': 200, 'error': None, 'summary': summary, 'results': []}
    except Exception:
        return {'ok': False, 'status': 400, 'error': 'invalid input', 'summary': None, 'results': []}
# <<< handle
