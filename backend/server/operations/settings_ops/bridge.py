"""Operations bridge for settings_ops.

Delegates every action to the sibling logic.handle unchanged so the
logic-layer passcode contract (AGENT_PASSCODE env, X-Agent-Passcode
header, 401 before DB) remains the single source of truth.
"""

import os
import importlib.util

_logic_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logic.py")
_logic_spec = importlib.util.spec_from_file_location("logic", _logic_path)
logic = importlib.util.module_from_spec(_logic_spec)
_logic_spec.loader.exec_module(logic)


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

OUTBOUND_BRIDGES = ["db/settings"]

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
    return (True, "")


def no_inputs(inputs, transport):
    if _as_dict(inputs):
        return (False, "no_inputs")
    return (True, "")


def reject_unknown_keys(inputs, transport):
    allowed = {"theme", "density"}
    if set(_as_dict(inputs).keys()) - allowed:
        return (False, "reject_unknown_keys")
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
    if isinstance(action, dict) and not isinstance(inputs, dict):
        inputs_dict = action
        if transport is None:
            transport = inputs
        if args and transport is None:
            transport = args[0]
        if transport is None:
            transport = kwargs.pop("transport", None)
        action_name = kwargs.pop("action", None) or (transport.get("action") if isinstance(transport, dict) else getattr(transport, "action", None)) or inputs_dict.get("action")
    else:
        action_name = action
        inputs_dict = inputs if isinstance(inputs, dict) else (kwargs.pop("inputs", {}) or {})
        if transport is None:
            transport = kwargs.pop("transport", None)
        if args and transport is None:
            transport = args[0]
    if transport is None:
        transport = {}
    if isinstance(transport, dict):
        transport = dict(transport)
    call_inputs = dict(inputs_dict) if isinstance(inputs_dict, dict) else {}
    if action_name and "action" not in call_inputs:
        call_inputs["action"] = action_name
    if isinstance(transport, dict) and action_name:
        transport["action"] = action_name
    return logic.handle(call_inputs, transport)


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
