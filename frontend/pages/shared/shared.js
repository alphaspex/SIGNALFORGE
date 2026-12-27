class TKSharedElement extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }
  renderShadow(css, html) {
    const style = document.createElement('style');
    style.textContent = ':host{box-sizing:border-box;font-family:var(--sh-font-family);font-size:var(--sh-font-size);color:var(--sh-text)}:host *, :host *::before, :host *::after{box-sizing:border-box}' + css;
    const wrap = document.createElement('div');
    wrap.innerHTML = html;
    this.shadowRoot.textContent = '';
    this.shadowRoot.appendChild(style);
    this.shadowRoot.appendChild(wrap);
  }
  emitShared(eventName, detail) {
    this.dispatchEvent(new CustomEvent(eventName, { bubbles: true, composed: true, detail: detail || {} }));
  }
  esc(value) {
    return String(value == null ? '' : value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
}

class ShAppShell extends TKSharedElement {
  static get observedAttributes() { return ['theme', 'density']; }
  connectedCallback() {
    this.renderShadow(
      ':host{display:block;min-height:100vh;background:var(--sh-bg)}' +
      '.shell{display:grid;grid-template-columns:var(--sh-sidebar-width) minmax(0,1fr);min-height:100vh}' +
      ':host([density="compact"]) .shell{--sh-spacing:8px}' +
      '.sidebar{background:var(--sh-surface);border-right:1px solid var(--sh-border);min-height:100vh}' +
      '.main{display:flex;flex-direction:column;min-width:0}' +
      '.topbar{background:var(--sh-surface);border-bottom:1px solid var(--sh-border);min-height:var(--sh-topbar-height)}' +
      '.content{flex:1;padding:var(--sh-spacing);min-width:0}' +
      '.toast-area{position:fixed;right:var(--sh-spacing);bottom:var(--sh-spacing);z-index:50}' +
      '@media (max-width:760px){.shell{grid-template-columns:1fr}.sidebar{min-height:auto;border-right:0;border-bottom:1px solid var(--sh-border)}}',
      '<div class="shell"><aside class="sidebar" aria-label="Sidebar"><slot name="sidebar"></slot></aside><div class="main"><div class="topbar"><slot name="topbar"></slot></div><main class="content"><slot></slot></main></div></div><div class="toast-area"><slot name="toast-host"></slot></div>'
    );
    this._onClick = (event) => {
      const target = event.target;
      if (!target || typeof target.closest !== 'function') return;
      if (target.closest('sh-sidebar, sh-topbar, sh-metric-card')) return;
      const el = target.closest('[data-page]');
      if (el) this.emitShared('sh-navigate', { page: el.getAttribute('data-page') || 'dashboard' });
    };
    this.addEventListener('click', this._onClick);
  }
  disconnectedCallback() { if (this._onClick) this.removeEventListener('click', this._onClick); }
  navigate(page) { this.emitShared('sh-navigate', { page: String(page || 'dashboard') }); }
  showToast(message, type) {
    this.emitShared('sh-toast', { message: String(message || ''), type: String(type || 'info') });
    const host = this.querySelector('sh-toast-host');
    if (host && typeof host.showToast === 'function') host.showToast(message, type);
  }
}

class ShSidebar extends TKSharedElement {
  static get observedAttributes() { return ['active-page', 'collapsed']; }
  connectedCallback() {
    this.renderShadow(
      ':host{display:block;height:100%;background:var(--sh-surface);color:var(--sh-text)}' +
      'nav{display:flex;flex-direction:column;gap:var(--sh-spacing-sm);padding:var(--sh-spacing);height:100%}' +
      '.footer{margin-top:auto;padding-top:var(--sh-spacing);border-top:1px solid var(--sh-border);color:var(--sh-text-muted)}' +
      ':host([collapsed="true"]) nav{padding:var(--sh-spacing-sm);align-items:center}' +
      ':host([collapsed="true"]) .footer{width:100%;text-align:center}',
      '<nav aria-label="Primary navigation"><slot></slot><div class="footer"><slot name="footer"></slot></div></nav>'
    );
    this._onClick = (event) => {
      const target = event.target;
      if (!target || typeof target.closest !== 'function') return;
      const el = target.closest('[data-page]');
      if (el) this.emitShared('sh-navigate', { page: el.getAttribute('data-page') || 'dashboard' });
    };
    this.addEventListener('click', this._onClick);
  }
  disconnectedCallback() { if (this._onClick) this.removeEventListener('click', this._onClick); }
  navigate(page) { this.emitShared('sh-navigate', { page: String(page || 'dashboard') }); }
}

class ShTopbar extends TKSharedElement {
  static get observedAttributes() { return ['theme', 'query', 'health-status', 'agent-profile']; }
  connectedCallback() {
    const theme = this.getAttribute('theme') || 'dark';
    const query = this.getAttribute('query') || '';
    const health = this.getAttribute('health-status') || '';
    const profile = this.getAttribute('agent-profile') || '';
    this.renderShadow(
      ':host{display:block;background:var(--sh-surface);color:var(--sh-text)}' +
      '.bar{display:flex;align-items:center;gap:var(--sh-spacing-sm);flex-wrap:wrap;min-height:var(--sh-topbar-height);padding:0 var(--sh-spacing)}' +
      'button{font:inherit;color:var(--sh-text);background:var(--sh-surface-2);border:1px solid var(--sh-border);border-radius:var(--sh-radius-sm);padding:6px 12px;cursor:pointer}' +
      'button:hover{border-color:var(--sh-accent)}button:focus-visible,input:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}' +
      '.primary{background:var(--sh-accent);color:var(--sh-accent-text);border-color:var(--sh-accent)}' +
      '.search{flex:1 1 180px;max-width:420px;display:flex}' +
      'input{width:100%;font:inherit;color:var(--sh-text);background:var(--sh-surface-2);border:1px solid var(--sh-border);border-radius:var(--sh-radius-sm);padding:6px 10px}' +
      '.spacer{flex:1}.status{display:inline-flex;align-items:center;gap:6px;color:var(--sh-text-muted)}' +
      '.dot{width:9px;height:9px;border-radius:50%;background:var(--sh-text-muted);display:inline-block}' +
      '.dot.ok{background:var(--sh-success)}.dot.warn{background:var(--sh-warning)}.dot.bad{background:var(--sh-danger)}' +
      '.profile{color:var(--sh-text-muted)}' +
      '@media (max-width:640px){.bar{padding:8px var(--sh-spacing-sm)}.search{order:5;flex-basis:100%;max-width:none}}',
      '<header class="bar">' +
      '<button type="button" data-action="home" aria-label="Go to dashboard">Dashboard</button>' +
      '<div class="search"><input type="search" aria-label="Global search" placeholder="Search..." value="' + this.esc(query) + '"></div>' +
      '<span class="status"><span class="dot" aria-hidden="true"></span><span class="health-text">' + this.esc(health) + '</span></span>' +
      '<span class="profile">' + this.esc(profile) + '</span>' +
      '<span class="spacer"></span>' +
      '<slot name="actions"></slot>' +
      '<button type="button" data-action="theme" aria-label="Toggle theme">' + this.esc(theme === 'light' ? 'Dark' : 'Light') + '</button>' +
      '<button type="button" data-action="refresh">Refresh</button>' +
      '<button type="button" data-action="new-task" class="primary">New Task</button>' +
      '</header>'
    );
    const root = this.shadowRoot;
    const input = root.querySelector('input');
    input.addEventListener('input', () => { this.emitShared('sh-global-search', { query: input.value }); });
    input.addEventListener('search', () => { this.emitShared('sh-global-search', { query: input.value }); });
    root.addEventListener('click', (event) => {
      const btn = event.target.closest ? event.target.closest('[data-action]') : null;
      if (!btn) return;
      const action = btn.getAttribute('data-action');
      if (action === 'home') this.emitShared('sh-navigate', { page: 'dashboard' });
      if (action === 'theme') {
        const next = (this.getAttribute('theme') || 'dark') === 'light' ? 'dark' : 'light';
        this.emitShared('sh-theme-change', { theme: next });
      }
      if (action === 'refresh') this.emitShared('sh-refresh-data', {});
      if (action === 'new-task') this.emitShared('sh-open-new-task', {});
    });
    this._sync();
  }
  attributeChangedCallback() { if (this.shadowRoot) this._sync(); }
  _sync() {
    const root = this.shadowRoot;
    if (!root) return;
    const health = this.getAttribute('health-status') || '';
    const dot = root.querySelector('.dot');
    const healthText = root.querySelector('.health-text');
    if (dot) {
      dot.className = 'dot' + (/ok|healthy|up|success/i.test(health) ? ' ok' : /warn|degrad/i.test(health) ? ' warn' : /bad|down|error|fail/i.test(health) ? ' bad' : '');
    }
    if (healthText) healthText.textContent = health;
    const profile = root.querySelector('.profile');
    if (profile) profile.textContent = this.getAttribute('agent-profile') || '';
    const themeBtn = root.querySelector('[data-action="theme"]');
    if (themeBtn) themeBtn.textContent = (this.getAttribute('theme') || 'dark') === 'light' ? 'Dark' : 'Light';
    const input = root.querySelector('input');
    if (input && document.activeElement !== input && this.shadowRoot.activeElement !== input) {
      const q = this.getAttribute('query') || '';
      if (input.value !== q) input.value = q;
    }
  }
}

class ShMetricCard extends TKSharedElement {
  static get observedAttributes() { return ['title', 'value', 'label', 'page']; }
  connectedCallback() {
    this.renderShadow(
      ':host{display:block}' +
      '.card{background:var(--sh-surface);border:1px solid var(--sh-border);border-radius:var(--sh-radius);padding:var(--sh-spacing);box-shadow:var(--sh-shadow);height:100%}' +
      '.card.clickable{cursor:pointer}.card.clickable:hover{border-color:var(--sh-accent)}' +
      '.card:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}' +
      '.title{color:var(--sh-text-muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em;margin:0 0 var(--sh-spacing-sm)}' +
      '.value{font-size:28px;font-weight:700;line-height:1.1;margin:0}' +
      '.label{color:var(--sh-text-muted);margin:var(--sh-spacing-sm) 0 0}',
      '<article class="card" tabindex="0" role="button" aria-label="Metric card"><h3 class="title"></h3><p class="value"></p><p class="label"></p><slot></slot></article>'
    );
    this._sync();
    const card = this.shadowRoot.querySelector('.card');
    const activate = () => {
      const page = this.getAttribute('page');
      if (page) this.emitShared('sh-navigate', { page: String(page) });
    };
    card.addEventListener('click', activate);
    card.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); activate(); }
    });
  }
  attributeChangedCallback() { if (this.shadowRoot) this._sync(); }
  _sync() {
    const root = this.shadowRoot;
    if (!root) return;
    const setText = (sel, val) => { const el = root.querySelector(sel); if (el) el.textContent = val || ''; };
    setText('.title', this.getAttribute('title'));
    setText('.value', this.getAttribute('value'));
    setText('.label', this.getAttribute('label'));
    const card = root.querySelector('.card');
    if (card) {
      const hasPage = !!this.getAttribute('page');
      card.classList.toggle('clickable', hasPage);
      if (hasPage) card.setAttribute('tabindex', '0'); else card.removeAttribute('tabindex');
    }
  }
}

class ShToastHost extends TKSharedElement {
  connectedCallback() {
    this.renderShadow(
      ':host{display:block}' +
      '.stack{display:flex;flex-direction:column;gap:var(--sh-spacing-sm);min-width:240px;max-width:360px}' +
      '.toast{display:flex;gap:var(--sh-spacing-sm);align-items:flex-start;background:var(--sh-surface-2);color:var(--sh-text);border:1px solid var(--sh-border);border-left:4px solid var(--sh-accent);border-radius:var(--sh-radius-sm);padding:10px 12px;box-shadow:var(--sh-shadow)}' +
      '.toast.success{border-left-color:var(--sh-success)}.toast.warning{border-left-color:var(--sh-warning)}.toast.error,.toast.danger{border-left-color:var(--sh-danger)}' +
      '.msg{flex:1;overflow-wrap:anywhere}.close{font:inherit;background:transparent;border:0;color:var(--sh-text-muted);cursor:pointer;padding:0 2px}' +
      '.close:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}',
      '<div class="stack" aria-live="polite" aria-atomic="false"></div>'
    );
  }
  showToast(message, type) {
    const msg = String(message || '');
    const tp = String(type || 'info');
    this.emitShared('sh-toast', { message: msg, type: tp });
    const stack = this.shadowRoot.querySelector('.stack');
    if (!stack) return;
    const toast = document.createElement('div');
    toast.className = 'toast ' + tp;
    toast.setAttribute('role', 'status');
    const span = document.createElement('span');
    span.className = 'msg';
    span.textContent = msg;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'close';
    btn.setAttribute('aria-label', 'Dismiss notification');
    btn.textContent = '\u00d7';
    btn.addEventListener('click', () => { toast.remove(); });
    toast.appendChild(span);
    toast.appendChild(btn);
    stack.appendChild(toast);
    setTimeout(() => { if (toast.parentNode) toast.remove(); }, 4000);
  }
}

customElements.define('sh-app-shell', ShAppShell);
customElements.define('sh-sidebar', ShSidebar);
customElements.define('sh-topbar', ShTopbar);
customElements.define('sh-metric-card', ShMetricCard);
customElements.define('sh-toast-host', ShToastHost);
