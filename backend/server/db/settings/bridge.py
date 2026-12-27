ALLOWED_CALLERS = ["operations/export_ops", "operations/import_ops", "operations/reset_ops", "operations/settings_ops"]
FEEDS = "db/settings"
OUTBOUND_BRIDGES = []
ROUTES = []
RULES = [
    {"name": "known_keys_theme_density_only_enforced_by_ops"},
    {"name": "defaults_system_comfortable"},
    {"action": "get_all", "fn": "validate_no_inputs"},
    {"action": "get_setting", "fn": "validate_get_setting"},
    {"action": "set_setting", "fn": "validate_set_setting"},
    {"action": "ensure_defaults", "fn": "validate_no_inputs"},
    {"action": "set_many", "fn": "validate_set_many"},
    {"action": "clear_all", "fn": "validate_no_inputs"},
    {"action": "list_all", "fn": "validate_no_inputs"},
]


def validate_no_inputs(inputs, transport):
    if inputs is None:
        return (True, "")
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    return (True, "")


def validate_get_setting(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    if "key" not in inputs:
        return (False, "key is required")
    key = inputs["key"]
    if not isinstance(key, str):
        return (False, "key must be a string")
    if key == "":
        return (False, "key must be non-empty")
    return (True, "")


def validate_set_setting(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    if "key" not in inputs:
        return (False, "key is required")
    key = inputs["key"]
    if not isinstance(key, str):
        return (False, "key must be a string")
    if key == "":
        return (False, "key must be non-empty")
    if "value" not in inputs:
        return (False, "value is required")
    value = inputs["value"]
    if not isinstance(value, str):
        return (False, "value must be a string")
    return (True, "")


def validate_set_many(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    if "settings" not in inputs:
        return (False, "settings is required")
    settings = inputs["settings"]
    if not isinstance(settings, dict):
        return (False, "settings must be a dict")
    for k, v in settings.items():
        if not isinstance(k, str):
            return (False, "settings keys must be strings")
        if k == "":
            return (False, "settings keys must be non-empty")
        if not isinstance(v, str):
            return (False, "settings values must be strings")
    return (True, "")
