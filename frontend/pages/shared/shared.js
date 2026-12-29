class TKSharedElement extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }
}

const TK_DEFAULT_STATE = {
  auth_token: null,
  user_email: null,
  user_id: null,
  profile_filled: false
};
const TK_STORAGE_KEYS = {
  auth_token: 'tk_auth_token',
  user_email: 'tk_user_email',
  user_id: 'tk_user_id',
  profile_filled: 'tk_profile_filled'
};
const tkMemoryStore = {};

function tkFrameworkStore() {
  try {
    if (typeof __TK_SHARED_STATE__ !== 'undefined' && __TK_SHARED_STATE__) return __TK_SHARED_STATE__;
  } catch (e) {}
  try {
    if (typeof TKSharedState !== 'undefined' && TKSharedState) return TKSharedState;
  } catch (e) {}
  try {
    if (typeof __tkSharedState__ !== 'undefined' && __tkSharedState__) return __tkSharedState__;
  } catch (e) {}
  return null;
}

function tkReadState() {
  const state = {
    auth_token: TK_DEFAULT_STATE.auth_token,
    user_email: TK_DEFAULT_STATE.user_email,
    user_id: TK_DEFAULT_STATE.user_id,
    profile_filled: TK_DEFAULT_STATE.profile_filled
  };
  const store = tkFrameworkStore();
  try {
    if (store && typeof store.get === 'function') {
      Object.keys(TK_STORAGE_KEYS).forEach(function (name) {
        const value = store.get(name);
        if (value !== undefined) state[name] = value;
      });
      return state;
    }
    if (store && typeof store === 'object') {
      Object.keys(TK_STORAGE_KEYS).forEach(function (name) {
        if (name in store) state[name] = store[name];
      });
      return state;
    }
  } catch (e) {}
  Object.keys(TK_STORAGE_KEYS).forEach(function (name) {
    const key = TK_STORAGE_KEYS[name];
    if (key in tkMemoryStore) {
      const raw = tkMemoryStore[key];
      if (name === 'profile_filled') state[name] = raw === 'true' || raw === true;
      else state[name] = raw === 'null' ? null : raw;
    }
  });
  return state;
}

function tkWriteState(state) {
  const store = tkFrameworkStore();
  try {
    if (store && typeof store.set === 'function') {
      Object.keys(TK_STORAGE_KEYS).forEach(function (name) { store.set(name, state[name]); });
      return;
    }
    if (store && typeof store === 'object') {
      Object.keys(TK_STORAGE_KEYS).forEach(function (name) { store[name] = state[name]; });
      return;
    }
  } catch (e) {}
  Object.keys(TK_STORAGE_KEYS).forEach(function (name) {
    const key = TK_STORAGE_KEYS[name];
    const value = state[name];
    if (value === null || value === undefined) delete tkMemoryStore[key];
    else tkMemoryStore[key] = String(value);
  });
}

function tkMergeAndPersist(current, detail) {
  const next = {
    auth_token: current.auth_token,
    user_email: current.user_email,
    user_id: current.user_id,
    profile_filled: current.profile_filled
  };
  if (detail && typeof detail === 'object') {
    Object.keys(TK_STORAGE_KEYS).forEach(function (name) {
      if (name in detail) next[name] = detail[name];
    });
  }
  tkWriteState(next);
  return next;
}

class ShAppShell extends TKSharedElement {
  constructor() {
    super();
    this._sharedState = tkReadState();
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: grid;
          grid-template-rows: auto 1fr;
          width: var(--sh-shell-width);
          min-height: 100%;
          box-sizing: border-box;
          font-family: var(--sh-font-family);
          font-size: var(--sh-font-size-base);
          color: var(--sh-color-text);
          background: var(--sh-color-bg);
        }
        .topbar-zone { width: var(--sh-shell-width); box-sizing: border-box; }
        .main-zone {
          width: var(--sh-content-width);
          margin: 0 auto;
          padding: var(--sh-page-padding);
          box-sizing: border-box;
        }
        ::slotted(input), ::slotted(button), ::slotted(select), ::slotted(textarea) {
          width: var(--sh-field-width);
          max-width: 100%;
          padding: 3%;
          box-sizing: border-box;
          font-family: var(--sh-font-family);
          font-size: var(--sh-font-size-base);
        }
      </style>
      <header class="topbar-zone"><slot name="topbar"></slot></header>
      <main class="main-zone"><slot></slot></main>
    `;
  }
  connectedCallback() {
    this._sharedState = tkReadState();
  }
  dispatchAuthChanged(detail) {
    const flat = detail && typeof detail === 'object' ? detail : {};
    this._sharedState = tkMergeAndPersist(this._sharedState || tkReadState(), flat);
    this.dispatchEvent(new CustomEvent('sh-auth-changed', { bubbles: true, composed: true, detail: flat }));
  }
  dispatchProfileSaved(detail) {
    const flat = detail && typeof detail === 'object' ? detail : {};
    this._sharedState = tkMergeAndPersist(this._sharedState || tkReadState(), flat);
    this.dispatchEvent(new CustomEvent('sh-profile-saved', { bubbles: true, composed: true, detail: flat }));
  }
}

class ShTopbar extends TKSharedElement {
  static get observedAttributes() { return ['brand']; }
  constructor() {
    super();
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          position: sticky;
          top: 0;
          z-index: var(--sh-z-nav);
          width: var(--sh-shell-width);
          box-sizing: border-box;
          font-family: var(--sh-font-family);
          font-size: var(--sh-font-size-base);
          color: var(--sh-color-text);
          background: var(--sh-color-surface);
          border-bottom: thin solid var(--sh-color-border);
        }
        .bar {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: var(--sh-gap);
          width: var(--sh-content-width);
          margin: 0 auto;
          padding: 3% var(--sh-page-padding);
          box-sizing: border-box;
        }
        .brand { font-size: var(--sh-font-size-title); font-weight: 700; box-sizing: border-box; }
        .actions { display: flex; align-items: center; gap: var(--sh-gap); box-sizing: border-box; }
        ::slotted(button) {
          width: 100%;
          padding: 3%;
          box-sizing: border-box;
          font-family: var(--sh-font-family);
          font-size: var(--sh-font-size-base);
        }
      </style>
      <div class="bar">
        <span class="brand" part="brand"></span>
        <div class="actions"><slot></slot></div>
      </div>
    `;
    this._brandEl = this.shadowRoot.querySelector('.brand');
  }
  connectedCallback() { this._renderBrand(); }
  attributeChangedCallback() { this._renderBrand(); }
  _renderBrand() {
    if (!this._brandEl) return;
    const brand = this.getAttribute('brand');
    this._brandEl.textContent = brand === null || brand === '' ? 'Test' : brand;
  }
}

class ShAuthCard extends TKSharedElement {
  constructor() {
    super();
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          width: var(--sh-shell-width);
          box-sizing: border-box;
          font-family: var(--sh-font-family);
          font-size: var(--sh-font-size-base);
          color: var(--sh-color-text);
        }
        .card {
          width: var(--sh-card-width);
          margin: 0 auto;
          padding: var(--sh-card-padding);
          box-sizing: border-box;
          background: var(--sh-color-surface);
          border: thin solid var(--sh-color-border);
          border-radius: var(--sh-radius-card);
          display: flex;
          flex-direction: column;
          gap: var(--sh-gap);
        }
        .content { width: var(--sh-content-width); margin: 0 auto; box-sizing: border-box; }
        .title { font-size: var(--sh-font-size-title); font-weight: 700; box-sizing: border-box; }
        .footer { font-size: var(--sh-font-size-small); color: var(--sh-color-muted); box-sizing: border-box; }
        ::slotted(input), ::slotted(button), ::slotted(select), ::slotted(textarea) {
          width: 100%;
          max-width: 100%;
          padding: 3%;
          margin: 0 0 3% 0;
          box-sizing: border-box;
          font-family: var(--sh-font-family);
          font-size: var(--sh-font-size-base);
          border-radius: var(--sh-radius-card);
        }
        ::slotted(button) {
          background: var(--sh-color-primary);
          color: var(--sh-color-surface);
          border: thin solid var(--sh-color-primary);
          cursor: pointer;
        }
        ::slotted(button:hover) { background: var(--sh-color-primary-hover); }
        ::slotted(input), ::slotted(select), ::slotted(textarea) {
          background: var(--sh-color-surface);
          color: var(--sh-color-text);
          border: thin solid var(--sh-color-border);
        }
        @media (min-width: 48em) {
          .card { width: 44%; }
          .content { width: 72%; }
        }
      </style>
      <section class="card">
        <div class="title"><slot name="title"></slot></div>
        <div class="content"><slot></slot></div>
        <div class="footer"><slot name="footer"></slot></div>
      </section>
    `;
  }
}

class ShStatusMessage extends TKSharedElement {
  static get observedAttributes() { return ['kind', 'hidden']; }
  constructor() {
    super();
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          width: var(--sh-field-width);
          box-sizing: border-box;
          font-family: var(--sh-font-family);
          font-size: var(--sh-font-size-small);
          color: var(--sh-color-text);
        }
        :host([hidden]) { display: none; }
        .message {
          width: 100%;
          padding: 3%;
          box-sizing: border-box;
          border-radius: var(--sh-radius-card);
          border: thin solid var(--sh-color-border);
          background: var(--sh-color-surface);
        }
        :host([kind="error"]) .message {
          color: var(--sh-color-error);
          background: var(--sh-color-error-bg);
          border-color: var(--sh-color-error);
        }
        :host([kind="info"]) .message {
          color: var(--sh-color-text);
          background: var(--sh-color-surface);
        }
      </style>
      <div class="message"><slot></slot></div>
    `;
  }
  connectedCallback() { this._syncRole(); }
  attributeChangedCallback() { this._syncRole(); }
  _syncRole() {
    if (this.getAttribute('kind') === 'error') {
      this.setAttribute('role', 'alert');
    } else if (this.hasAttribute('role') && this.getAttribute('role') === 'alert') {
      this.removeAttribute('role');
    }
  }
}

if (!customElements.get('sh-app-shell')) customElements.define('sh-app-shell', ShAppShell);
if (!customElements.get('sh-topbar')) customElements.define('sh-topbar', ShTopbar);
if (!customElements.get('sh-auth-card')) customElements.define('sh-auth-card', ShAuthCard);
if (!customElements.get('sh-status-message')) customElements.define('sh-status-message', ShStatusMessage);
