"""ServerEngine — TitanKron V0.9 Python backend runtime + request verifier + static /assets/<id>.

Stdlib only. Transport-agnostic. Uses core.py. Zero regex.
Routes backend logs into ephemeral `latest_test_logs.json` (and optional live platform log stream).

V0.9 design (zero class-as-agent):
- Boots directly from server_graph.json (or unified routes.json / backend-only server_routes.json in standalone export).
- Loads unified backend services from:
    - server/db/<name>/logic.py         (and bridge.py)
    - server/operations/<name>/logic.py (and bridge.py)
- Both `db` and `operations` share the exact same Python format (`def handle(inputs, transport):` or `async def handle`)
  and bridge declaration model (Declaration Over Enforcement).
- Services invoke other services via `transport["call_service"]("<kind>/<name>", action, payload)`
  or `transport["call_db"]("<name>", action, payload)`, validated & logged by ServerEngine.
"""

import asyncio
import concurrent.futures
import copy
import csv
import datetime
import decimal
import importlib.util
import inspect
import io
import json
import mimetypes
import os
import traceback
import uuid

try:
    try:
        from server_framework import core
    except ImportError:
        import core
except ImportError as exc:
    raise RuntimeError(
        "Cannot load ServerEngine: server_framework/core.py is missing. Load core.py first."
    ) from exc
if not getattr(core, "CORE_LOADED", False):
    raise RuntimeError(
        "Cannot load ServerEngine: server_framework/core.py has not finished loading."
    )

TEXT_ASSET_TYPES = frozenset(("json", "csv", "txt"))


def _json_safe(value):
    """Recursively convert common Python/DB types into JSON-serializable values."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat()
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).decode("utf-8", errors="replace")
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_json_safe(v) for v in value]
    return str(value)


def _check_type(value, expected_type):
    return core.check_contract_type(value, expected_type)


def _validate_dict_against_schema(data, schema, label):
    if not isinstance(schema, dict) or len(schema) == 0:
        if not isinstance(data, dict):
            return f"{label} must be a dict, got {type(data).__name__}."
        if label == "inputs" and "_assets" in data:
            return "Client payload must never include reserved key '_assets'."
        return None
    if not isinstance(data, dict):
        return f"{label} must be a dict, got {type(data).__name__}."
    if label == "inputs" and "_assets" in data:
        return "Client payload must never include reserved key '_assets'."
    required_keys = {k for k, t in schema.items() if not core.is_optional_type_spec(t)}
    actual_keys = set(data.keys())
    missing = sorted(required_keys - actual_keys)
    if missing:
        return f"{label} missing required keys (missing={missing})."
    for key, expected_type in schema.items():
        if key not in data:
            continue
        val = data[key]
        if not _check_type(val, expected_type):
            return (
                f"{label}['{key}'] failed type check: expected {expected_type}, "
                f"got {type(val).__name__}."
            )
    return None


def _accepts_transport_arg(handle_fn):
    try:
        sig = inspect.signature(handle_fn)
    except (TypeError, ValueError):
        return False
    positional = 0
    for param in sig.parameters.values():
        if param.kind == inspect.Parameter.VAR_POSITIONAL:
            return True
        if param.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD):
            positional += 1
    return positional >= 2


def _run_awaitable_sync(coro):
    try:
        asyncio.get_running_loop()
        in_loop = True
    except RuntimeError:
        in_loop = False
    if not in_loop:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _call_validator_fn(fn, inputs, transport=None):
    try:
        sig = inspect.signature(fn)
        argc = sum(
            1 for p in sig.parameters.values()
            if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        )
    except (TypeError, ValueError):
        argc = 1
    res = fn(copy.deepcopy(inputs), copy.deepcopy(transport or {})) if argc >= 2 else fn(copy.deepcopy(inputs))
    if isinstance(res, tuple) and len(res) == 2:
        ok, reason = res
        return bool(ok), (None if ok else str(reason))
    if isinstance(res, bool):
        return res, (None if res else "Bridge validation rule returned False.")
    return False, f"Bridge validation callable returned invalid result: {res!r}."


def _call_safety_guard(fn, inputs, transport=None):
    """Invoke optional safety.py `guard(inputs, transport)` returning (ok, reason, status_code)."""
    try:
        sig = inspect.signature(fn)
        argc = sum(
            1 for p in sig.parameters.values()
            if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        )
    except (TypeError, ValueError):
        argc = 1
    res = fn(copy.deepcopy(inputs), copy.deepcopy(transport or {})) if argc >= 2 else fn(copy.deepcopy(inputs))
    if isinstance(res, tuple):
        if len(res) == 3:
            ok, reason, status = res
            st = status if (isinstance(status, int) and not isinstance(status, bool) and 400 <= status < 600) else 403
            return bool(ok), (None if ok else str(reason or "Blocked by safety guard.")), st
        if len(res) == 2:
            ok, reason = res
            return bool(ok), (None if ok else str(reason or "Blocked by safety guard.")), 403
    if isinstance(res, bool):
        return res, (None if res else "Blocked by safety guard."), 403
    return False, f"Safety guard returned invalid result: {res!r}.", 500


def _coerce_path_param(raw_val, type_spec):
    """Coerce a string URL path parameter to int/float when declared in route inputs schema (zero regex)."""
    if not isinstance(raw_val, str) or not isinstance(type_spec, str):
        return raw_val
    spec = type_spec.strip()
    if spec.endswith("?"):
        spec = spec[:-1].strip()
    parts = [p.strip().lower() for p in spec.split("|") if p.strip()]
    if not parts:
        return raw_val
    s = raw_val.strip()
    if "int" in parts:
        digits = s[1:] if s.startswith(("-", "+")) else s
        if digits.isdigit():
            try:
                return int(s)
            except ValueError:
                pass
    if "float" in parts or "number" in parts:
        try:
            fval = float(s)
            if fval == fval and fval not in (float("inf"), float("-inf")):
                return fval
        except ValueError:
            pass
    if "bool" in parts or "boolean" in parts:
        low = s.lower()
        if low in ("true", "1", "yes"):
            return True
        if low in ("false", "0", "no"):
            return False
    return raw_val


def _rule_status(rule, default=422):
    if isinstance(rule, dict):
        st = rule.get("status")
        if isinstance(st, int) and not isinstance(st, bool) and 400 <= st < 600:
            return st
    return default


def _apply_rule(rule, inputs, transport=None, in_schema=None):
    """Apply a bridge validation rule (callable or declarative dict, zero regex)."""
    if callable(rule):
        return _call_validator_fn(rule, inputs, transport)

    if isinstance(rule, dict):
        t_dict = transport if isinstance(transport, dict) else {}
        current_route_id = str(t_dict.get("route_id") or "").strip()
        current_action = str(t_dict.get("action") or "").strip()

        rule_route_id = rule.get("route_id")
        if rule_route_id is not None and str(rule_route_id).strip():
            if str(rule_route_id).strip() != current_route_id:
                return True, None
        rule_route_ids = rule.get("route_ids")
        if isinstance(rule_route_ids, (list, tuple, set)) and rule_route_ids:
            allowed_rids = {str(r).strip() for r in rule_route_ids if str(r).strip()}
            if allowed_rids and current_route_id not in allowed_rids:
                return True, None

        rule_action = rule.get("action")
        if rule_action is not None and str(rule_action).strip():
            if str(rule_action).strip() != current_action:
                return True, None
        rule_actions = rule.get("actions")
        if isinstance(rule_actions, (list, tuple, set)) and rule_actions:
            allowed_acts = {str(a).strip() for a in rule_actions if str(a).strip()}
            if allowed_acts and current_action not in allowed_acts:
                return True, None

        bound_fn = rule.get("_fn") if callable(rule.get("_fn")) else (rule.get("fn") if callable(rule.get("fn")) else None)
        if bound_fn is not None:
            return _call_validator_fn(bound_fn, inputs, transport)

        field = rule.get("field")
        is_optional_field = (
            field is not None
            and isinstance(in_schema, dict)
            and field in in_schema
            and core.is_optional_type_spec(in_schema.get(field))
        )
        if field is not None and field not in inputs:
            if is_optional_field and rule.get("not_empty") is not True:
                return True, None
            return False, f"Validation rule failed: missing field '{field}'."
        val = inputs.get(field) if field is not None else inputs
        if val is None and is_optional_field and rule.get("not_empty") is not True:
            return True, None
        if rule.get("not_empty") is True:
            if val is None or val == "" or val == [] or val == {}:
                return False, f"Validation rule failed: '{field}' must not be empty."
        if "min" in rule and isinstance(val, (int, float)) and not isinstance(val, bool):
            if val < rule["min"]:
                return False, f"Validation rule failed: '{field}' ({val}) < min ({rule['min']})."
        if "max" in rule and isinstance(val, (int, float)) and not isinstance(val, bool):
            if val > rule["max"]:
                return False, f"Validation rule failed: '{field}' ({val}) > max ({rule['max']})."
        if "min_length" in rule and hasattr(val, "__len__"):
            if len(val) < rule["min_length"]:
                return False, f"Validation rule failed: len('{field}') < {rule['min_length']}."
        if "max_length" in rule and hasattr(val, "__len__"):
            if len(val) > rule["max_length"]:
                return False, f"Validation rule failed: len('{field}') > {rule['max_length']}."
        if "one_of" in rule and isinstance(rule["one_of"], list):
            if val not in rule["one_of"]:
                return False, f"Validation rule failed: '{field}' must be one of {rule['one_of']}."
        return True, None

    return False, f"Unsupported validation rule object: {rule!r}."


def _load_python_module(file_path, tag):
    module_name = f"_titankron_runtime_{tag}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not create module spec for '{file_path}'.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ServerEngine:
    def __init__(self, project_root):
        if not project_root:
            raise ValueError("ServerEngine requires a project_root path.")
        self.project_root = os.path.abspath(project_root)
        self.routes = {}        # (normalized_path, METHOD) -> route descriptor
        self.services = {}      # "db/<table>" | "operations/<name>" -> service info
        self.boot_errors = []

    def _log(self, entry):
        core.append_log_entry(
            self.project_root,
            core.LOGS_SERVER_BRIDGE_DIR,
            core.SERVER_BRIDGE_LOG_INDEX,
            entry,
        )

    def _read_manifest(self):
        sg_path = core.project_path(self.project_root, core.SERVER_GRAPH)
        if os.path.isfile(sg_path):
            return core.read_json(sg_path, default={}) or {}
        sr_path = core.project_path(self.project_root, core.SERVER_ROUTES)
        if os.path.isfile(sr_path):
            return core.read_json(sr_path, default={}) or {}
        return {}

    def _resolve_rules(self, raw_rules, bridge_mod, svc_key):
        resolved = []
        for rule in raw_rules or []:
            if isinstance(rule, dict) and isinstance(rule.get("fn"), str) and rule["fn"].strip():
                fn_name = rule["fn"].strip()
                fn = getattr(bridge_mod, fn_name, None) if bridge_mod is not None else None
                if not callable(fn):
                    raise RuntimeError(
                        f"Service '{svc_key}' references validator function '{fn_name}', "
                        f"which is not defined in bridge.py/safety.py."
                    )
                wrapped = dict(rule)
                wrapped["_fn"] = fn
                resolved.append(wrapped)
            elif isinstance(rule, dict):
                resolved.append(dict(rule))
            elif callable(rule):
                resolved.append(rule)
        return resolved

    def boot(self):
        """Boot services from server_graph.json (server/db/* and server/operations/*)."""
        self.routes = {}
        self.services = {}
        self.boot_errors = []

        manifest = self._read_manifest()
        if not isinstance(manifest, dict):
            return self.routes

        # Pass 1: Load all db and operations logic.py modules.
        for svc_key in sorted(manifest.keys()):
            rec = manifest.get(svc_key)
            if not isinstance(rec, dict):
                continue
            kind = str(rec.get("kind") or (svc_key.split("/", 1)[0] if "/" in svc_key else "operations")).strip()
            name = str(rec.get("name") or (svc_key.split("/", 1)[1] if "/" in svc_key else svc_key)).strip()
            svc_dir_rel = rec.get("dir") or f"server/{kind}/{name}"
            logic_path = core.project_path(self.project_root, svc_dir_rel, "logic.py")
            if not os.path.isfile(logic_path):
                continue
            try:
                mod = _load_python_module(logic_path, f"{kind}_{name}_logic")
                handle_fn = getattr(mod, "handle", None)
                if not callable(handle_fn):
                    raise RuntimeError(f"'{svc_dir_rel}/logic.py' must define callable `handle`.")
                logic_spec = rec.get("logic") if isinstance(rec.get("logic"), dict) else {}
                bridge_path = core.project_path(self.project_root, svc_dir_rel, "bridge.py")
                if not os.path.isfile(bridge_path):
                    raise RuntimeError(
                        f"Service '{svc_key}' is missing required '{svc_dir_rel}/bridge.py' on disk. "
                        f"Every logic.py requires a bridge.py."
                    )
                bridge_mod = _load_python_module(bridge_path, f"{kind}_{name}_bridge")
                bridge_spec = rec.get("bridge") if isinstance(rec.get("bridge"), dict) else {}

                raw_rules = getattr(bridge_mod, "RULES", None)
                if not isinstance(raw_rules, list):
                    raw_rules = bridge_spec.get("rules") or []
                raw_allowed = getattr(bridge_mod, "ALLOWED_CALLERS", None)
                if not isinstance(raw_allowed, list):
                    raw_allowed = bridge_spec.get("allowed_callers") or []
                raw_outbound = getattr(bridge_mod, "OUTBOUND_BRIDGES", None)
                if not isinstance(raw_outbound, list):
                    raw_outbound = bridge_spec.get("outbound_bridges") or []
                raw_routes = getattr(bridge_mod, "ROUTES", None)
                if not isinstance(raw_routes, list):
                    raw_routes = bridge_spec.get("routes") or []

                svc_rules = self._resolve_rules(raw_rules, bridge_mod, svc_key)

                # Optional safety.py firewall (pure opt-in: skipped silently when absent).
                safety_guard = None
                safety_path = core.project_path(self.project_root, svc_dir_rel, "safety.py")
                if os.path.isfile(safety_path):
                    safety_mod = _load_python_module(safety_path, f"{kind}_{name}_safety")
                    raw_safety_rules = getattr(safety_mod, "RULES", None)
                    if isinstance(raw_safety_rules, list) and raw_safety_rules:
                        svc_rules = self._resolve_rules(raw_safety_rules, safety_mod, svc_key) + svc_rules
                    guard_fn = getattr(safety_mod, "guard", None)
                    if callable(guard_fn):
                        safety_guard = guard_fn

                self.services[svc_key] = {
                    "key": svc_key,
                    "kind": kind,
                    "name": name,
                    "dir": svc_dir_rel,
                    "handle": handle_fn,
                    "bridge_mod": bridge_mod,
                    "safety_guard": safety_guard,
                    "inputs": logic_spec.get("inputs") if isinstance(logic_spec.get("inputs"), dict) else {},
                    "outputs": logic_spec.get("outputs") if isinstance(logic_spec.get("outputs"), dict) else {},
                    "actions": logic_spec.get("actions") if isinstance(logic_spec.get("actions"), dict) else {},
                    "data": list(logic_spec.get("data") or []),
                    "db_calls": list(logic_spec.get("db_calls") or []),
                    "rules": svc_rules,
                    "raw_routes": list(raw_routes),
                    "allowed_callers": [str(c).strip() for c in raw_allowed if str(c).strip()],
                    "outbound_bridges": [str(t).strip() for t in raw_outbound if str(t).strip()],
                }
            except Exception as exc:
                msg = f"Failed to load service '{svc_key}': {exc}"
                self.boot_errors.append(msg)
                self._log({"event": "boot_error", "component": svc_key, "stage": "logic", "error": msg})

        # Pass 2: Register HTTP routes strictly from loaded bridge.py modules.
        for svc_key in sorted(manifest.keys()):
            rec = manifest.get(svc_key)
            if not isinstance(rec, dict):
                continue
            svc_entry = self.services.get(svc_key)
            if svc_entry is None:
                continue
            bridge_spec = rec.get("bridge") if isinstance(rec.get("bridge"), dict) else {}
            raw_routes = svc_entry.get("raw_routes") or []
            if not raw_routes:
                continue
            feeds_key = svc_key
            target_svc = self.services.get(feeds_key)
            if target_svc is None:
                msg = f"Bridge '{svc_key}' feeds '{feeds_key}', which is not loaded."
                self.boot_errors.append(msg)
                self._log({"event": "boot_error", "component": svc_key, "stage": "bridge", "error": msg})
                continue
            bridge_mod = svc_entry.get("bridge_mod") or target_svc.get("bridge_mod")
            try:
                base_rules = list(svc_entry.get("rules") or [])
                is_multi_action = bool(target_svc["actions"])
                for rt in raw_routes:
                    if not isinstance(rt, dict):
                        continue
                    norm_path = core.normalize_url_path(rt.get("path"))
                    method = str(rt.get("method") or "POST").strip().upper()
                    route_id = str(rt.get("route_id") or "").strip()
                    if not norm_path or not route_id:
                        continue
                    action_name = rt.get("action")
                    action_spec = (target_svc["actions"].get(action_name) if action_name else None) or {}
                    rt_inputs = action_spec.get("inputs") if isinstance(action_spec.get("inputs"), dict) else target_svc["inputs"]
                    rt_outputs = action_spec.get("outputs") if isinstance(action_spec.get("outputs"), dict) else target_svc["outputs"]
                    rt_own_rules = self._resolve_rules(rt.get("rules") or [], bridge_mod, svc_key)
                    self.routes[(norm_path, method)] = {
                        "component": svc_key,
                        "logic_component": feeds_key,
                        "route_id": route_id,
                        "path": norm_path,
                        "method": method,
                        "action": action_name,
                        "auth": str(rt.get("auth") or "public").strip(),
                        "handle": target_svc["handle"],
                        "inputs": rt_inputs,
                        "outputs": rt_outputs,
                        "base_rules": base_rules,
                        "route_rules": rt_own_rules,
                        "rules": base_rules + rt_own_rules,
                        "safety_guard": target_svc.get("safety_guard"),
                        "is_multi_action": is_multi_action,
                        "data": list(target_svc["data"]),
                    }
            except Exception as exc:
                msg = f"Failed to register bridge routes for '{svc_key}': {exc}"
                self.boot_errors.append(msg)
                self._log({"event": "boot_error", "component": svc_key, "stage": "bridge", "error": msg})

        return self.routes

    def _rule_applicable_to_action(self, rule, in_schema, call_inputs, is_multi_action):
        """Skip service-level declarative field rules when a multi-action service calls an action without that field."""
        if not is_multi_action or not isinstance(rule, dict):
            return True
        field = rule.get("field")
        if field is None:
            return True
        if field in call_inputs:
            return True
        if isinstance(in_schema, dict) and field not in in_schema:
            return False
        return True

    def _normalize_service_key(self, raw_key, default_kind=None):
        """Normalize a backend service key so 'db/users', 'users', and accidental 'db/db/users' all resolve cleanly."""
        key = str(raw_key or "").strip().strip("/")
        if not key:
            return ""
        while key.startswith("db/db/"):
            key = "db/" + key[len("db/db/"):]
        while key.startswith("operations/operations/"):
            key = "operations/" + key[len("operations/operations/"):]
        if key in self.services:
            return key
        if "/" not in key:
            if default_kind:
                cand = f"{default_kind}/{key}"
                if cand in self.services:
                    return cand
            for kind in ("db", "operations"):
                cand = f"{kind}/{key}"
                if cand in self.services:
                    return cand
            if default_kind:
                return f"{default_kind}/{key}"
        return key

    def call_service(self, caller_key, target_key, action=None, payload=None):
        """Unified internal bridge-to-bridge validated call (caller bridge.py -> target bridge.py -> target logic.py)."""
        resolved_target = self._normalize_service_key(target_key)
        caller = self.services.get(caller_key)
        target = self.services.get(resolved_target)
        if target is None:
            err = f"Internal service '{resolved_target or target_key}' is not loaded."
            self._log({"event": "internal_call_error", "caller": caller_key, "target": resolved_target or target_key, "error": err})
            raise RuntimeError(err)

        # Enforce caller bridge OUTBOUND_BRIDGES (identical rule for db and operations).
        if caller is not None and caller_key != resolved_target:
            short_target = resolved_target.split("/", 1)[1] if "/" in resolved_target else resolved_target
            outbound = caller.get("outbound_bridges") or []
            norm_outbound = {self._normalize_service_key(x) for x in outbound} | set(outbound)
            if resolved_target not in norm_outbound and short_target not in norm_outbound and "*" not in norm_outbound:
                err = (
                    f"Bridge '{caller_key}' does not allow outbound route to '{resolved_target}'. "
                    f"Declare '{resolved_target}' in OUTBOUND_BRIDGES inside {caller['dir']}/bridge.py."
                )
                self._log({"event": "internal_call_blocked", "caller": caller_key, "target": resolved_target, "reason": err})
                raise PermissionError(err)

        # Enforce target bridge ALLOWED_CALLERS (identical rule for db and operations).
        allowed = target.get("allowed_callers") or []
        if allowed and caller_key not in allowed and "*" not in allowed and "all" not in allowed:
            err = f"Caller '{caller_key}' is not in allowed_callers for '{resolved_target}'."
            self._log({"event": "internal_call_blocked", "caller": caller_key, "target": resolved_target, "reason": err})
            raise PermissionError(err)

        call_inputs = copy.deepcopy(payload) if isinstance(payload, dict) else {}

        action_spec = (target["actions"].get(action) if action else None) or {}
        in_schema = action_spec.get("inputs") if isinstance(action_spec.get("inputs"), dict) else target["inputs"]
        out_schema = action_spec.get("outputs") if isinstance(action_spec.get("outputs"), dict) else target["outputs"]

        if action:
            call_inputs.setdefault("action", action)

        in_err = _validate_dict_against_schema(call_inputs, in_schema, "inputs")
        if in_err:
            self._log({"event": "internal_input_invalid", "caller": caller_key, "target": resolved_target, "action": action, "reason": in_err})
            raise ValueError(f"Invalid inputs calling '{resolved_target}' ({action}): {in_err}")

        sub_transport = {
            "internal": True,
            "caller": caller_key,
            "service": resolved_target,
            "action": action,
            "call_db": lambda table, act=None, data=None: self.call_service(
                resolved_target, self._normalize_service_key(table, default_kind="db"), action=act, payload=data
            ),
            "call_service": lambda key, act=None, data=None: self.call_service(
                resolved_target, self._normalize_service_key(key), action=act, payload=data
            ),
        }

        safety_guard = target.get("safety_guard")
        if callable(safety_guard):
            s_ok, s_reason, s_status = _call_safety_guard(safety_guard, call_inputs, sub_transport)
            if not s_ok:
                self._log({"event": "internal_safety_rejected", "caller": caller_key, "target": resolved_target, "status": s_status, "reason": s_reason})
                if s_status in (401, 403, 429):
                    raise PermissionError(f"Safety guard rejected calling '{resolved_target}': {s_reason}")
                raise ValueError(f"Safety guard rejected calling '{resolved_target}': {s_reason}")

        is_multi_action = bool(target["actions"])
        for rule in target["rules"]:
            if not self._rule_applicable_to_action(rule, in_schema, call_inputs, is_multi_action):
                continue
            ok, reason = _apply_rule(rule, call_inputs, sub_transport, in_schema=in_schema)
            if not ok:
                self._log({"event": "internal_rule_rejected", "caller": caller_key, "target": resolved_target, "reason": reason})
                raise ValueError(f"Validation rejected calling '{resolved_target}': {reason}")

        injected_assets, asset_err = self._resolve_data_assets(target.get("data") or [])
        if asset_err:
            self._log({"event": "internal_asset_failed", "caller": caller_key, "target": resolved_target, "reason": asset_err})
            raise RuntimeError(f"Asset injection failed calling '{resolved_target}': {asset_err}")
        if target.get("data"):
            call_inputs["_assets"] = injected_assets

        handle_fn = target["handle"]
        result = handle_fn(call_inputs, sub_transport) if _accepts_transport_arg(handle_fn) else handle_fn(call_inputs)
        if inspect.isawaitable(result):
            result = _run_awaitable_sync(result)

        if not isinstance(result, dict):
            out_err = f"outputs must be a dict, got {type(result).__name__}."
            self._log({"event": "internal_output_invalid", "caller": caller_key, "target": resolved_target, "action": action, "reason": out_err})
            raise RuntimeError(f"Output contract mismatch in '{resolved_target}' ({action}): {out_err}")

        safe_result = _json_safe(result)
        self._log({"event": "internal_call_ok", "caller": caller_key, "target": resolved_target, "action": action})
        return safe_result

    def execute_internal_service(self, target_key, action=None, payload=None, bypass_auth=True, transport=None, extra_rules=None):
        """Fill-Ready Test Driver internal execution for any backend service (db/* or operations/*)."""
        resolved_target = self._normalize_service_key(target_key)
        target = self.services.get(resolved_target)
        if target is None:
            err = f"Internal service '{resolved_target or target_key}' is not loaded."
            self._log({"event": "driver_internal_not_found", "target": resolved_target or target_key, "error": err})
            return {"status": 404, "ok": False, "error": err}

        call_inputs = copy.deepcopy(payload) if isinstance(payload, dict) else {}
        action_spec = (target["actions"].get(action) if action else None) or {}
        in_schema = action_spec.get("inputs") if isinstance(action_spec.get("inputs"), dict) else target["inputs"]
        out_schema = action_spec.get("outputs") if isinstance(action_spec.get("outputs"), dict) else target["outputs"]

        if action:
            call_inputs.setdefault("action", action)

        in_err = _validate_dict_against_schema(call_inputs, in_schema, "inputs")
        if in_err:
            self._log({"event": "driver_input_invalid", "target": resolved_target, "action": action, "reason": in_err})
            return {"status": 400, "ok": False, "error": in_err}

        sub_transport = copy.deepcopy(transport) if isinstance(transport, dict) else {}
        sub_transport.update({
            "internal": True,
            "test_driver": True,
            "bypass_auth": bool(bypass_auth),
            "caller": "__test_driver__",
            "service": resolved_target,
            "action": action,
            "call_db": lambda table, act=None, data=None: self.call_service(
                resolved_target, self._normalize_service_key(table, default_kind="db"), action=act, payload=data
            ),
            "call_service": lambda key, act=None, data=None: self.call_service(
                resolved_target, self._normalize_service_key(key), action=act, payload=data
            ),
        })
        sub_transport.setdefault("headers", {})
        sub_transport.setdefault("cookies", {})
        sub_transport.setdefault("query", {})
        sub_transport.setdefault("params", {})
        sub_transport.setdefault("raw_body", b"")

        is_multi_action = bool(target["actions"])
        if not bypass_auth:
            safety_guard = target.get("safety_guard")
            if callable(safety_guard):
                try:
                    s_ok, s_reason, s_status = _call_safety_guard(safety_guard, call_inputs, sub_transport)
                except Exception as exc:
                    self._log({"event": "driver_safety_crash", "target": resolved_target, "action": action, "error": str(exc)})
                    return {"status": 500, "ok": False, "error": f"Safety guard crashed: {exc}"}
                if not s_ok:
                    self._log({"event": "driver_safety_rejected", "target": resolved_target, "action": action, "status": s_status, "reason": s_reason})
                    return {"status": s_status, "ok": False, "error": s_reason}
            for rule in target["rules"]:
                if not self._rule_applicable_to_action(rule, in_schema, call_inputs, is_multi_action):
                    continue
                ok, reason = _apply_rule(rule, call_inputs, sub_transport, in_schema=in_schema)
                if not ok:
                    self._log({"event": "driver_rule_rejected", "target": resolved_target, "action": action, "reason": reason})
                    return {"status": _rule_status(rule), "ok": False, "error": reason}
            for rule in extra_rules or []:
                ok, reason = _apply_rule(rule, call_inputs, sub_transport, in_schema=in_schema)
                if not ok:
                    self._log({"event": "driver_rule_rejected", "target": resolved_target, "action": action, "reason": reason})
                    return {"status": _rule_status(rule), "ok": False, "error": reason}

        injected_assets, asset_err = self._resolve_data_assets(target.get("data") or [])
        if asset_err:
            self._log({"event": "driver_asset_failed", "target": resolved_target, "reason": asset_err})
            return {"status": 500, "ok": False, "error": asset_err}
        if target.get("data"):
            call_inputs["_assets"] = injected_assets

        try:
            handle_fn = target["handle"]
            result = handle_fn(call_inputs, sub_transport) if _accepts_transport_arg(handle_fn) else handle_fn(call_inputs)
            if inspect.isawaitable(result):
                result = _run_awaitable_sync(result)
        except Exception as exc:
            self._log({
                "event": "driver_handle_crash",
                "component": resolved_target,
                "action": action,
                "error_type": type(exc).__name__,
                "error": str(exc),
                "traceback": traceback.format_exc(),
            })
            return {"status": 500, "ok": False, "error": f"{type(exc).__name__}: {exc}"}

        if isinstance(result, dict) and "_response" in result:
            fake_route = {
                "component": resolved_target,
                "logic_component": resolved_target,
                "route_id": f"internal.{resolved_target}.{action or 'default'}",
                "outputs": out_schema,
            }
            return self._finalize_response(fake_route, f"/_internal/{resolved_target}", "INTERNAL", result)

        if not isinstance(result, dict):
            out_err = f"outputs must be a dict, got {type(result).__name__}."
            self._log({"event": "driver_output_invalid", "target": resolved_target, "action": action, "reason": out_err})
            return {"status": 500, "ok": False, "error": out_err}

        self._log({"event": "driver_internal_ok", "component": resolved_target, "action": action, "status": 200})
        return {"status": 200, "ok": True, "service": resolved_target, "action": action, "data": _json_safe(result)}

    def execute_route_internal(self, route_id, payload=None, path_params=None, bypass_auth=True, transport=None):
        """Fill-Ready Test Driver internal execution for any registered HTTP route_id."""
        rid = str(route_id or "").strip()
        found = None
        for rt in self.routes.values():
            if rt.get("route_id") == rid:
                found = rt
                break
        if found is None:
            return {"status": 404, "ok": False, "error": f"Route '{rid}' is not registered."}
        merged_payload = copy.deepcopy(payload) if isinstance(payload, dict) else {}
        rt_in = found.get("inputs") if isinstance(found.get("inputs"), dict) else {}
        if isinstance(path_params, dict):
            for k, v in path_params.items():
                if k not in merged_payload:
                    merged_payload[k] = _coerce_path_param(str(v), rt_in.get(k)) if k in rt_in else v
        t_ctx = copy.deepcopy(transport) if isinstance(transport, dict) else {}
        if isinstance(t_ctx.get("query"), dict):
            for qk, qv in t_ctx["query"].items():
                if (not rt_in or qk in rt_in) and qk not in merged_payload:
                    merged_payload[qk] = _coerce_path_param(qv, rt_in.get(qk)) if (isinstance(qv, str) and qk in rt_in) else qv
        t_ctx["route_id"] = found["route_id"]
        t_ctx["route_path"] = found["path"]
        t_ctx["method"] = found["method"]
        t_ctx["path"] = found["path"]
        t_ctx["params"] = dict(path_params) if isinstance(path_params, dict) else {}
        return self.execute_internal_service(
            found["logic_component"],
            action=found.get("action"),
            payload=merged_payload,
            bypass_auth=bypass_auth,
            transport=t_ctx,
            extra_rules=found.get("route_rules"),
        )

    def _resolve_data_assets(self, asset_ids):
        if not asset_ids:
            return {}, None
        manifest = core.read_json(core.project_path(self.project_root, core.ASSETS_MANIFEST), default={}) or {}
        assets_dir = core.project_path(self.project_root, core.ASSETS_DIR)
        injected = {}
        for aid in asset_ids:
            rec = manifest.get(aid)
            if not isinstance(rec, dict):
                return None, f"Declared data asset '{aid}' not found in assets.json."
            lives_on = rec.get("lives_on")
            if lives_on not in ("server", "both"):
                return None, f"Asset '{aid}' has lives_on='{lives_on}'; backend requires 'server' or 'both'."
            asset_type = str(rec.get("type", "")).lower()
            if asset_type not in TEXT_ASSET_TYPES:
                return None, f"Asset '{aid}' has type '{asset_type}'; only text types (json/csv/txt) are injectable."
            rel_path = rec.get("path", "")
            abs_path = core.project_path(self.project_root, rel_path)
            if not core.is_inside(assets_dir, abs_path) or not os.path.isfile(abs_path):
                return None, f"Asset '{aid}' file is missing or outside assets/: '{rel_path}'."
            try:
                raw = core.read_text(abs_path)
                if asset_type == "json":
                    injected[aid] = json.loads(raw)
                elif asset_type == "csv":
                    injected[aid] = list(csv.reader(io.StringIO(raw)))
                else:
                    injected[aid] = raw
            except Exception as exc:
                return None, f"Failed to read/parse asset '{aid}' ({asset_type}): {exc}"
        return injected, None

    def serve_asset(self, asset_id):
        clean_id = (asset_id or "").strip()
        if not clean_id or "/" in clean_id or "\\" in clean_id or ".." in clean_id:
            self._log({"event": "asset_rejected", "asset_id": asset_id, "reason": "invalid asset id"})
            return {"status": 400, "ok": False, "error": "Invalid asset id."}
        manifest = core.read_json(core.project_path(self.project_root, core.ASSETS_MANIFEST), default={}) or {}
        rec = manifest.get(clean_id)
        if not isinstance(rec, dict):
            self._log({"event": "asset_not_found", "asset_id": clean_id})
            return {"status": 404, "ok": False, "error": f"Asset '{clean_id}' not found."}
        if rec.get("lives_on") not in ("ui", "client", "both"):
            self._log({"event": "asset_forbidden", "asset_id": clean_id, "reason": "server-only asset"})
            return {"status": 403, "ok": False, "error": f"Asset '{clean_id}' is private to the server."}
        assets_dir = core.project_path(self.project_root, core.ASSETS_DIR)
        abs_path = core.project_path(self.project_root, rec.get("path", ""))
        if not core.is_inside(assets_dir, abs_path) or not os.path.isfile(abs_path):
            self._log({"event": "asset_missing_on_disk", "asset_id": clean_id})
            return {"status": 404, "ok": False, "error": f"Asset '{clean_id}' file missing on disk."}
        with open(abs_path, "rb") as handle:
            body = handle.read()
        content_type, _ = mimetypes.guess_type(abs_path)
        if not content_type:
            content_type = "application/octet-stream"
        self._log({"event": "asset_served", "asset_id": clean_id, "bytes": len(body)})
        return {"status": 200, "ok": True, "asset_id": clean_id, "content_type": content_type, "body_bytes": body}

    def _match_route(self, norm_path, upper_method):
        exact = self.routes.get((norm_path, upper_method))
        if exact is not None:
            return exact, {}
        param_candidates = []
        wildcard_candidates = []
        for (pat_path, pat_method), rt in self.routes.items():
            if pat_method != upper_method:
                continue
            if "*" in pat_path:
                wildcard_candidates.append((pat_path, rt))
            elif ":" in pat_path:
                param_candidates.append((pat_path, rt))
        def _specificity_key(item):
            pat = item[0]
            segs = [s for s in pat.split("/") if s]
            static_cnt = sum(1 for s in segs if not s.startswith(":") and s != "*")
            return (-static_cnt, -len(segs), pat)

        for candidates in (
            sorted(param_candidates, key=_specificity_key),
            sorted(wildcard_candidates, key=_specificity_key),
        ):
            for pat_path, rt in candidates:
                params = core.match_route_path(pat_path, norm_path)
                if params is not None:
                    return rt, params
        return None, {}

    def _prepare_request(self, path, method, payload=None, transport=None):
        norm_path = core.normalize_url_path(path)
        upper_method = (method or "").strip().upper()
        if norm_path is None:
            self._log({"event": "invalid_path", "path": path, "method": upper_method})
            return None, {"status": 400, "ok": False, "error": f"Invalid path '{path}': must start with '/'."}

        if upper_method == "GET" and norm_path.startswith("/assets/"):
            return None, self.serve_asset(norm_path[len("/assets/"):])

        route, matched_params = self._match_route(norm_path, upper_method)
        if route is None:
            self._log({"event": "route_not_found", "path": norm_path, "method": upper_method})
            return None, {"status": 404, "ok": False, "error": f"No route registered for {upper_method} {norm_path}."}

        svc_key = route["logic_component"]
        transport_ctx = copy.deepcopy(transport) if isinstance(transport, dict) else {}
        transport_ctx.setdefault("method", upper_method)
        transport_ctx.setdefault("path", norm_path)
        transport_ctx["route_id"] = route["route_id"]
        transport_ctx["route_path"] = route["path"]
        transport_ctx["action"] = route.get("action")
        transport_ctx["service"] = svc_key
        transport_ctx.setdefault("headers", {})
        transport_ctx.setdefault("cookies", {})
        transport_ctx.setdefault("query", {})
        merged_params = dict(transport_ctx.get("params") or {})
        merged_params.update(matched_params)
        transport_ctx["params"] = merged_params
        transport_ctx.setdefault("raw_body", b"")
        transport_ctx["call_db"] = lambda table, act=None, data=None: self.call_service(
            svc_key, self._normalize_service_key(table, default_kind="db"), action=act, payload=data
        )
        transport_ctx["call_service"] = lambda key, act=None, data=None: self.call_service(
            svc_key, self._normalize_service_key(key), action=act, payload=data
        )

        client_inputs = {} if payload is None else (dict(payload) if isinstance(payload, dict) else payload)
        rt_in_schema = route["inputs"] if isinstance(route["inputs"], dict) else {}
        if isinstance(client_inputs, dict) and matched_params:
            for pname, pval in matched_params.items():
                if not rt_in_schema or pname in rt_in_schema:
                    if pname not in client_inputs:
                        client_inputs[pname] = _coerce_path_param(pval, rt_in_schema.get(pname)) if pname in rt_in_schema else pval
                    elif pname in rt_in_schema and isinstance(client_inputs[pname], str):
                        client_inputs[pname] = _coerce_path_param(client_inputs[pname], rt_in_schema.get(pname))
        if isinstance(client_inputs, dict) and isinstance(transport_ctx.get("query"), dict) and transport_ctx["query"]:
            for qk, qv in transport_ctx["query"].items():
                if (not rt_in_schema or qk in rt_in_schema) and qk not in client_inputs:
                    qspec = rt_in_schema.get(qk)
                    if (
                        isinstance(qv, str)
                        and qv.strip() == ""
                        and qk in rt_in_schema
                        and core.is_optional_type_spec(qspec)
                        and core.base_type_spec(qspec) not in ("string", "any")
                    ):
                        continue
                    client_inputs[qk] = _coerce_path_param(qv, qspec) if (isinstance(qv, str) and qk in rt_in_schema) else qv
        if isinstance(client_inputs, dict) and route.get("action") and "action" not in client_inputs:
            client_inputs["action"] = route["action"]

        err = _validate_dict_against_schema(client_inputs, route["inputs"], "inputs")
        if err:
            self._log({"event": "input_validation_failed", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "method": upper_method, "reason": err})
            return None, {"status": 400, "ok": False, "error": err}

        safety_guard = route.get("safety_guard")
        if callable(safety_guard):
            try:
                s_ok, s_reason, s_status = _call_safety_guard(safety_guard, client_inputs, transport_ctx)
            except Exception as exc:
                self._log({"event": "safety_guard_crash", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "error": str(exc)})
                return None, {"status": 500, "ok": False, "error": f"Safety guard crashed: {exc}"}
            if not s_ok:
                self._log({"event": "safety_guard_rejected", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "status": s_status, "reason": s_reason})
                return None, {"status": s_status, "ok": False, "error": s_reason}

        base_rules = route.get("base_rules") or []
        route_rules = route.get("route_rules") or []
        is_multi_action = bool(route.get("is_multi_action"))
        for rule in base_rules:
            if not self._rule_applicable_to_action(rule, route["inputs"], client_inputs, is_multi_action):
                continue
            try:
                ok, reason = _apply_rule(rule, client_inputs, transport_ctx, in_schema=route["inputs"])
            except Exception as exc:
                self._log({"event": "bridge_validation_crash", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "error": str(exc)})
                return None, {"status": 500, "ok": False, "error": f"Validation rule crashed: {exc}"}
            if not ok:
                self._log({"event": "bridge_validation_rejected", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "reason": reason})
                return None, {"status": _rule_status(rule), "ok": False, "error": reason}
        for rule in route_rules:
            try:
                ok, reason = _apply_rule(rule, client_inputs, transport_ctx, in_schema=route["inputs"])
            except Exception as exc:
                self._log({"event": "bridge_validation_crash", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "error": str(exc)})
                return None, {"status": 500, "ok": False, "error": f"Validation rule crashed: {exc}"}
            if not ok:
                self._log({"event": "bridge_validation_rejected", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "reason": reason})
                return None, {"status": _rule_status(rule), "ok": False, "error": reason}

        injected_assets, asset_err = self._resolve_data_assets(route["data"])
        if asset_err:
            self._log({"event": "asset_injection_failed", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "reason": asset_err})
            return None, {"status": 500, "ok": False, "error": asset_err}

        call_inputs = copy.deepcopy(client_inputs)
        if route["data"]:
            call_inputs["_assets"] = injected_assets

        return {
            "route": route,
            "norm_path": norm_path,
            "upper_method": upper_method,
            "call_inputs": call_inputs,
            "transport_ctx": transport_ctx,
        }, None

    def _finalize_response(self, route, norm_path, upper_method, outputs):
        if not isinstance(outputs, dict):
            out_err = f"outputs must be a dict, got {type(outputs).__name__}."
            self._log({"event": "output_validation_failed", "component": route["component"], "logic_component": route["logic_component"], "route_id": route["route_id"], "path": norm_path, "reason": out_err})
            return {"status": 500, "ok": False, "error": out_err}

        if "_response" in outputs:
            resp_meta = outputs.get("_response")
            if not isinstance(resp_meta, dict):
                out_err = "outputs['_response'] must be a dict when provided."
                self._log({"event": "output_validation_failed", "component": route["component"], "logic_component": route["logic_component"], "route_id": route["route_id"], "path": norm_path, "reason": out_err})
                return {"status": 500, "ok": False, "error": out_err}

            clean_outputs = {k: v for k, v in outputs.items() if k != "_response"}
            if "body" in resp_meta:
                resp_body = resp_meta.get("body")
                if isinstance(resp_body, dict):
                    merged = dict(resp_body)
                    merged.update(clean_outputs)
                    clean_outputs = merged
                elif not clean_outputs and resp_body is not None:
                    clean_outputs = resp_body
            default_status = 302 if resp_meta.get("redirect") else 200
            try:
                status = int(resp_meta.get("status", default_status))
            except (TypeError, ValueError):
                status = 500
            has_raw_payload = ("body_bytes" in resp_meta) or ("stream" in resp_meta) or bool(resp_meta.get("redirect"))

            is_ok = 200 <= status < 300
            self._log({"event": "request_ok" if is_ok else "request_response", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "method": upper_method, "status": status})
            res = {"status": status, "ok": is_ok}
            if "body_bytes" in resp_meta:
                res["body_bytes"] = resp_meta["body_bytes"]
            if "stream" in resp_meta:
                res["stream"] = resp_meta["stream"]
            if "content_type" in resp_meta:
                res["content_type"] = str(resp_meta["content_type"])
            if isinstance(resp_meta.get("headers"), dict):
                res["headers"] = dict(resp_meta["headers"])
            if isinstance(resp_meta.get("cookies"), list):
                res["cookies"] = list(resp_meta["cookies"])
            if resp_meta.get("redirect"):
                res["redirect"] = str(resp_meta["redirect"])
            if not has_raw_payload:
                safe_outputs = _json_safe(clean_outputs)
                res["data"] = safe_outputs
                if not is_ok and isinstance(safe_outputs, dict) and "error" in safe_outputs:
                    res["error"] = safe_outputs["error"]
            return res

        safe_outputs = _json_safe(outputs)
        if isinstance(outputs, dict) and outputs.get("ok") is False:
            raw_status = outputs.get("status")
            err_status = raw_status if (isinstance(raw_status, int) and not isinstance(raw_status, bool) and 400 <= raw_status < 600) else 400
            err_msg = str(outputs.get("error") or outputs.get("message") or "Request failed.")
            self._log({"event": "request_response", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "method": upper_method, "status": err_status, "error": err_msg})
            return {"status": err_status, "ok": False, "data": safe_outputs, "error": err_msg}

        self._log({"event": "request_ok", "component": route["component"], "route_id": route["route_id"], "path": norm_path, "method": upper_method, "status": 200})
        return {"status": 200, "ok": True, "data": safe_outputs}

    def handle_request(self, path, method, payload=None, transport=None):
        prepared, early = self._prepare_request(path, method, payload=payload, transport=transport)
        if early is not None:
            return early
        route = prepared["route"]
        norm_path = prepared["norm_path"]
        upper_method = prepared["upper_method"]

        try:
            handle_fn = route["handle"]
            if _accepts_transport_arg(handle_fn):
                outputs = handle_fn(prepared["call_inputs"], prepared["transport_ctx"])
            else:
                outputs = handle_fn(prepared["call_inputs"])
            if inspect.isawaitable(outputs):
                outputs = _run_awaitable_sync(outputs)
        except Exception as exc:
            self._log({"event": "handle_crash", "component": route["component"], "logic_component": route["logic_component"], "route_id": route["route_id"], "path": norm_path, "error_type": type(exc).__name__, "error": str(exc), "traceback": traceback.format_exc()})
            return {"status": 500, "ok": False, "error": f"{type(exc).__name__}: {exc}"}

        return self._finalize_response(route, norm_path, upper_method, outputs)

    async def handle_request_async(self, path, method, payload=None, transport=None):
        prepared, early = self._prepare_request(path, method, payload=payload, transport=transport)
        if early is not None:
            return early
        route = prepared["route"]
        norm_path = prepared["norm_path"]
        upper_method = prepared["upper_method"]

        try:
            handle_fn = route["handle"]
            if _accepts_transport_arg(handle_fn):
                outputs = handle_fn(prepared["call_inputs"], prepared["transport_ctx"])
            else:
                outputs = handle_fn(prepared["call_inputs"])
            if inspect.isawaitable(outputs):
                outputs = await outputs
        except Exception as exc:
            self._log({"event": "handle_crash", "component": route["component"], "logic_component": route["logic_component"], "route_id": route["route_id"], "path": norm_path, "error_type": type(exc).__name__, "error": str(exc), "traceback": traceback.format_exc()})
            return {"status": 500, "ok": False, "error": f"{type(exc).__name__}: {exc}"}

        return self._finalize_response(route, norm_path, upper_method, outputs)
