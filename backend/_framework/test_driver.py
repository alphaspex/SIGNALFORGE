"""platform_backend/standalone_test_driver.py — Staging-only standalone HTTP Test Driver (ID-021).

Exported into customer standalone backends as `backend/_framework/test_driver.py`.
Pure Python stdlib HTTP-only driver (minimal memory footprint, zero browser dependencies).

Security invariants:
- Disabled by default (`TITANKRON_TEST_DRIVER_ENABLED` must be explicitly `"1"` / `"true"`).
  When disabled, `POST /_framework/driver/exec` returns 404 so production servers never expose it.
- Always requires `Authorization: Bearer <TITANKRON_LOG_INGEST_TOKEN>` verified in constant time.
- Executes HTTP verification actions locally against the staging server with isolated per-persona
  cookie jars (`anon`, `user`, `admin`, etc.) and full TitanKron trace/verifier headers.
- Zero regex.
"""

import hmac
import http.cookiejar
import json
import os
import threading
import time
import urllib.error
import urllib.request

_ENABLED_VALUES = frozenset(("1", "true", "yes", "on"))
_PERSONA_LOCK = threading.Lock()
_PERSONA_JARS = {}


def is_driver_enabled():
    """Return True only when staging explicitly opts in via TITANKRON_TEST_DRIVER_ENABLED."""
    raw = (os.environ.get("TITANKRON_TEST_DRIVER_ENABLED") or "").strip().lower()
    return raw in _ENABLED_VALUES


def get_driver_capabilities():
    """Return non-secret server test driver capabilities (HTTP-only; no Chromium)."""
    return {
        "http": True,
        "test_driver_enabled": is_driver_enabled(),
    }


def verify_bearer_token(auth_header):
    """Constant-time verification of Authorization: Bearer <TITANKRON_LOG_INGEST_TOKEN>."""
    expected = (os.environ.get("TITANKRON_LOG_INGEST_TOKEN") or "").strip()
    if not expected:
        return False
    hdr = str(auth_header or "").strip()
    if not hdr.lower().startswith("bearer "):
        return False
    provided = hdr[7:].strip()
    if not provided:
        return False
    return hmac.compare_digest(provided, expected)


def _get_persona_jar(persona):
    key = str(persona or "anon").strip()[:64] or "anon"
    with _PERSONA_LOCK:
        jar = _PERSONA_JARS.get(key)
        if jar is None:
            jar = http.cookiejar.CookieJar()
            _PERSONA_JARS[key] = jar
        return jar


def reset_personas(persona=None):
    """Clear stored cookies for one persona or all personas."""
    with _PERSONA_LOCK:
        if persona:
            _PERSONA_JARS.pop(str(persona).strip()[:64], None)
        else:
            _PERSONA_JARS.clear()


def _resolve_target_url(payload, default_base_url):
    raw_url = str(payload.get("url") or "").strip()
    if raw_url.startswith("http://") or raw_url.startswith("https://"):
        return raw_url
    base = str(default_base_url or "").strip().rstrip("/")
    path = str(payload.get("path") or raw_url or "/").strip()
    if not path.startswith("/"):
        path = "/" + path
    return f"{base}{path}" if base else path


def _execute_http_call(payload, default_base_url):
    method = str(payload.get("method") or "GET").strip().upper()
    persona = str(payload.get("persona") or "anon").strip() or "anon"
    intent = str(payload.get("test_intent") or "positive").strip().lower()
    if intent not in ("positive", "negative_expected"):
        intent = "positive"
    case_id = str(payload.get("case_id") or "").strip()

    url = _resolve_target_url(payload, default_base_url)
    headers = {}
    raw_headers = payload.get("headers")
    if isinstance(raw_headers, dict):
        for k, v in raw_headers.items():
            if k is not None and v is not None:
                headers[str(k)] = str(v)

    body = payload.get("body")
    data_bytes = None
    if body is not None:
        if isinstance(body, (dict, list)):
            data_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
            if not any(k.lower() == "content-type" for k in headers):
                headers["Content-Type"] = "application/json"
        else:
            data_bytes = str(body).encode("utf-8")

    timeout = payload.get("timeout")
    try:
        timeout_sec = max(1.0, min(float(timeout), 30.0)) if timeout is not None else 15.0
    except (TypeError, ValueError):
        timeout_sec = 15.0

    jar = _get_persona_jar(persona)
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)

    t0 = time.monotonic()
    status = 0
    resp_text = ""
    resp_json = None
    try:
        with opener.open(req, timeout=timeout_sec) as resp:
            status = int(resp.status)
            resp_text = resp.read(128 * 1024).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        try:
            resp_text = exc.read(128 * 1024).decode("utf-8", errors="replace")
        except Exception:
            resp_text = ""
    except Exception as exc:
        return {
            "ok": False,
            "case_id": case_id,
            "action": "http_call",
            "persona": persona,
            "test_intent": intent,
            "method": method,
            "url": url,
            "status": 0,
            "error": f"{type(exc).__name__}: {exc}",
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "engine": "server_test_driver",
        }

    try:
        resp_json = json.loads(resp_text)
    except Exception:
        resp_json = None

    elapsed_ms = int((time.monotonic() - t0) * 1000)
    expected_statuses = payload.get("expected_status")
    if isinstance(expected_statuses, list) and expected_statuses:
        matched_expected = status in [int(x) for x in expected_statuses]
    elif intent == "negative_expected":
        matched_expected = 400 <= status < 500
    else:
        matched_expected = 200 <= status < 400

    return {
        "ok": True,
        "case_id": case_id,
        "action": "http_call",
        "persona": persona,
        "test_intent": intent,
        "method": method,
        "url": url,
        "status": status,
        "matched_expected": matched_expected,
        "json": resp_json,
        "text": resp_text[:4096] if resp_json is None else "",
        "elapsed_ms": elapsed_ms,
        "engine": "server_test_driver",
    }


def exec_driver_command(payload, default_base_url=""):
    """Execute one authenticated staging test driver command (HTTP-only, no Chromium)."""
    if not isinstance(payload, dict):
        return {"ok": False, "error": "Driver payload must be a JSON object."}
    action = str(payload.get("action") or "").strip().lower()
    if action == "capabilities":
        return {"ok": True, "capabilities": get_driver_capabilities()}
    if action == "reset_personas":
        reset_personas(payload.get("persona"))
        return {"ok": True, "reset": True}
    if action == "http_call":
        return _execute_http_call(payload, default_base_url=default_base_url)
    return {
        "ok": False,
        "error": f"Unsupported server test driver action '{action}'. Supported: capabilities, http_call, reset_personas.",
    }
