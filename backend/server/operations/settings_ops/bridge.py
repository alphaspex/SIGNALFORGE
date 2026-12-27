"""Operations bridge for settings_ops.

Delegates every action to the sibling logic.handle unchanged so the
logic-layer passcode contract (AGENT_PASSCODE env, X-Agent-Passcode
header, 401 before DB) remains the single source of truth.
"""

try:
    from . import logic
except Exception:  # pragma: no cover - direct script execution fallback
    import logic


ROUTES = [
    {
        "route_id": "settings_ops.get_settings",
        "method": "GET",
        "path": "/api/settings",
        "action": "get_settings",
        "auth": "passcode",
        "inputs": {},
    },
    {
        "route_id": "settings_ops.update_settings",
        "method": "PUT",
        "path": "/api/settings",
        "action": "update_settings",
        "auth": "passcode",
        "inputs": {"theme": "string?", "density": "string?"},
    },
]

OUTBOUND_BRIDGES = [{'target': 'db/settings', 'actions': ['ensure_defaults', 'get_all', 'set_setting', 'set_many']}]

ALLOWED_CALLERS = ["frontend"]

RULES = [
    {"action": "get_settings", "rule": "passcode_required_if_env_set", "fn": "passcode_required_if_env_set"},
    {"action": "get_settings", "rule": "no_inputs", "fn": "no_inputs"},
    {"action": "update_settings", "rule": "passcode_required_if_env_set", "fn": "passcode_required_if_env_set"},
    {"action": "update_settings", "rule": "reject_unknown_keys", "fn": "reject_unknown_keys"},
    {"action": "update_settings", "rule": "require_at_least_one_of_theme_density", "fn": "require_at_least_one_of_theme_density"},
    {"action": "update_settings", "rule": "theme_in_light_dark_system", "fn": "theme_in_light_dark_system"},
    {"action": "update_settings", "rule": "density_in_comfortable_compact", "fn": "density_in_comfortable_compact"},
    {"action": "update_settings", "rule": "reject_non_string_values", "fn": "reject_non_string_values"},
]


def _as_dict(inputs):
    return inputs if isinstance(inputs, dict) else {}


def passcode_required_if_env_set(inputs, transport):
    # Pass-through only: logic.handle enforces AGENT_PASSCODE /
    # X-Agent-Passcode (case-insensitive) and returns 401 before DB.
    # Bridge must not read env vars or mutate transport/headers.
    return (True, "")


def no_inputs(inputs, transport):
    if _as_dict(inputs):
        return (False, "no_inputs")
    return (True, "")


def reject_unknown_keys(inputs, transport):
    allowed = {"theme", "density"}
    if set(_as_dict(inputs).keys()) - allowed:
        return (False, "unknown_keys")
    return (True, "")


def require_at_least_one_of_theme_density(inputs, transport):
    data = _as_dict(inputs)
    if data.get("theme") is None and data.get("density") is None:
        return (False, "require_at_least_one_of_theme_density")
    return (True, "")


def theme_in_light_dark_system(inputs, transport):
    value = _as_dict(inputs).get("theme")
    if value is not None and value not in ("light", "dark", "system"):
        return (False, "theme_in_light_dark_system")
    return (True, "")


def density_in_comfortable_compact(inputs, transport):
    value = _as_dict(inputs).get("density")
    if value is not None and value not in ("comfortable", "compact"):
        return (False, "density_in_comfortable_compact")
    return (True, "")


def reject_non_string_values(inputs, transport):
    data = _as_dict(inputs)
    for key in ("theme", "density"):
        if key in data and data[key] is not None and not isinstance(data[key], str):
            return (False, "reject_non_string_values")
    return (True, "")


def handle(action, inputs=None, transport=None, *args, **kwargs):
    """Delegate to logic.handle with the same action name.

    Transport and headers are passed through unchanged so the logic
    auth contract applies exactly as implemented in logic.py.
    """
    if isinstance(action, dict) and not isinstance(inputs, dict):
        # Tolerate handle(inputs, transport) calling conventions.
        transport = inputs if transport is None else transport
        inputs = action
        action = kwargs.pop("action", None)
    if inputs is None:
        inputs = kwargs.pop("inputs", {})
    if transport is None:
        transport = kwargs.pop("transport", None)
    if args and transport is None:
        transport = args[0]
    return logic.handle(action, inputs, transport)


declarations = {
    "feeds": "operations/settings_ops",
    "routes": ROUTES,
    "outbound_bridges": OUTBOUND_BRIDGES,
    "allowed_callers": ALLOWED_CALLERS,
    "rules": RULES,
    "inputs": {"theme": "string?", "density": "string?"},
    "outputs": {
        "status_code": "int",
        "theme": "string?",
        "density": "string?",
        "error": "string?",
    },
    "actions": {
        "get_settings": {
            "inputs": {},
            "outputs": {
                "status_code": "int",
                "theme": "string?",
                "density": "string?",
                "error": "string?",
            },
        },
        "update_settings": {
            "inputs": {"theme": "string?", "density": "string?"},
            "outputs": {
                "status_code": "int",
                "theme": "string?",
                "density": "string?",
                "error": "string?",
            },
        },
    },
}

DECLARATIONS = declarations

__all__ = [
    "ROUTES",
    "OUTBOUND_BRIDGES",
    "ALLOWED_CALLERS",
    "RULES",
    "handle",
    "declarations",
    "DECLARATIONS",
]
