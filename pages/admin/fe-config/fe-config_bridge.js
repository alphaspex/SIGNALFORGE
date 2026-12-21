// >>> wire
function wire(ctx) { return (
(ctx) => { ctx.endpoint('getConfig', '/api/config/:module_id', {module_id: 'string', actor_role: 'string', config_key: 'string', config_value: 'string', enabled: 'boolean'}, 'config-get', {method: 'GET'}); ctx.endpoint('saveConfig', '/api/config/:module_id', {module_id: 'string', config_key: 'string', config_value: 'string', enabled: 'boolean', actor_role: 'string'}, 'config-save', {method: 'PUT'}); ctx.declareFlow('loadConfig', ['CONFIG_LOAD', 'getConfig', 'setEntries', 'setModules', 'setDefaultsNotice'], 'Load config for selected module via config-get'); ctx.declareFlow('saveConfigFlow', ['CONFIG_SAVE_REQUEST', 'saveConfig', 'setSaveStatus'], 'Save edited config via config-save, administrator-only enforced by backend'); }
)(ctx); }
// <<< wire
