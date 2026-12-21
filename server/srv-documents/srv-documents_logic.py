import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'document_id': 'string?', 'title': 'string?', 'file_name': 'string?', 'description': 'string?', 'status': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'document': 'dict?', 'documents': 'list?'})
    ctx.uses('json')
    ctx.data('documents-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    def _s(v):
        return v if isinstance(v, str) else ''
    def _present(v):
        return isinstance(v, str) and v.strip() != ''
    actor_role = _s(inputs.get('actor_role')).strip().lower()
    privileged = actor_role in ('editor', 'admin')
    document_id = _s(inputs.get('document_id')).strip()
    title = inputs.get('title')
    file_name = inputs.get('file_name')
    description = inputs.get('description')
    status_in = inputs.get('status')
    assets = inputs.get('_assets') if isinstance(inputs.get('_assets'), dict) else {}
    raw = assets.get('documents-store.json')
    store = None
    if isinstance(raw, dict):
        store = raw
    elif isinstance(raw, str):
        try:
            parsed = json.loads(raw) if raw.strip() else {}
            store = parsed if isinstance(parsed, dict) else {}
        except Exception:
            store = {}
    else:
        store = {}
    if not isinstance(store.get('documents'), dict):
        store['documents'] = {}
    documents = store['documents']
    def _write_back():
        try:
            if isinstance(raw, dict):
                raw.clear()
                raw.update(store)
            else:
                assets['documents-store.json'] = json.dumps(store)
                inputs['_assets'] = assets
        except Exception:
            pass
    def _err(code, msg):
        return {'ok': False, 'status': code, 'error': msg}
    # Update: document_id present
    if document_id:
        if not privileged:
            return _err(403, 'forbidden: viewer role cannot update documents')
        existing = documents.get(document_id)
        if not isinstance(existing, dict):
            return _err(404, 'document not found')
        updated = dict(existing)
        changed = False
        for field, val in (('title', title), ('file_name', file_name), ('description', description), ('status', status_in)):
            if _present(val):
                updated[field] = val
                changed = True
        updated['id'] = document_id
        updated['document_id'] = document_id
        if changed:
            documents[document_id] = updated
            _write_back()
        return {'ok': True, 'status': 200, 'document': dict(updated)}
    # Create: title present without document_id
    if _present(title):
        if not privileged:
            return _err(403, 'forbidden: viewer role cannot create documents')
        n = len(documents) + 1
        new_id = 'doc-%d' % n
        while new_id in documents:
            n += 1
            new_id = 'doc-%d' % n
        doc = {'id': new_id, 'document_id': new_id, 'title': title, 'file_name': file_name if _present(file_name) else '', 'description': description if _present(description) else '', 'status': status_in if _present(status_in) else 'draft'}
        documents[new_id] = doc
        _write_back()
        return {'ok': True, 'status': 201, 'document': dict(doc)}
    # List: no document_id and no title
    items = []
    for key in sorted(documents.keys()):
        val = documents[key]
        if isinstance(val, dict):
            items.append(dict(val))
        else:
            items.append({'id': key, 'document_id': key, 'value': val})
    if _present(status_in):
        items = [d for d in items if d.get('status') == status_in]
    return {'ok': True, 'status': 200, 'documents': items}
# <<< handle
