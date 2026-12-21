import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'config_value': 'string?', 'module_id': 'string?', 'report_id': 'string?', 'status': 'string?', 'title': 'string?'})
    ctx.outputs({'error': 'string?', 'ok': 'boolean', 'report': 'dict?', 'reports': 'list?', 'status': 'int'})
    ctx.uses('json')
    ctx.data('reports-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    assets = inputs.get('_assets') or {}
    raw = assets.get('reports-store.json') if isinstance(assets, dict) else None
    store = {}
    if isinstance(raw, dict):
        store = raw
    elif isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                store = parsed
        except Exception:
            store = {}
    elif isinstance(raw, (bytes, bytearray)) and raw:
        try:
            parsed = json.loads(bytes(raw).decode('utf-8'))
            if isinstance(parsed, dict):
                store = parsed
        except Exception:
            store = {}
    if not isinstance(store.get('reports'), dict):
        store['reports'] = {}
    reports = store['reports']
    actor_role = inputs.get('actor_role')
    config_value = inputs.get('config_value')
    module_id = inputs.get('module_id')
    report_id = inputs.get('report_id')
    status_in = inputs.get('status')
    title = inputs.get('title')
    def _has(v):
        return isinstance(v, str) and v.strip() != ''
    def _is_generate_token(v):
        return _has(v) and 'generate' in v.strip().lower()
    generate_intent = _is_generate_token(config_value) or _is_generate_token(status_in) or _is_generate_token(title) or (_has(config_value) and config_value.strip().lower() in ('generate', 'generated', 'run', 'create_report'))
    # Also treat explicit config presence combined with report_id/title as generate intent if config mentions generate handled above; config alone with generate token is primary signal.
    def _writeback():
        try:
            if isinstance(raw, dict):
                raw.clear()
                raw.update(store)
            elif isinstance(assets, dict):
                if isinstance(raw, str):
                    assets['reports-store.json'] = json.dumps(store)
                else:
                    assets['reports-store.json'] = store
        except Exception:
            pass
    def _new_id():
        n = len(reports) + 1
        while ('report-%d' % n) in reports:
            n += 1
        return 'report-%d' % n
    if generate_intent:
        if actor_role not in ('Administrator', 'Manager'):
            return {'ok': False, 'status': 403, 'error': 'Forbidden: Administrator or Manager role required to generate reports'}
        rid = report_id.strip() if _has(report_id) else _new_id()
        existing = reports.get(rid) if isinstance(reports.get(rid), dict) else {}
        report = dict(existing)
        report['id'] = rid
        report['title'] = title.strip() if _has(title) and not _is_generate_token(title) else (existing.get('title') or 'Generated Report')
        report['status'] = 'generated'
        if _has(module_id):
            report['module_id'] = module_id.strip()
        elif 'module_id' in existing:
            report['module_id'] = existing['module_id']
        if _has(actor_role):
            report['actor_role'] = actor_role.strip()
        if _has(config_value):
            report['config_value'] = config_value.strip()
        reports[rid] = report
        _writeback()
        return {'ok': True, 'status': 201, 'report': report}
    if _has(title):
        rid = report_id.strip() if _has(report_id) else _new_id()
        report = {'id': rid, 'title': title.strip(), 'status': status_in.strip() if _has(status_in) else 'draft'}
        if _has(module_id):
            report['module_id'] = module_id.strip()
        if _has(actor_role):
            report['actor_role'] = actor_role.strip()
        if _has(config_value):
            report['config_value'] = config_value.strip()
        reports[rid] = report
        _writeback()
        return {'ok': True, 'status': 201, 'report': report}
    return {'ok': True, 'status': 200, 'reports': list(reports.values())}
# <<< handle
