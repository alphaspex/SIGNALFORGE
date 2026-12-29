// pages/shared/bridge.js - shared authenticated request helper (classic script, receives tk)
(function (tk) {
  function getToken() {
    try {
      if (tk && typeof tk.getSharedState === "function") {
        var s = tk.getSharedState();
        if (s && s.auth_token) return s.auth_token;
      }
    } catch (e) {}
    try {
      if (tk && typeof tk.getState === "function") {
        var v = tk.getState("auth_token");
        if (v) return v;
      }
    } catch (e2) {}
    try {
      if (typeof localStorage !== "undefined") {
        var raw = localStorage.getItem("tk_shared_auth_token");
        if (raw !== null && raw !== undefined) {
          try { var p = JSON.parse(raw); if (p) return p; } catch (e3) { if (raw) return raw; }
        }
      }
    } catch (e4) {}
    return null;
  }

  function pickTransport() {
    try { if (tk && typeof tk.fetch === "function") return tk.fetch; } catch (e) {}
    try { if (typeof globalThis !== "undefined" && typeof globalThis.fetch === "function") return globalThis.fetch; } catch (e2) {}
    try { if (tk && typeof tk.request === "function") return tk.request; } catch (e3) {}
    return null;
  }

  async function authenticatedRequest(method, url, body) {
    var hasBody = body !== undefined && body !== null;
    var headers = {};
    if (hasBody) headers["Content-Type"] = "application/json";
    var token = getToken();
    if (token) headers["Authorization"] = "Bearer " + token;
    var options = { method: method, headers: headers };
    if (hasBody) options.body = JSON.stringify(body);
    var transport = pickTransport();
    if (!transport) throw { status: 0, message: "No request transport available." };
    var response = await transport(url, options);
    var data = {};
    var parsed = false;
    try {
      if (response && typeof response.text === "function") {
        var text = await response.text();
        if (text) { data = JSON.parse(text); parsed = true; } else { data = {}; parsed = true; }
      }
    } catch (e) { parsed = false; }
    if (!parsed) {
      try {
        if (response && typeof response.json === "function") data = await response.json();
      } catch (e2) { data = {}; }
    }
    if (!data || typeof data !== "object") data = data === undefined || data === null ? {} : data;
    var status = response && typeof response.status === "number" ? response.status : 200;
    var ok = response && typeof response.ok === "boolean" ? response.ok : (status >= 200 && status < 300);
    if (!ok) {
      var message = "Request failed.";
      if (data && typeof data === "object") message = data.message || data.error || message;
      if (response && response.statusText && message === "Request failed.") message = response.statusText;
      var err = { status: status, message: message };
      if (status === 401) err.unauthenticated = true;
      throw err;
    }
    return data;
  }

  function asUnauthenticated(err) {
    if (err && err.status === 401) {
      var e = { status: 401, message: err.message || "Unauthenticated.", unauthenticated: true };
      throw e;
    }
    throw err;
  }

  async function requestLogin(payload) {
    var p = payload || {};
    return authenticatedRequest("POST", "/api/auth/login", { email: p.email, password: p.password });
  }

  async function requestRegister(payload) {
    var p = payload || {};
    return authenticatedRequest("POST", "/api/auth/register", { email: p.email, password: p.password });
  }

  async function requestProfileMe() {
    try { return await authenticatedRequest("GET", "/api/profile/me"); } catch (err) { asUnauthenticated(err); }
  }

  async function requestProfileSave(payload) {
    var p = payload || {};
    try {
      return await authenticatedRequest("POST", "/api/profile/save", { first_name: p.first_name, last_name: p.last_name, age: p.age, nickname: p.nickname });
    } catch (err) { asUnauthenticated(err); }
  }

  var helpers = {
    authenticatedRequest: authenticatedRequest,
    requestLogin: requestLogin,
    requestRegister: requestRegister,
    requestProfileMe: requestProfileMe,
    requestProfileSave: requestProfileSave
  };

  if (tk && typeof tk === "object") {
    tk.authenticatedRequest = authenticatedRequest;
    tk.requestLogin = requestLogin;
    tk.requestRegister = requestRegister;
    tk.requestProfileMe = requestProfileMe;
    tk.requestProfileSave = requestProfileSave;
    tk.sharedBridge = helpers;
    if (typeof tk.registerValidator === "function") {
      tk.registerValidator(function (payload, signal) { return { ok: true }; });
    }
  }
  try {
    if (typeof globalThis !== "undefined") {
      globalThis.TKSharedBridge = helpers;
      globalThis.authenticatedRequest = authenticatedRequest;
      globalThis.requestLogin = requestLogin;
      globalThis.requestRegister = requestRegister;
      globalThis.requestProfileMe = requestProfileMe;
      globalThis.requestProfileSave = requestProfileSave;
    }
  } catch (e) {}
})(typeof tk !== "undefined" ? tk : {});
