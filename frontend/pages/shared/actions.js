// pages/shared/actions.js - shared helpers for all pages (classic script, receives tk)
(function (tk) {
  var ALLOWED_SLUGS = ["login-register", "set-profile", "home"];
  var SHARED_KEYS = ["auth_token", "user_email", "user_id", "profile_filled"];
  var AUTH_KEYS = ["auth_token", "user_email", "user_id"];

  function defaults() {
    return { auth_token: null, user_email: null, user_id: null, profile_filled: false };
  }

  function readPersisted(key) {
    try {
      if (tk && typeof tk.getState === "function") {
        var v = tk.getState(key);
        if (v !== undefined) return v;
      }
    } catch (e) {}
    try {
      if (typeof localStorage !== "undefined") {
        var raw = localStorage.getItem("tk_shared_" + key);
        if (raw !== null) {
          try { return JSON.parse(raw); } catch (e2) { return raw; }
        }
      }
    } catch (e3) {}
    return undefined;
  }

  function persistKey(key, value) {
    try {
      if (tk && typeof tk.setState === "function") tk.setState(key, value);
    } catch (e) {}
    try {
      if (typeof localStorage !== "undefined") localStorage.setItem("tk_shared_" + key, JSON.stringify(value === undefined ? null : value));
    } catch (e2) {}
  }

  function getSharedState() {
    var state = defaults();
    for (var i = 0; i < SHARED_KEYS.length; i++) {
      var key = SHARED_KEYS[i];
      var v = readPersisted(key);
      if (v !== undefined) state[key] = v;
    }
    // Normalize profile_filled to boolean
    state.profile_filled = state.profile_filled === true || state.profile_filled === "true";
    return {
      auth_token: state.auth_token,
      user_email: state.user_email,
      user_id: state.user_id,
      profile_filled: state.profile_filled
    };
  }

  function findAppShell() {
    try {
      if (typeof document !== "undefined") return document.querySelector("sh-app-shell");
    } catch (e) {}
    return null;
  }

  function setSharedState(patch) {
    var before = getSharedState();
    var next = {
      auth_token: before.auth_token,
      user_email: before.user_email,
      user_id: before.user_id,
      profile_filled: before.profile_filled
    };
    var authChanged = false;
    if (patch && typeof patch === "object") {
      for (var i = 0; i < SHARED_KEYS.length; i++) {
        var key = SHARED_KEYS[i];
        if (Object.prototype.hasOwnProperty.call(patch, key)) {
          var val = patch[key];
          if (key === "profile_filled") val = val === true || val === "true";
          next[key] = val;
          if (before[key] !== val) {
            persistKey(key, val);
            if (AUTH_KEYS.indexOf(key) !== -1) authChanged = true;
          }
        }
      }
    }
    if (authChanged) {
      var shell = findAppShell();
      var detail = {
        auth_token: next.auth_token,
        user_email: next.user_email,
        user_id: next.user_id,
        profile_filled: next.profile_filled
      };
      try {
        if (shell && typeof shell.dispatchAuthChanged === "function") shell.dispatchAuthChanged(detail);
      } catch (e) {}
    }
    return next;
  }

  function setProfileFilledState(detail) {
    var patch = {};
    if (detail && typeof detail === "object") {
      if (Object.prototype.hasOwnProperty.call(detail, "profile_filled")) patch.profile_filled = detail.profile_filled;
      if (Object.prototype.hasOwnProperty.call(detail, "user_email")) patch.user_email = detail.user_email;
      if (Object.prototype.hasOwnProperty.call(detail, "user_id")) patch.user_id = detail.user_id;
      // Preserve auth_token if explicitly provided in detail without triggering extra semantics beyond setSharedState
      if (Object.prototype.hasOwnProperty.call(detail, "auth_token")) patch.auth_token = detail.auth_token;
    }
    var next = setSharedState(patch);
    var flatDetail = {
      auth_token: next.auth_token,
      user_email: next.user_email,
      user_id: next.user_id,
      profile_filled: next.profile_filled
    };
    var shell = findAppShell();
    try {
      if (shell && typeof shell.dispatchProfileSaved === "function") shell.dispatchProfileSaved(flatDetail);
    } catch (e) {}
    return next;
  }

  function redirectToPage(slug) {
    if (ALLOWED_SLUGS.indexOf(slug) === -1) return false;
    try {
      if (tk && typeof tk.navigate === "function") { tk.navigate(slug); return true; }
    } catch (e) {}
    try {
      if (tk && tk.router && typeof tk.router.navigate === "function") { tk.router.navigate(slug); return true; }
    } catch (e2) {}
    try {
      if (tk && typeof tk.redirectToPage === "function" && tk.redirectToPage !== redirectToPage) { tk.redirectToPage(slug); return true; }
    } catch (e3) {}
    try {
      if (typeof window !== "undefined" && window.location) window.location.hash = "#/" + slug;
      else if (typeof location !== "undefined") location.hash = "#/" + slug;
    } catch (e4) {}
    return true;
  }

  function redirectByProfileFilled(profile_filled) {
    var filled = profile_filled === true || profile_filled === "true";
    return redirectToPage(filled ? "home" : "set-profile");
  }

  function validateAuthForm(email, password) {
    var e = email === null || email === undefined ? "" : String(email).trim();
    var p = password === null || password === undefined ? "" : String(password);
    if (!e) return { valid: false, message: "Email is required." };
    if (!p) return { valid: false, message: "Password is required." };
    return { valid: true, message: "" };
  }

  function validateProfileForm(first_name, last_name, age, nickname) {
    var fn = first_name === null || first_name === undefined ? "" : String(first_name).trim();
    var ln = last_name === null || last_name === undefined ? "" : String(last_name).trim();
    var nn = nickname === null || nickname === undefined ? "" : String(nickname).trim();
    if (!fn) return { valid: false, message: "First name is required." };
    if (!ln) return { valid: false, message: "Last name is required." };
    if (age === null || age === undefined || String(age).trim() === "") return { valid: false, message: "Age is required." };
    var ageNum = Number(age);
    if (!Number.isInteger(ageNum) || ageNum <= 0) return { valid: false, message: "Age must be a positive integer." };
    if (!nn) return { valid: false, message: "Nickname is required." };
    return { valid: true, message: "" };
  }

  function resolveEl(el) {
    if (!el) return null;
    if (typeof el === "string") {
      try { return document.getElementById(el); } catch (e) { return null; }
    }
    return el;
  }

  function showStatus(el, message, kind) {
    var node = resolveEl(el);
    if (!node) return;
    node.textContent = message === null || message === undefined ? "" : String(message);
    node.hidden = false;
    if (kind) {
      try { node.setAttribute("data-kind", String(kind)); } catch (e) {}
      try { node.dataset.kind = String(kind); } catch (e2) {}
    }
  }

  function hideStatus(el) {
    var node = resolveEl(el);
    if (!node) return;
    node.textContent = "";
    node.hidden = true;
  }

  var helpers = {
    getSharedState: getSharedState,
    setSharedState: setSharedState,
    setProfileFilledState: setProfileFilledState,
    redirectToPage: redirectToPage,
    redirectByProfileFilled: redirectByProfileFilled,
    validateAuthForm: validateAuthForm,
    validateProfileForm: validateProfileForm,
    showStatus: showStatus,
    hideStatus: hideStatus
  };

  if (tk && typeof tk === "object") {
    tk.getSharedState = getSharedState;
    tk.setSharedState = setSharedState;
    tk.setProfileFilledState = setProfileFilledState;
    tk.redirectToPage = redirectToPage;
    tk.redirectByProfileFilled = redirectByProfileFilled;
    tk.validateAuthForm = validateAuthForm;
    tk.validateProfileForm = validateProfileForm;
    tk.showStatus = showStatus;
    tk.hideStatus = hideStatus;
    tk.shared = helpers;
    tk.sharedActions = helpers;
  }
  try {
    if (typeof globalThis !== "undefined") {
      globalThis.TKSharedActions = helpers;
      globalThis.TKShared = helpers;
    }
  } catch (e) {}
})(typeof tk !== "undefined" ? tk : {});
