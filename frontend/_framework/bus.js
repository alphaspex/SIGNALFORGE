/**
 * bus.js — TitanKron V0.9 JS browser runtime message bus & shared state store.
 * THE ONLY frontend logger. Zero regex anywhere.
 *
 * Supports:
 * - Declarative endpoint/route loading from page_wiring.json (loadWiring)
 * - Direct API calls via request(owner, endpointName, payload)
 * - Validated signal emission via emit(owner, signalName, payload)
 * - Event pub/sub via on(eventName, handler) / dispatch(eventName, payload)
 * - Architect-declared shared app state via getState/setState/onState
 */
(function (root) {
  "use strict";

  const Core = root.IsolatedFrameworkCore;
  if (!Core || !Core.CORE_LOADED) {
    throw new Error("Cannot load framework/bus.js: framework/core.js must be loaded first.");
  }

  function isOptionalSpec(val) {
    return typeof val === "string" && val.length > 1 && val.charAt(val.length - 1) === "?";
  }

  function sameKeySet(payloadObj, schemaObj) {
    if (!payloadObj || typeof payloadObj !== "object" || Array.isArray(payloadObj)) {
      return { ok: false, missing: Object.keys(schemaObj || {}), extra: ["<non-object>"] };
    }
    const expected = Object.keys(schemaObj || {});
    const actual = Object.keys(payloadObj);
    const missing = [];
    const extra = [];
    for (let i = 0; i < expected.length; i += 1) {
      const k = expected[i];
      if (!Object.prototype.hasOwnProperty.call(payloadObj, k) && !isOptionalSpec(schemaObj[k])) {
        missing.push(k);
      }
    }
    for (let i = 0; i < actual.length; i += 1) {
      if (!Object.prototype.hasOwnProperty.call(schemaObj || {}, actual[i])) {
        extra.push(actual[i]);
      }
    }
    return { ok: missing.length === 0, missing: missing, extra: extra };
  }

  function isRawBodyValue(val) {
    if (typeof val === "string") return true;
    if (typeof FormData !== "undefined" && val instanceof FormData) return true;
    if (typeof Blob !== "undefined" && val instanceof Blob) return true;
    if (typeof ArrayBuffer !== "undefined" && val instanceof ArrayBuffer) return true;
    if (typeof Uint8Array !== "undefined" && val instanceof Uint8Array) return true;
    return false;
  }

  function resolveEndpointRequest(urlPattern, payload, appendQuery) {
    const consumed = {};
    let resolved = urlPattern;
    if (urlPattern.indexOf(":") !== -1 || urlPattern.indexOf("*") !== -1) {
      const segs = urlPattern.split("/");
      const outSegs = [];
      for (let i = 0; i < segs.length; i += 1) {
        const seg = segs[i];
        if (seg.length > 1 && seg.charAt(0) === ":" && payload && typeof payload === "object") {
          const name = seg.slice(1);
          if (Object.prototype.hasOwnProperty.call(payload, name) && payload[name] !== undefined && payload[name] !== null) {
            consumed[name] = true;
            outSegs.push(encodeURIComponent(String(payload[name])));
            continue;
          }
        } else if (seg.length > 0 && seg.charAt(0) === "*" && payload && typeof payload === "object") {
          const wname = seg.slice(1) || "wildcard";
          if (Object.prototype.hasOwnProperty.call(payload, wname) && payload[wname] !== undefined && payload[wname] !== null) {
            consumed[wname] = true;
            outSegs.push(String(payload[wname]));
            continue;
          }
        }
        outSegs.push(seg);
      }
      resolved = outSegs.join("/");
    }
    if (appendQuery && payload && typeof payload === "object" && !Array.isArray(payload)) {
      const qParts = [];
      const keys = Object.keys(payload);
      for (let i = 0; i < keys.length; i += 1) {
        const k = keys[i];
        if (consumed[k] || payload[k] === undefined || payload[k] === null) continue;
        const v = payload[k];
        if (typeof v === "string" || typeof v === "number" || typeof v === "boolean") {
          qParts.push(encodeURIComponent(k) + "=" + encodeURIComponent(String(v)));
        }
      }
      if (qParts.length > 0) {
        resolved += (resolved.indexOf("?") === -1 ? "?" : "&") + qParts.join("&");
      }
    }
    return { url: resolved, consumed: consumed };
  }

  function resolveEndpointUrl(urlPattern, payload, appendQuery) {
    return resolveEndpointRequest(urlPattern, payload, appendQuery).url;
  }

  function resolveDynamicApiUrl(urlPath) {
    if (typeof urlPath !== "string" || !urlPath.startsWith("/")) {
      return urlPath;
    }
    let base = typeof root.__TITANKRON_API_BASE__ === "string" ? root.__TITANKRON_API_BASE__.trim() : "";
    while (base.endsWith("/")) {
      base = base.slice(0, -1);
    }
    if (base && (base.startsWith("http://") || base.startsWith("https://"))) {
      return base + urlPath;
    }
    return urlPath;
  }

  function resolveDynamicHeaders(ctxInfo) {
    const hook = root.__TITANKRON_HEADERS__;
    if (!hook) {
      return null;
    }
    try {
      const val = typeof hook === "function" ? hook(ctxInfo) : hook;
      if (val && typeof val === "object" && !Array.isArray(val)) {
        return Object.assign({}, val);
      }
    } catch (_e) {}
    return null;
  }

  function applyDeclaredRule(rule, signal, payload) {
    if (typeof rule === "function") {
      const res = rule(payload, signal);
      if (res === true) return { ok: true, reason: null };
      if (res === false) return { ok: false, reason: "Bridge validator returned false." };
      if (res && typeof res === "object") {
        return { ok: Boolean(res.ok), reason: res.reason || "Blocked by bridge validator." };
      }
      return { ok: false, reason: "Invalid bridge validator result." };
    }
    if (rule && typeof rule === "object") {
      if (rule.signal && rule.signal !== signal) {
        return { ok: true, reason: null };
      }
      const field = rule.field;
      const val = field ? (payload ? payload[field] : undefined) : payload;
      if (rule.not_empty === true && (val === undefined || val === null || val === "")) {
        return { ok: false, reason: "Field '" + field + "' must not be empty." };
      }
      if (typeof rule.min === "number" && typeof val === "number" && val < rule.min) {
        return { ok: false, reason: "Field '" + field + "' < min " + rule.min + "." };
      }
      if (typeof rule.max === "number" && typeof val === "number" && val > rule.max) {
        return { ok: false, reason: "Field '" + field + "' > max " + rule.max + "." };
      }
      if (Array.isArray(rule.one_of) && rule.one_of.indexOf(val) === -1) {
        return { ok: false, reason: "Field '" + field + "' is not in allowed values." };
      }
      return { ok: true, reason: null };
    }
    return { ok: true, reason: null };
  }

  function createBus(options) {
    const opts = options || {};
    const registry = opts.registry || {};
    const fetchImpl = opts.fetchImpl || (typeof fetch === "function" ? fetch.bind(root) : null);
    const logBuffer = Core.createLogBuffer(opts.logSink || null);

    const endpointsByOwner = {};  // owner ('shared' | pageName) -> { epName: {...} }
    const routes = [];            // [{ owner, from, to }]
    const validators = [];        // [{ owner, rule }]
    const listeners = {};         // eventName -> [fn]
    const STATE_STORAGE_KEY = "__titankron_shared_state__";
    const HEADERS_STORAGE_KEY = "__titankron_custom_headers__";
    const sharedState = {};       // key -> value
    const customHeaders = {};     // headerName -> value
    const stateListeners = {};    // key -> [fn]

    function loadPersistedState() {
      try {
        if (typeof root.sessionStorage !== "undefined" && root.sessionStorage) {
          const raw = root.sessionStorage.getItem(STATE_STORAGE_KEY);
          if (raw) {
            const parsed = JSON.parse(raw);
            if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
              const keys = Object.keys(parsed);
              for (let i = 0; i < keys.length; i += 1) {
                sharedState[keys[i]] = parsed[keys[i]];
              }
            }
          }
          const rawHdrs = root.sessionStorage.getItem(HEADERS_STORAGE_KEY);
          if (rawHdrs) {
            const parsedHdrs = JSON.parse(rawHdrs);
            if (parsedHdrs && typeof parsedHdrs === "object" && !Array.isArray(parsedHdrs)) {
              const hKeys = Object.keys(parsedHdrs);
              for (let i = 0; i < hKeys.length; i += 1) {
                if (typeof parsedHdrs[hKeys[i]] === "string") {
                  customHeaders[hKeys[i]] = parsedHdrs[hKeys[i]];
                }
              }
            }
          }
        }
      } catch (_e) {}
    }

    function persistSharedState() {
      try {
        if (typeof root.sessionStorage !== "undefined" && root.sessionStorage) {
          root.sessionStorage.setItem(STATE_STORAGE_KEY, JSON.stringify(sharedState));
        }
      } catch (_e) {}
    }

    function persistCustomHeaders() {
      try {
        if (typeof root.sessionStorage !== "undefined" && root.sessionStorage) {
          root.sessionStorage.setItem(HEADERS_STORAGE_KEY, JSON.stringify(customHeaders));
        }
      } catch (_e) {}
    }

    loadPersistedState();

    function registerEndpoint(owner, name, url, schema, routeId, cfg) {
      const norm = Core.normalizeUrlPath(url);
      if (norm === null) {
        throw new Error("Endpoint '" + name + "' URL must start with '/'.");
      }
      if (!routeId) {
        throw new Error("Endpoint '" + name + "' requires a route_id.");
      }
      if (!endpointsByOwner[owner]) {
        endpointsByOwner[owner] = {};
      }
      const opt = (cfg && typeof cfg === "object") ? cfg : {};
      const method = (typeof opt.method === "string" && opt.method.trim() !== "")
        ? opt.method.trim().toUpperCase()
        : "POST";
      endpointsByOwner[owner][name] = {
        name: name,
        url: norm,
        schema: schema || {},
        route_id: routeId,
        method: method,
        headers: (opt.headers && typeof opt.headers === "object") ? Object.assign({}, opt.headers) : null,
        credentials: (typeof opt.credentials === "string" && opt.credentials.trim() !== "") ? opt.credentials.trim() : null,
      };
    }

    function registerRoute(owner, fromSignal, toTarget) {
      routes.push({ owner: owner, from: fromSignal, to: toTarget });
    }

    function registerValidator(owner, rule) {
      validators.push({ owner: owner, rule: rule });
    }

    function loadWiring(owner, wiringEntry) {
      if (!wiringEntry || typeof wiringEntry !== "object") {
        return;
      }
      const eps = wiringEntry.endpoints || {};
      const epNames = Object.keys(eps);
      for (let i = 0; i < epNames.length; i += 1) {
        const epName = epNames[i];
        const ep = eps[epName];
        if (ep && typeof ep === "object" && ep.url && ep.route_id) {
          registerEndpoint(owner, epName, ep.url, ep.schema || {}, ep.route_id, {
            method: ep.method || "POST",
            headers: ep.headers || null,
            credentials: ep.credentials || null,
          });
        }
      }
      const rts = Array.isArray(wiringEntry.routes) ? wiringEntry.routes : [];
      for (let i = 0; i < rts.length; i += 1) {
        const rt = rts[i];
        if (rt && rt.from && rt.to) {
          registerRoute(owner, rt.from, rt.to);
        }
      }
      const rules = Array.isArray(wiringEntry.rules) ? wiringEntry.rules : [];
      for (let i = 0; i < rules.length; i += 1) {
        if (rules[i] && typeof rules[i] === "object") {
          registerValidator(owner, rules[i]);
        }
      }
    }

    function on(eventName, handler) {
      if (typeof handler !== "function") {
        return function () {};
      }
      const key = String(eventName || "").trim();
      if (!listeners[key]) {
        listeners[key] = [];
      }
      listeners[key].push(handler);
      return function unsubscribe() {
        const list = listeners[key];
        if (!list) return;
        const idx = list.indexOf(handler);
        if (idx !== -1) list.splice(idx, 1);
      };
    }

    function dispatchLocal(eventName, payload) {
      const list = listeners[eventName] ? listeners[eventName].slice() : [];
      const out = [];
      for (let i = 0; i < list.length; i += 1) {
        try {
          out.push({ kind: "listener", ok: true, value: list[i](payload) });
        } catch (err) {
          const msg = String(err && err.message ? err.message : err);
          logBuffer.append({ event: "listener_error", signal: eventName, error: msg });
          out.push({ kind: "listener", ok: false, error: msg });
        }
      }
      return out;
    }

    function getState(key) {
      return sharedState[key];
    }

    function setState(key, value) {
      if (value === undefined) {
        delete sharedState[key];
      } else {
        sharedState[key] = value;
      }
      persistSharedState();
      const subs = stateListeners[key] ? stateListeners[key].slice() : [];
      for (let i = 0; i < subs.length; i += 1) {
        try {
          subs[i](value, key);
        } catch (_e) {}
      }
    }

    function onState(key, handler) {
      if (typeof handler !== "function") return function () {};
      if (!stateListeners[key]) stateListeners[key] = [];
      stateListeners[key].push(handler);
      return function () {
        const idx = stateListeners[key].indexOf(handler);
        if (idx !== -1) stateListeners[key].splice(idx, 1);
      };
    }

    function setHeader(name, value) {
      const key = String(name || "").trim();
      if (!key) return;
      if (value === undefined || value === null || String(value) === "") {
        delete customHeaders[key];
      } else {
        customHeaders[key] = String(value);
      }
      persistCustomHeaders();
    }

    function setAuthToken(token) {
      const tok = token === undefined || token === null ? "" : String(token).trim();
      if (!tok) {
        delete customHeaders.Authorization;
        delete customHeaders.authorization;
        persistCustomHeaders();
        return;
      }
      const lower = tok.toLowerCase();
      customHeaders.Authorization = (lower.startsWith("bearer ") || lower.startsWith("basic ")) ? tok : ("Bearer " + tok);
      persistCustomHeaders();
    }

    function buildEffectiveHeaders(dynamicHeaders, epHeaders, defaultHeaders) {
      const merged = Object.assign({}, defaultHeaders || {});
      const hasCustomAuth = Object.prototype.hasOwnProperty.call(customHeaders, "Authorization") ||
        Object.prototype.hasOwnProperty.call(customHeaders, "authorization");
      if (!hasCustomAuth) {
        const stateTok =
          (typeof sharedState.token === "string" && sharedState.token.trim()) ||
          (typeof sharedState.authToken === "string" && sharedState.authToken.trim()) ||
          "";
        if (stateTok) {
          const low = stateTok.toLowerCase();
          merged.Authorization = (low.startsWith("bearer ") || low.startsWith("basic ")) ? stateTok : ("Bearer " + stateTok);
        }
      }
      Object.assign(merged, customHeaders, dynamicHeaders || {}, epHeaders || {});
      return Object.keys(merged).length > 0 ? merged : null;
    }

    function lookupSignal(sourceOwner, signalName) {
      if (typeof signalName !== "string" || signalName.trim() === "") return null;
      const clean = signalName.trim();
      const dot = clean.indexOf(".");
      if (dot !== -1) {
        const owner = clean.slice(0, dot);
        const sig = clean.slice(dot + 1);
        const entry = registry[owner] && registry[owner].signals && registry[owner].signals[sig];
        return entry ? { owner: owner, signal: sig, spec: entry } : null;
      }
      if (sourceOwner && registry[sourceOwner] && registry[sourceOwner].signals && registry[sourceOwner].signals[clean]) {
        return { owner: sourceOwner, signal: clean, spec: registry[sourceOwner].signals[clean] };
      }
      const owners = Object.keys(registry);
      for (let i = 0; i < owners.length; i += 1) {
        const o = owners[i];
        if (registry[o] && registry[o].signals && registry[o].signals[clean]) {
          return { owner: o, signal: clean, spec: registry[o].signals[clean] };
        }
      }
      return null;
    }

    async function invokeEndpoint(owner, signalLabel, ep, payload) {
      if (!fetchImpl) {
        const errMsg = "No fetch implementation available to call endpoint '" + ep.name + "'.";
        logBuffer.append({ event: "endpoint_error", owner: owner, signal: signalLabel, endpoint: ep.name, url: ep.url, route_id: ep.route_id, error: errMsg });
        return { kind: "endpoint", ok: false, endpoint: ep.name, error: errMsg };
      }
      const reqMethod = (ep.method || "POST").toUpperCase();
      const noBodyMethod = (reqMethod === "GET" || reqMethod === "HEAD");
      const resolvedReq = resolveEndpointRequest(ep.url, payload, noBodyMethod);
      const targetUrl = resolveDynamicApiUrl(resolvedReq.url);
      const dynamicHeaders = resolveDynamicHeaders({
        owner: owner,
        signal: signalLabel,
        endpoint: ep.name,
        method: reqMethod,
        url: targetUrl,
        route_id: ep.route_id,
      });
      try {
        const fetchInit = { method: reqMethod };
        if (noBodyMethod) {
          const hdrs = buildEffectiveHeaders(dynamicHeaders, ep.headers, null);
          if (hdrs) {
            fetchInit.headers = hdrs;
          }
        } else if (isRawBodyValue(payload)) {
          const hdrs = buildEffectiveHeaders(dynamicHeaders, ep.headers, null);
          if (hdrs) {
            fetchInit.headers = hdrs;
          }
          fetchInit.body = payload;
        } else {
          fetchInit.headers = buildEffectiveHeaders(dynamicHeaders, ep.headers, { "Content-Type": "application/json" });
          let bodyPayload = payload === undefined ? {} : payload;
          const consumedKeys = Object.keys(resolvedReq.consumed);
          if (consumedKeys.length > 0 && bodyPayload && typeof bodyPayload === "object" && !Array.isArray(bodyPayload)) {
            const cleaned = {};
            const pKeys = Object.keys(bodyPayload);
            for (let i = 0; i < pKeys.length; i += 1) {
              const pk = pKeys[i];
              if (!resolvedReq.consumed[pk]) {
                cleaned[pk] = bodyPayload[pk];
              }
            }
            bodyPayload = cleaned;
          }
          fetchInit.body = JSON.stringify(bodyPayload);
        }
        if (ep.credentials) {
          fetchInit.credentials = ep.credentials;
        }
        const resp = await fetchImpl(targetUrl, fetchInit);
        let body = null;
        try {
          if (typeof resp.text === "function") {
            const rawText = await resp.text();
            if (rawText !== "") {
              try {
                body = JSON.parse(rawText);
              } catch (_j) {
                body = rawText;
              }
            } else {
              body = null;
            }
          } else if (typeof resp.json === "function") {
            body = await resp.json();
          }
        } catch (_e) {
          body = null;
        }
        logBuffer.append({
          event: "endpoint_response",
          owner: owner,
          signal: signalLabel,
          endpoint: ep.name,
          url: targetUrl,
          method: reqMethod,
          route_id: ep.route_id,
          status: resp.status,
          ok: Boolean(resp.ok),
          response: body,
        });
        return { kind: "endpoint", ok: Boolean(resp.ok), status: resp.status, data: body };
      } catch (err) {
        const errMsg = String(err && err.message ? err.message : err);
        logBuffer.append({
          event: "endpoint_error",
          owner: owner,
          signal: signalLabel,
          endpoint: ep.name,
          url: targetUrl,
          method: reqMethod,
          route_id: ep.route_id,
          error: errMsg,
        });
        return { kind: "endpoint", ok: false, endpoint: ep.name, error: errMsg };
      }
    }

    async function request(owner, endpointName, payload) {
      const ep =
        (endpointsByOwner[owner] && endpointsByOwner[owner][endpointName]) ||
        (endpointsByOwner.shared && endpointsByOwner.shared[endpointName]) ||
        null;
      if (!ep) {
        const reason = "Endpoint '" + endpointName + "' is not registered for '" + owner + "'.";
        logBuffer.append({ event: "blocked", source: owner, endpoint: endpointName, reason: reason });
        return { ok: false, blocked: true, error: reason };
      }
      return await invokeEndpoint(owner, endpointName, ep, (payload === undefined || payload === null) ? {} : payload);
    }

    function warnBus(msg) {
      if (typeof console !== "undefined" && typeof console.warn === "function") {
        console.warn("[TitanKron Bus] " + msg);
      }
    }

    async function emit(sourceOwner, signalName, payload) {
      const sig = lookupSignal(sourceOwner, signalName);
      if (!sig) {
        const reason = "Signal '" + signalName + "' is not registered in registry.json.";
        warnBus(reason);
        logBuffer.append({ event: "blocked", source: sourceOwner, signal: signalName, reason: reason });
        return { ok: false, blocked: true, reason: reason };
      }

      const declaredPayload = sig.spec.payload || {};
      const safePayload = (payload === undefined || payload === null) ? {} : payload;
      const allowRaw = isRawBodyValue(safePayload) && Object.keys(declaredPayload).length === 0;
      const keyCheck = allowRaw ? { ok: true, missing: [], extra: [] } : sameKeySet(safePayload, declaredPayload);
      if (!keyCheck.ok) {
        const reason =
          "Payload keys mismatch for signal '" + sig.signal + "' (missing=" +
          JSON.stringify(keyCheck.missing) + ", extra=" + JSON.stringify(keyCheck.extra) + ").";
        warnBus(reason);
        logBuffer.append({ event: "blocked", source: sourceOwner, signal: sig.signal, reason: reason });
        return { ok: false, blocked: true, reason: reason };
      }
      if (keyCheck.extra && keyCheck.extra.length > 0) {
        warnBus(
          "Signal '" + sig.signal + "' received extra undeclared payload keys " +
          JSON.stringify(keyCheck.extra) + " (allowed on frontend bus; server routes may reject extra keys)."
        );
      }

      for (let i = 0; i < validators.length; i += 1) {
        const v = validators[i];
        let verdict;
        try {
          verdict = applyDeclaredRule(v.rule, sig.signal, safePayload);
        } catch (err) {
          const reason = "Validator error in '" + v.owner + "': " + String(err && err.message ? err.message : err);
          warnBus(reason);
          logBuffer.append({ event: "blocked", source: sourceOwner, bridge: v.owner, signal: sig.signal, reason: reason });
          return { ok: false, blocked: true, reason: reason };
        }
        if (!verdict.ok) {
          warnBus("Signal '" + sig.signal + "' blocked by validator: " + verdict.reason);
          logBuffer.append({ event: "blocked", source: sourceOwner, bridge: v.owner, signal: sig.signal, reason: verdict.reason });
          return { ok: false, blocked: true, reason: verdict.reason };
        }
      }

      const qualified = sig.owner + "." + sig.signal;
      const results = dispatchLocal(sig.signal, safePayload).concat(dispatchLocal(qualified, safePayload));

      const matching = [];
      for (let i = 0; i < routes.length; i += 1) {
        const rt = routes[i];
        if (rt.from === sig.signal || rt.from === qualified) {
          matching.push(rt);
        }
      }

      for (let i = 0; i < matching.length; i += 1) {
        const rt = matching[i];
        const localEps = endpointsByOwner[rt.owner] || {};
        const epKey = typeof rt.to === "string" && rt.to.startsWith("endpoint:") ? rt.to.slice(9) : rt.to;
        const ep = typeof epKey === "string" ? (localEps[epKey] || (endpointsByOwner.shared && endpointsByOwner.shared[epKey])) : null;
        if (ep) {
          results.push(await invokeEndpoint(rt.owner, sig.signal, ep, safePayload));
        } else if (typeof rt.to === "string") {
          const dispatched = dispatchLocal(rt.to, safePayload);
          if (dispatched.length > 0) {
            for (let d = 0; d < dispatched.length; d += 1) results.push(dispatched[d]);
          } else {
            const unresolved = "Route target '" + rt.to + "' is neither an endpoint nor a listener.";
            warnBus(unresolved);
            logBuffer.append({ event: "route_error", owner: rt.owner, signal: sig.signal, target: rt.to, error: unresolved });
            results.push({ kind: "unknown", ok: false, error: unresolved });
          }
        }
      }

      if (results.length === 0) {
        warnBus("Signal '" + sig.signal + "' emitted by '" + sourceOwner + "' has no route or listener.");
        logBuffer.append({ event: "unrouted", source: sourceOwner, signal: sig.signal, message: "emitted, not routed" });
        return { ok: true, routed: false, results: [] };
      }
      let allOk = true;
      for (let i = 0; i < results.length; i += 1) {
        if (results[i] && results[i].ok === false) {
          allOk = false;
          break;
        }
      }
      return { ok: allOk, routed: true, results: results };
    }

    function isServerEngineEnvelope(obj) {
      return (
        obj !== null &&
        typeof obj === "object" &&
        !Array.isArray(obj) &&
        typeof obj.ok === "boolean" &&
        typeof obj.status === "number" &&
        (Object.prototype.hasOwnProperty.call(obj, "data") ||
          Object.prototype.hasOwnProperty.call(obj, "error"))
      );
    }

    async function call(sourceOwner, signalName, payload) {
      const res = await emit(sourceOwner, signalName, payload);
      if (!res || typeof res !== "object") {
        return { ok: false, status: 500, data: null, error: "Empty bus response.", raw: res };
      }
      if (res.blocked) {
        return {
          ok: false,
          status: 400,
          blocked: true,
          data: null,
          error: res.reason || "Blocked by bus.",
          raw: res,
        };
      }
      const list = Array.isArray(res.results) ? res.results : [];
      if (!res.routed || list.length === 0) {
        return { ok: Boolean(res.ok), status: 200, routed: false, data: null, error: null, raw: res };
      }
      let primary = list[0];
      for (let i = 0; i < list.length; i += 1) {
        if (list[i] && list[i].kind === "endpoint") {
          primary = list[i];
          break;
        }
      }
      let ok = Boolean(res.ok && primary && primary.ok !== false);
      let status = primary && typeof primary.status === "number" ? primary.status : (ok ? 200 : 500);
      let data = null;
      let envError = null;
      if (primary && Object.prototype.hasOwnProperty.call(primary, "data")) {
        const rawData = primary.data;
        if (primary.kind === "endpoint" && isServerEngineEnvelope(rawData)) {
          ok = Boolean(ok && rawData.ok !== false);
          if (typeof rawData.status === "number") {
            status = rawData.status;
          }
          if (Object.prototype.hasOwnProperty.call(rawData, "data")) {
            data = rawData.data;
          }
          if (rawData.error) {
            envError = rawData.error;
          }
        } else {
          data = rawData;
        }
      } else if (primary && Object.prototype.hasOwnProperty.call(primary, "value")) {
        data = primary.value;
      }
      let error = null;
      if (!ok) {
        error =
          envError ||
          (primary && primary.error) ||
          (data && typeof data === "object" && (data.error || data.message)) ||
          "Request failed.";
      }
      return { ok: ok, status: status, data: data, error: error, raw: res };
    }

    return {
      registerEndpoint: registerEndpoint,
      registerRoute: registerRoute,
      registerValidator: registerValidator,
      loadWiring: loadWiring,
      on: on,
      emit: emit,
      call: call,
      request: request,
      getState: getState,
      setState: setState,
      onState: onState,
      setHeader: setHeader,
      setAuthToken: setAuthToken,
      getLogIndex: logBuffer.getIndex,
      getLogEntries: logBuffer.getEntries,
    };
  }

  root.IsolatedFrameworkBus = {
    createBus: createBus,
  };
})(typeof globalThis !== "undefined" ? globalThis : window);
