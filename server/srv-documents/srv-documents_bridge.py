# >>> _validate_optional_strings
def _validate_optional_strings(payload):
    if payload is None:
        return True
    if not isinstance(payload, dict):
        raise ValueError('payload must be an object')
    for field in ('title', 'file_name', 'description', 'status', 'actor_role'):
        if field in payload and payload[field] is not None and not isinstance(payload[field], str):
            raise ValueError(field + ' must be a string')
    if 'document_id' in payload and payload['document_id'] is not None and not isinstance(payload['document_id'], str):
        raise ValueError('document_id must be a string')
    return True
# <<< _validate_optional_strings

# >>> _validate_update_document_id
def _validate_update_document_id(payload):
    if payload is None:
        raise ValueError('document_id is required for documents-update')
    if not isinstance(payload, dict):
        raise ValueError('payload must be an object')
    route_id = payload.get('route_id') or payload.get('_route_id') or payload.get('__route_id')
    method = payload.get('method') or payload.get('_method')
    path = payload.get('path') or payload.get('_path') or ''
    is_update = route_id == 'documents-update' or method == 'PUT' or (isinstance(path, str) and path.startswith('/api/documents/'))
    if is_update:
        doc_id = payload.get('document_id')
        if not isinstance(doc_id, str) or not doc_id.strip():
            raise ValueError('document_id is required and must be non-empty for documents-update')
    return True
# <<< _validate_update_document_id

# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.feeds('srv-documents')
    ctx.route('/api/documents', 'GET', 'documents-list')
    ctx.route('/api/documents', 'POST', 'documents-create')
    ctx.route('/api/documents/:document_id', 'PUT', 'documents-update')
    ctx.validate(ctx.ref('_validate_optional_strings'))
    ctx.validate(ctx.ref('_validate_update_document_id'))
# <<< declare_bridge
