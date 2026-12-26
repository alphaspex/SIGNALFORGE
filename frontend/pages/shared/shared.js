class TKSharedElement extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }
  renderShadow(css, html) {
    this.shadowRoot.innerHTML = '<style>' + css + '</style>' + html;
  }
  emitShared(eventName, detail) {
    this.dispatchEvent(new CustomEvent(eventName, { detail: detail, bubbles: true, composed: true }));
  }
}
function escapeHtml(value) {
  return String(value == null ? '' : value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}
const hostCss = ':host{display:block;box-sizing:border-box;font-family:var(--sh-font-family);color:var(--sh-color-text);font-size:var(--sh-font-size-base);} :host *{box-sizing:border-box;}';

class ShHeader extends TKSharedElement {
  static get observedAttributes() { return ['title', 'room-title', 'join-code']; }
  connectedCallback() { this.render(); }
  attributeChangedCallback() { if (this.shadowRoot) this.render(); }
  render() {
    const title = this.getAttribute('title') || '';
    const roomTitle = this.getAttribute('room-title') || '';
    const joinCode = this.getAttribute('join-code') || '';
    const css = hostCss + ' .bar{display:flex;flex-wrap:wrap;align-items:center;gap:var(--sh-spacing-md);justify-content:space-between;background:var(--sh-color-surface);border:1px solid var(--sh-color-border);border-radius:var(--sh-radius-md);padding:var(--sh-spacing-md) var(--sh-spacing-lg);box-shadow:var(--sh-shadow-sm);} .titles{min-width:0;} .title{font-size:var(--sh-font-size-lg);font-weight:var(--sh-font-weight-bold);line-height:1.3;overflow-wrap:anywhere;} .room{font-size:var(--sh-font-size-sm);color:var(--sh-color-text-muted);overflow-wrap:anywhere;} .join{display:flex;align-items:center;gap:var(--sh-spacing-sm);flex-wrap:wrap;} .code{font-family:ui-monospace,monospace;font-weight:var(--sh-font-weight-semibold);background:var(--sh-color-background);border:1px dashed var(--sh-color-border);border-radius:var(--sh-radius-sm);padding:var(--sh-spacing-xs) var(--sh-spacing-sm);letter-spacing:.08em;} button{font:inherit;font-size:var(--sh-font-size-sm);font-weight:var(--sh-font-weight-semibold);background:var(--sh-color-primary);color:#fff;border:0;border-radius:var(--sh-radius-sm);padding:var(--sh-spacing-sm) var(--sh-spacing-md);cursor:pointer;} button:hover{background:var(--sh-color-primary-hover);} button:focus-visible{outline:2px solid var(--sh-color-primary);outline-offset:2px;} @media (max-width:600px){.bar{flex-direction:column;align-items:flex-start;}}';
    const html = '<header class="bar"><div class="titles">' + (title ? '<div class="title">' + escapeHtml(title) + '</div>' : '') + (roomTitle ? '<div class="room">' + escapeHtml(roomTitle) + '</div>' : '') + '</div>' + (joinCode ? '<div class="join"><span class="code" aria-label="Join code">' + escapeHtml(joinCode) + '</span><button type="button" class="copy-btn" aria-label="Copy join code">Copy code</button></div>' : '') + '</header>';
    this.renderShadow(css, html);
    const btn = this.shadowRoot.querySelector('.copy-btn');
    if (btn) {
      btn.addEventListener('click', () => {
        this.emitShared('sh-copy-join-code', { join_code: this.getAttribute('join-code') || '' });
      });
    }
  }
}

class ShPhaseBanner extends TKSharedElement {
  static get observedAttributes() { return ['phase']; }
  connectedCallback() { this.render(); }
  attributeChangedCallback(name, oldValue, newValue) {
    if (this.shadowRoot) this.render();
    if (name === 'phase' && newValue && newValue !== oldValue) {
      this.emitShared('sh-phase-changed', { phase: newValue });
    }
  }
  render() {
    const phase = this.getAttribute('phase') || '';
    const allowed = ['Draft', 'Bidding', 'Voting', 'Closed'];
    const label = allowed.indexOf(phase) >= 0 ? phase : phase;
    const css = hostCss + ' .banner{display:flex;align-items:center;gap:var(--sh-spacing-sm);padding:var(--sh-spacing-sm) var(--sh-spacing-md);border-radius:var(--sh-radius-md);border:1px solid var(--sh-color-border);background:var(--sh-color-warning-bg);color:var(--sh-color-text);font-weight:var(--sh-font-weight-semibold);font-size:var(--sh-font-size-sm);} .banner[data-phase="Bidding"]{background:var(--sh-color-success-bg);} .banner[data-phase="Voting"]{background:var(--sh-color-background);} .banner[data-phase="Closed"]{background:var(--sh-color-error-bg);} .dot{width:10px;height:10px;border-radius:50%;background:var(--sh-color-warning);flex:none;} .banner[data-phase="Bidding"] .dot{background:var(--sh-color-success);} .banner[data-phase="Closed"] .dot{background:var(--sh-color-error);}';
    const html = label ? '<div class="banner" role="status" aria-live="polite" data-phase="' + escapeHtml(phase) + '"><span class="dot" aria-hidden="true"></span><span>' + escapeHtml(label) + '</span></div>' : '';
    this.renderShadow(css, html);
  }
}

class ShCountdown extends TKSharedElement {
  static get observedAttributes() { return ['expires-at']; }
  constructor() { super(); this._timer = null; }
  connectedCallback() { this.render(); this._start(); }
  disconnectedCallback() { this._stop(); }
  attributeChangedCallback() { if (this.shadowRoot) this.render(); if (this.isConnected) this._tick(); }
  _stop() { if (this._timer) { clearInterval(this._timer); this._timer = null; } }
  _start() { this._stop(); this._tick(); this._timer = setInterval(() => this._tick(), 1000); }
  _remaining() {
    const exp = this.getAttribute('expires-at') || '';
    const t = Date.parse(exp);
    if (!exp || isNaN(t)) return 0;
    return Math.max(0, Math.floor((t - Date.now()) / 1000));
  }
  _tick() {
    const remaining = this._remaining();
    this.render();
    this.emitShared('sh-countdown-tick', { expires_at: this.getAttribute('expires-at') || '', remaining_seconds: remaining });
    if (remaining <= 0) this._stop();
  }
  render() {
    const remaining = this._remaining();
    const mins = Math.floor(remaining / 60);
    const secs = remaining % 60;
    const text = mins > 0 ? mins + 'm ' + String(secs).padStart(2, '0') + 's' : secs + 's';
    const css = hostCss + ' .count{display:inline-flex;align-items:center;gap:var(--sh-spacing-xs);font-variant-numeric:tabular-nums;font-weight:var(--sh-font-weight-semibold);background:var(--sh-color-surface);border:1px solid var(--sh-color-border);border-radius:var(--sh-radius-sm);padding:var(--sh-spacing-xs) var(--sh-spacing-sm);}';
    this.renderShadow(css, '<span class="count" role="timer" aria-live="off">' + escapeHtml(text) + '</span>');
  }
}

class ShToast extends TKSharedElement {
  static get observedAttributes() { return ['type', 'message']; }
  connectedCallback() { this.render(); this._emit(); }
  attributeChangedCallback(name, oldValue, newValue) {
    if (this.shadowRoot) this.render();
    if (this.isConnected && name === 'message' && newValue && newValue !== oldValue) this._emit();
  }
  _emit() {
    const message = this.getAttribute('message') || '';
    if (!message) return;
    const type = this.getAttribute('type') === 'success' ? 'success' : 'error';
    this.emitShared('sh-toast', { type: type, message: message });
  }
  render() {
    const type = this.getAttribute('type') === 'success' ? 'success' : 'error';
    const message = this.getAttribute('message') || '';
    const css = hostCss + ' .toast{padding:var(--sh-spacing-md);border-radius:var(--sh-radius-md);border:1px solid var(--sh-color-border);font-size:var(--sh-font-size-sm);box-shadow:var(--sh-shadow-md);} .toast[data-type="error"]{background:var(--sh-color-error-bg);color:var(--sh-color-error);} .toast[data-type="success"]{background:var(--sh-color-success-bg);color:var(--sh-color-success);}';
    const html = message ? '<div class="toast" role="alert" data-type="' + escapeHtml(type) + '">' + escapeHtml(message) + '</div>' : '';
    this.renderShadow(css, html);
  }
}

class ShButton extends TKSharedElement {
  static get observedAttributes() { return ['label', 'type', 'disabled', 'loading']; }
  connectedCallback() { this.render(); }
  attributeChangedCallback() { if (this.shadowRoot) this.render(); }
  render() {
    const label = this.getAttribute('label') || '';
    const rawType = this.getAttribute('type') || 'button';
    const type = rawType === 'submit' ? 'submit' : 'button';
    const disabled = this.hasAttribute('disabled');
    const loading = this.hasAttribute('loading');
    const isDisabled = disabled || loading;
    const css = hostCss + ' button{font:inherit;font-size:var(--sh-font-size-base);font-weight:var(--sh-font-weight-semibold);background:var(--sh-color-primary);color:#fff;border:0;border-radius:var(--sh-radius-md);padding:var(--sh-spacing-sm) var(--sh-spacing-lg);cursor:pointer;display:inline-flex;align-items:center;gap:var(--sh-spacing-sm);min-height:44px;} button:hover:not(:disabled){background:var(--sh-color-primary-hover);} button:disabled{opacity:.6;cursor:not-allowed;} button:focus-visible{outline:2px solid var(--sh-color-primary);outline-offset:2px;} .spinner{width:16px;height:16px;border:2px solid rgba(255,255,255,.4);border-top-color:#fff;border-radius:50%;animation:spin 0.8s linear infinite;} @keyframes spin{to{transform:rotate(360deg);}}';
    const html = '<button type="' + escapeHtml(type) + '"' + (isDisabled ? ' disabled' : '') + (loading ? ' aria-busy="true"' : '') + '>' + (loading ? '<span class="spinner" aria-hidden="true"></span>' : '') + '<span>' + escapeHtml(label) + '</span></button>';
    this.renderShadow(css, html);
  }
}

customElements.define('sh-header', ShHeader);
customElements.define('sh-phase-banner', ShPhaseBanner);
customElements.define('sh-countdown', ShCountdown);
customElements.define('sh-toast', ShToast);
customElements.define('sh-button', ShButton);
