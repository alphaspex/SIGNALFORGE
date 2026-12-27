FEEDS = "db/run_events"
SERVICE = "db/run_events"
ALLOWED_CALLERS = ["operations/dashboard_ops", "operations/export_ops", "operations/import_ops", "operations/reset_ops", "operations/run_event_create_ops", "operations/run_event_list_ops", "operations/search_ops", "operations/task_detail_ops"]
OUTBOUND_BRIDGES = []
ROUTES = []
RULES = [
    {"name": "fk_cascade_from_tasks", "fn": "fk_cascade_from_tasks"},
    {"name": "ops_enforces_limits", "fn": "ops_enforces_limits"},
]

_TYPE_ENUM = ("message", "decision", "tool_result", "error", "status_change")
_SEVERITY_ENUM = ("info", "warning", "error")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_str(value):
    return isinstance(value, str)


def _extract(inputs, transport):
    data = {}
    action = None
    caller = None
    for source in (inputs, transport):
        if not isinstance(source, dict):
            continue
        if action is None:
            for key in ("action", "_action", "operation"):
                if _is_str(source.get(key)):
                    action = source.get(key)
                    break
        if caller is None:
            for key in ("caller", "caller_id", "source", "called_by"):
                if _is_str(source.get(key)):
                    caller = source.get(key)
                    break
        for key in ("inputs", "payload", "data", "params"):
            nested = source.get(key)
            if isinstance(nested, dict):
                for k, v in nested.items():
                    data[k] = v
                if action is None and _is_str(nested.get("action")):
                    action = nested.get("action")
        for k, v in source.items():
            if k not in ("inputs", "payload", "data", "params", "action", "_action", "operation", "caller", "caller_id", "source", "called_by", "route_id", "method", "path"):
                data[k] = v
    if action is None and _is_str(data.get("action")):
        action = data.get("action")
    return action, data, caller


def fk_cascade_from_tasks(inputs, transport):
    try:
        action, data, _caller = _extract(inputs, transport)
        if action in ("create_run_event", "insert_with_id"):
            if "task_id" not in data or data.get("task_id") is None:
                return (False, "task_id is required")
            if not _is_int(data.get("task_id")):
                return (False, "task_id must be int")
        elif action == "list_run_events":
            if "task_id" in data and data.get("task_id") is not None and not _is_int(data.get("task_id")):
                return (False, "task_id must be int")
        elif action is None:
            if "task_id" in data and data.get("task_id") is not None and not _is_int(data.get("task_id")):
                return (False, "task_id must be int")
        return (True, "")
    except Exception as exc:
        return (False, str(exc))


def ops_enforces_limits(inputs, transport):
    try:
        action, data, caller = _extract(inputs, transport)
        if caller is not None and caller not in ALLOWED_CALLERS:
            return (False, "caller not allowed")
        if action is None:
            return (True, "")
        specs = {
            "create_run_event": [
                ("task_id", "int", True, None, None, False),
                ("type", "str", True, _TYPE_ENUM, None, False),
                ("content", "str", True, None, None, True),
                ("severity", "str", False, _SEVERITY_ENUM, None, False),
                ("created_at", "str", True, None, None, True),
            ],
            "get_run_event": [
                ("id", "int", True, None, None, False),
            ],
            "list_run_events": [
                ("task_id", "int", False, None, None, False),
                ("type", "str", False, _TYPE_ENUM, None, False),
                ("severity", "str", False, _SEVERITY_ENUM, None, False),
                ("date_from", "str", False, None, None, False),
                ("date_to", "str", False, None, None, False),
                ("page", "int", True, None, 1, False),
                ("page_size", "int", False, None, 1, False),
            ],
            "list_recent": [
                ("limit", "int", True, None, 1, False),
            ],
            "count_run_events": [],
            "count_since": [
                ("since_iso", "str", True, None, None, True),
            ],
            "search_run_events": [
                ("q", "str", True, None, None, False),
                ("limit", "int", False, None, 1, False),
            ],
            "list_all": [],
            "clear_all": [],
            "insert_with_id": [
                ("id", "int", True, None, None, False),
                ("task_id", "int", True, None, None, False),
                ("type", "str", True, _TYPE_ENUM, None, False),
                ("content", "str", True, None, None, True),
                ("severity", "str", False, _SEVERITY_ENUM, None, False),
                ("created_at", "str", True, None, None, True),
            ],
        }
        if action not in specs:
            return (False, "unknown action: " + str(action))
        for field, kind, required, enum_values, min_value, non_empty in specs[action]:
            present = field in data and data.get(field) is not None
            if required and not present:
                return (False, field + " is required")
            if not present:
                continue
            value = data.get(field)
            if kind == "int":
                if not _is_int(value):
                    return (False, field + " must be int")
                if min_value is not None and value < min_value:
                    return (False, field + " must be >= " + str(min_value))
            else:
                if not _is_str(value):
                    return (False, field + " must be str")
                if non_empty and value.strip() == "":
                    return (False, field + " must be non-empty")
                if enum_values is not None and value not in enum_values:
                    return (False, field + " must be one of " + ",".join(enum_values))
        return (True, "")
    except Exception as exc:
        return (False, str(exc))
