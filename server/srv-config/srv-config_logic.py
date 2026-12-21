import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string', 'config_key': 'string', 'config_value': 'string', 'enabled': 'boolean', 'module_id': 'string'})
    ctx.outputs({'authorized': 'boolean', 'config_bundle': 'dict', 'defaults_applied': 'boolean'})
    ctx.uses('json')
    ctx.data('config-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    actor_role = inputs.get('actor_role') or ''
    config_key = (inputs.get('config_key') or '').strip() if isinstance(inputs.get('config_key') or '', str) else ''
    config_value = inputs.get('config_value') or ''
    if not isinstance(config_value, str):
        config_value = str(config_value)
    config_value = config_value.strip()
    module_id = (inputs.get('module_id') or '').strip() if isinstance(inputs.get('module_id') or '', str) else ''
    enabled_raw = inputs.get('enabled')
    enabled = enabled_raw if isinstance(enabled_raw, bool) else True
    defaults = {
        'modules': [
            {'id': 'dashboard', 'name': 'Dashboard', 'enabled': True},
            {'id': 'workflows', 'name': 'Workflows', 'enabled': True},
            {'id': 'reports', 'name': 'Reports', 'enabled': True},
            {'id': 'admin', 'name': 'Administration', 'enabled': True},
        ],
        'workflows': [
            {'id': 'approval', 'name': 'Approval Workflow', 'enabled': True},
            {'id': 'onboarding', 'name': 'Onboarding Workflow', 'enabled': True},
        ],
        'language': 'en',
        'theme': {'mode': 'light', 'primary_color': '#1976d2', 'font_size': 'medium'},
        'settings': {},
    }
    stored = {}
    try:
        raw = inputs.get('_assets', {}).get('config-store.json', '') if isinstance(inputs.get('_assets'), dict) else ''
        if isinstance(raw, dict):
            stored = raw
        elif isinstance(raw, str) and raw.strip():
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                stored = parsed
    except Exception:
        stored = {}
    bundle = json.loads(json.dumps(defaults))
    defaults_applied = False
    if not stored:
        defaults_applied = True
    else:
        for key in ('modules', 'workflows', 'language', 'theme', 'settings'):
            if key in stored and stored[key] not in (None, '', [], {}):
                bundle[key] = stored[key]
            else:
                defaults_applied = True
        if isinstance(bundle.get('theme'), dict):
            for tkey, tval in defaults['theme'].items():
                if tkey not in bundle['theme'] or bundle['theme'][tkey] in (None, ''):
                    bundle['theme'][tkey] = tval
                    defaults_applied = True
        else:
            bundle['theme'] = dict(defaults['theme'])
            defaults_applied = True
        if not isinstance(bundle.get('modules'), list) or not bundle.get('modules'):
            bundle['modules'] = json.loads(json.dumps(defaults['modules']))
            defaults_applied = True
        if not isinstance(bundle.get('workflows'), list) or not bundle.get('workflows'):
            bundle['workflows'] = json.loads(json.dumps(defaults['workflows']))
            defaults_applied = True
        if not bundle.get('language'):
            bundle['language'] = 'en'
            defaults_applied = True
    is_save = bool(config_key or module_id)
    if not is_save:
        return {'authorized': True, 'config_bundle': bundle, 'defaults_applied': defaults_applied}
    authorized = (actor_role == 'Administrator')
    if not authorized:
        return {'authorized': False, 'config_bundle': bundle, 'defaults_applied': defaults_applied}
    if module_id:
        found = False
        for section in ('modules', 'workflows'):
            items = bundle.get(section)
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict) and item.get('id') == module_id:
                        item['enabled'] = enabled
                        found = True
        if not found:
            if not isinstance(bundle.get('modules'), list):
                bundle['modules'] = []
            bundle['modules'].append({'id': module_id, 'name': module_id, 'enabled': enabled})
    if config_key:
        valid = False
        if config_key == 'language':
            if config_value.lower() in ('en', 'de', 'fr', 'es', 'it', 'pt', 'nl'):
                bundle['language'] = config_value.lower()
                valid = True
        elif config_key in ('theme_mode', 'theme.mode', 'mode'):
            if config_value.lower() in ('light', 'dark', 'system'):
                if not isinstance(bundle.get('theme'), dict):
                    bundle['theme'] = dict(defaults['theme'])
                bundle['theme']['mode'] = config_value.lower()
                valid = True
        elif config_key in ('primary_color', 'theme.primary_color'):
            v = config_value
            hexdigits = '0123456789abcdefABCDEF'
            if v.startswith('#') and len(v) in (4, 7) and all(c in hexdigits for c in v[1:]):
                if not isinstance(bundle.get('theme'), dict):
                    bundle['theme'] = dict(defaults['theme'])
                bundle['theme']['primary_color'] = v
                valid = True
        elif config_key in ('font_size', 'theme.font_size'):
            if config_value.lower() in ('small', 'medium', 'large'):
                if not isinstance(bundle.get('theme'), dict):
                    bundle['theme'] = dict(defaults['theme'])
                bundle['theme']['font_size'] = config_value.lower()
                valid = True
        elif config_key in ('theme', 'theme_settings'):
            try:
                parsed_theme = json.loads(config_value) if config_value else None
            except Exception:
                parsed_theme = None
            if isinstance(parsed_theme, dict) and parsed_theme:
                if not isinstance(bundle.get('theme'), dict):
                    bundle['theme'] = dict(defaults['theme'])
                for tk, tv in parsed_theme.items():
                    if tk == 'mode' and isinstance(tv, str) and tv.lower() in ('light', 'dark', 'system'):
                        bundle['theme']['mode'] = tv.lower()
                        valid = True
                    elif tk == 'primary_color' and isinstance(tv, str) and tv.startswith('#'):
                        bundle['theme']['primary_color'] = tv
                        valid = True
                    elif tk == 'font_size' and isinstance(tv, str) and tv.lower() in ('small', 'medium', 'large'):
                        bundle['theme']['font_size'] = tv.lower()
                        valid = True
        else:
            valid = False
    return {'authorized': True, 'config_bundle': bundle, 'defaults_applied': defaults_applied}
# <<< handle
