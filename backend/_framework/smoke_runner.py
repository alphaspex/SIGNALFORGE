"""smoke_runner.py — TitanKron V1.1 stdlib-only on-deploy boot smoke test runner.

Runs automatically inside the deployed backend container on boot (BEFORE sending
POST /deploy-ready) so heavy user pip packages are already installed in the
container while TitanKron stays lightweight.

Zero regex. Stdlib only. Never mutates production databases or calls paid APIs
(sets transport["dry_run"] = True and injects mocked call_db/call_service).
Skips automatically when TITANKRON_SKIP_SMOKE=1 or TITANKRON_ENV=production.
"""

import asyncio
import concurrent.futures
import copy
import inspect
import json
import os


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


def _lookup_mock_result(mock_map, primary_key, short_key, action):
    """Look up a mocked return value cleanly by 'key.action', 'short.action', nested dict, or 'key'."""
    if not isinstance(mock_map, dict):
        return {}
    act = str(action or "").strip()
    candidates = []
    if act:
        candidates.extend([
            f"{primary_key}.{act}",
            f"{short_key}.{act}",
            f"{primary_key}:{act}",
            f"{short_key}:{act}",
        ])
    candidates.extend([primary_key, short_key])

    for k in candidates:
        if k in mock_map:
            val = mock_map[k]
            if isinstance(val, dict) and act and act in val and k in (primary_key, short_key):
                return copy.deepcopy(val[act])
            return copy.deepcopy(val)
    return {}


def _load_smoke_manifest(project_root):
    for rel in (os.path.join("_framework", "boot_smoke_cases.json"), "smoke_cases.json"):
        path = os.path.join(project_root, rel)
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if isinstance(data, dict):
                    return data
            except Exception as exc:
                return {"_parse_error": f"Failed to parse {rel}: {exc}", "services": {}}
    return None


def _is_json_serializable(value):
    try:
        json.dumps(value)
        return True
    except (TypeError, ValueError):
        return False


def run_boot_smoke_tests(engine, project_root):
    """Execute component smoke_cases safely on container boot.

    Returns `(smoke_ok: bool, smoke_errors: list[str])`.
    """
    skip_flag = str(os.environ.get("TITANKRON_SKIP_SMOKE") or "").strip().lower()
    env_name = str(os.environ.get("TITANKRON_ENV") or "").strip().lower()
    if skip_flag in ("1", "true", "yes") or env_name == "production":
        return True, []

    doc = _load_smoke_manifest(project_root)
    if doc is None:
        return True, []
    if doc.get("_parse_error"):
        return False, [str(doc["_parse_error"])]

    services_map = doc.get("services")
    if not isinstance(services_map, dict) or not services_map:
        return True, []

    errors = []
    loaded_services = getattr(engine, "services", {}) or {}

    for svc_key in sorted(services_map.keys()):
        cases = services_map.get(svc_key)
        if not isinstance(cases, list) or not cases:
            continue
        svc = loaded_services.get(svc_key)
        if not isinstance(svc, dict):
            errors.append(f"smoke[{svc_key}]: service is not loaded in ServerEngine.")
            continue

        handle_fn = svc.get("handle")
        if not callable(handle_fn):
            errors.append(f"smoke[{svc_key}]: missing callable handle().")
            continue

        kind = str(svc.get("kind") or (svc_key.split("/", 1)[0] if "/" in svc_key else "operations")).strip()
        declared_actions = svc.get("actions") if isinstance(svc.get("actions"), dict) else {}

        # DB services: verify module loaded, callable handle, and valid declared actions without mutating live DB.
        if kind == "db":
            for idx, case in enumerate(cases):
                if not isinstance(case, dict):
                    continue
                cname = str(case.get("name") or f"case_{idx + 1}").strip()
                act = str(case.get("action") or "").strip() or None
                if act and declared_actions and act not in declared_actions:
                    errors.append(
                        f"smoke[{svc_key}:{cname}]: unknown db action '{act}' "
                        f"(declared: {sorted(declared_actions.keys())})."
                    )
            continue

        # Operations services: execute each smoke case with mocked call_db/call_service + dry_run=True.
        for idx, case in enumerate(cases):
            if not isinstance(case, dict):
                continue
            cname = str(case.get("name") or f"case_{idx + 1}").strip()
            act = str(case.get("action") or "").strip() or None
            call_inputs = copy.deepcopy(case.get("inputs")) if isinstance(case.get("inputs"), dict) else {}
            if act and "action" not in call_inputs:
                call_inputs["action"] = act

            mock_db = case.get("mock_db") if isinstance(case.get("mock_db"), dict) else {}
            mock_svcs = case.get("mock_services") if isinstance(case.get("mock_services"), dict) else {}
            expected_keys = [str(k).strip() for k in (case.get("expected_keys") or []) if str(k).strip()]

            def _make_call_db(mdb):
                def _call_db(table, action=None, payload=None):
                    clean = str(table or "").strip()
                    short = clean.split("/", 1)[1] if clean.startswith("db/") else clean
                    primary = f"db/{short}"
                    return _lookup_mock_result(mdb, primary, short, action)
                return _call_db

            def _make_call_service(msvc, mdb):
                def _call_service(target, action=None, payload=None):
                    clean = str(target or "").strip()
                    short = clean.split("/", 1)[1] if "/" in clean else clean
                    if clean.startswith("db/"):
                        res = _lookup_mock_result(mdb, clean, short, action)
                        if res:
                            return res
                    return _lookup_mock_result(msvc, clean, short, action)
                return _call_service

            mock_transport = {
                "internal": True,
                "dry_run": True,
                "smoke_test": True,
                "skip_external_network": bool(case.get("skip_external_network", True)),
                "service": svc_key,
                "action": act,
                "headers": {},
                "cookies": {},
                "query": {},
                "params": {},
                "raw_body": b"",
                "call_db": _make_call_db(mock_db),
                "call_service": _make_call_service(mock_svcs, mock_db),
            }

            try:
                result = (
                    handle_fn(call_inputs, mock_transport)
                    if _accepts_transport_arg(handle_fn)
                    else handle_fn(call_inputs)
                )
                if inspect.isawaitable(result):
                    result = _run_awaitable_sync(result)
            except Exception as exc:
                errors.append(
                    f"smoke[{svc_key}:{cname}] raised {type(exc).__name__}: {exc}"
                )
                continue

            if not isinstance(result, dict):
                errors.append(
                    f"smoke[{svc_key}:{cname}] must return a dict, got {type(result).__name__}."
                )
                continue

            check_body = {k: v for k, v in result.items() if k != "_response"}
            if not _is_json_serializable(check_body):
                errors.append(
                    f"smoke[{svc_key}:{cname}] returned non-JSON-serializable dict output."
                )
                continue

            missing = [k for k in expected_keys if k not in check_body]
            if missing:
                errors.append(
                    f"smoke[{svc_key}:{cname}] missing expected output key(s) {missing} "
                    f"(got keys: {sorted(check_body.keys())})."
                )

    return len(errors) == 0, errors
