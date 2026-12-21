# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/api/config/:module_id', 'GET', 'config-get')
    ctx.route('/api/config/:module_id', 'PUT', 'config-save')
    ctx.feeds('srv-config')
    ctx.validate({'route_id': 'config-get', 'kind': 'transport', 'mapping': {'module_id': 'param.module_id', 'config_key': 'query.key'}, 'defaults': {'defaults_applied': True}, 'on_missing_module_id': 'return_defaults_bundle', 'on_unknown_module_id': 'return_defaults_bundle_no_leak', 'response': ['config_bundle', 'defaults_applied']})
    ctx.validate({'route_id': 'config-save', 'kind': 'auth+schema', 'require_role': 'Administrator', 'mapping': {'module_id': 'param.module_id', 'config_key': 'body.config_key', 'config_value': 'body.config_value', 'enabled': 'body.enabled', 'actor_role': 'body.actor_role'}, 'required': ['module_id', 'config_key', 'config_value', 'actor_role'], 'types': {'enabled': 'boolean?'}, 'allowlist_config_key': ['modules', 'workflows', 'language', 'theme', 'module.*', 'workflow.*'], 'on_unauthorized': {'authorized': False, 'reject': True}, 'response': ['authorized', 'config_bundle', 'defaults_applied']})
# <<< declare_bridge
