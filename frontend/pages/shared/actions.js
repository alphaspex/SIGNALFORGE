(function () {
  'use strict';

  var ALLOWED_STATE_KEYS = [
    'display_name',
    'expires_at',
    'join_code',
    'participant_id',
    'phase',
    'role',
    'room_id',
    'session_token'
  ];

  function getTk() {
    return typeof tk !== 'undefined' ? tk : null;
  }

  function safeGetState(key) {
    var runtime = getTk();
    if (!runtime || typeof runtime.getState !== 'function') return null;
    try { return runtime.getState(key); } catch (e) { return null; }
  }

  function safeSetState(key, value) {
    var runtime = getTk();
    if (!runtime || typeof runtime.setState !== 'function') return;
    if (ALLOWED_STATE_KEYS.indexOf(key) === -1) return;
    try { runtime.setState(key, value); } catch (e) { /* ignore */ }
  }

  function syncHeader() {
    var joinCode = safeGetState('join_code');
    if (joinCode === null || typeof joinCode === 'undefined') return;
    var headers = document.querySelectorAll('sh-header');
    headers.forEach(function (el) {
      el.setAttribute('join-code', String(joinCode));
    });
  }

  function syncCountdown() {
    var expiresAt = safeGetState('expires_at');
    if (expiresAt === null || typeof expiresAt === 'undefined') return;
    var els = document.querySelectorAll('sh-countdown');
    els.forEach(function (el) {
      el.setAttribute('expires-at', String(expiresAt));
    });
  }

  function syncPhaseBanner() {
    var phase = safeGetState('phase');
    if (phase === null || typeof phase === 'undefined') return;
    var els = document.querySelectorAll('sh-phase-banner');
    els.forEach(function (el) {
      el.setAttribute('phase', String(phase));
    });
  }

  function syncAll() {
    syncHeader();
    syncCountdown();
    syncPhaseBanner();
  }

  function renderToast(detail) {
    if (!detail || typeof detail !== 'object') return;
    var message = detail.message;
    var type = detail.type;
    if (typeof message !== 'string' || message.length === 0) return;
    if (typeof type !== 'string' || type.length === 0) type = 'success';
    var el = document.querySelector('sh-toast');
    if (!el) {
      el = document.createElement('sh-toast');
      if (document.body) {
        document.body.appendChild(el);
      } else {
        return;
      }
    }
    if (el.getAttribute('message') === message && el.getAttribute('type') === type) {
      return;
    }
    el.setAttribute('message', message);
    el.setAttribute('type', type);
  }

  function dispatchToast(message, type) {
    var detail = { message: String(message), type: String(type) };
    document.dispatchEvent(new CustomEvent('sh-toast', {
      bubbles: true,
      composed: true,
      detail: detail
    }));
  }

  function applyStateDetail(detail) {
    if (!detail || typeof detail !== 'object') return;
    ALLOWED_STATE_KEYS.forEach(function (key) {
      if (Object.prototype.hasOwnProperty.call(detail, key)) {
        safeSetState(key, detail[key]);
      }
    });
  }

  async function handleCopyJoinCode(event) {
    var detail = event && event.detail ? event.detail : {};
    var joinCode = detail.join_code;
    try {
      if (typeof joinCode !== 'string' || joinCode.length === 0) {
        throw new Error('Join code unavailable');
      }
      if (!navigator || !navigator.clipboard || typeof navigator.clipboard.writeText !== 'function') {
        throw new Error('Clipboard unavailable');
      }
      await navigator.clipboard.writeText(joinCode);
      dispatchToast('Join code copied', 'success');
    } catch (error) {
      var message = error && error.message ? String(error.message) : String(error || 'Failed to copy join code');
      dispatchToast(message, 'error');
    }
  }

  function onCopyJoinCode(event) {
    handleCopyJoinCode(event);
  }

  function onToast(event) {
    renderToast(event && event.detail ? event.detail : null);
  }

  function onPhaseChanged(event) {
    var detail = event && event.detail ? event.detail : {};
    if (typeof detail.phase === 'string') {
      safeSetState('phase', detail.phase);
    }
    applyStateDetail(detail);
    syncPhaseBanner();
  }

  function onCountdownTick(event) {
    var detail = event && event.detail ? event.detail : {};
    if (typeof detail.expires_at === 'string' && detail.expires_at.length > 0) {
      if (safeGetState('expires_at') !== detail.expires_at) {
        safeSetState('expires_at', detail.expires_at);
      }
    }
    syncCountdown();
  }

  document.addEventListener('sh-copy-join-code', onCopyJoinCode);
  document.addEventListener('sh-toast', onToast);
  document.addEventListener('sh-phase-changed', onPhaseChanged);
  document.addEventListener('sh-countdown-tick', onCountdownTick);

  var runtime = getTk();
  if (runtime && typeof runtime.onState === 'function') {
    try { runtime.onState('join_code', syncHeader); } catch (e) { /* ignore */ }
    try { runtime.onState('expires_at', syncCountdown); } catch (e) { /* ignore */ }
    try { runtime.onState('phase', syncPhaseBanner); } catch (e) { /* ignore */ }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', syncAll);
  } else {
    syncAll();
  }
})();
