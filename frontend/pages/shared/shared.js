(function () {
class TKSharedElement extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: 'open' }); }
  renderShadow(css, html) {
    const style = document.createElement('style');
    style.textContent = ':host{box-sizing:border-box;max-width:100%;min-width:0;width:100%;font-family:var(--sh-font-family);font-size:var(--sh-font-size);color:var(--sh-text)}:host *, :host *::before, :host *::after{box-sizing:border-box;max-width:100%}button:focus-visible,input:focus-visible,select:focus-visible,[tabindex]:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}' + css;
    const wrap = document.createElement('div');
    wrap.innerHTML = html;
    this.shadowRoot.textContent = '';
    this.shadowRoot.appendChild(style);
    this.shadowRoot.appendChild(wrap);
  }
  emitShared(eventName, detail) { this.dispatchEvent(new CustomEvent(eventName, { bubbles: true, composed: true, cancelable: true, detail: detail || {} })); }
  esc(v) { return String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
}
const LIGHT_CSS = ':host([theme="light"]){--sh-bg:#f4f6fa;--sh-surface:#ffffff;--sh-surface-2:#eef1f6;--sh-border:#c9d1de;--sh-text:#17202e;--sh-text-muted:#4d5a6e;--sh-shadow:0 8px 24px rgba(20,30,50,.14)}';
const DENSITY_CSS = ':host([density="compact"]){--sh-spacing:8px;--sh-spacing-sm:4px}';

class ShAppShell extends TKSharedElement {
  static get observedAttributes() { return ['theme', 'density']; }
  connectedCallback() {
    this.renderShadow(
      ':host{display:block;width:100%;max-width:100%;min-width:0;min-height:100vh;background:var(--sh-bg);color:var(--sh-text)}' + LIGHT_CSS + DENSITY_CSS +
      '.shell{display:grid;grid-template-columns:minmax(0,min(var(--sh-sidebar-width),35%)) minmax(0,1fr);width:100%;max-width:100%;min-height:100vh;min-width:0}' +
      '.shell.sidebar-collapsed{grid-template-columns:minmax(0,min(64px,20%)) minmax(0,1fr)}' +
      '.sidebar{background:var(--sh-surface);border-right:1px solid var(--sh-border);min-height:100vh;min-width:0;max-width:100%;width:100%;overflow:hidden;position:static}' +
      '.main{display:flex;flex-direction:column;flex:1 1 auto;min-width:0;max-width:100%;width:100%;position:static}' +
      '.topbar{background:var(--sh-surface);border-bottom:1px solid var(--sh-border);min-height:var(--sh-topbar-height);min-width:0;max-width:100%;width:100%;position:sticky;top:0}' +
      '.content{flex:1 1 auto;padding:var(--sh-spacing);min-width:0;max-width:100%;width:100%}' +
      '.toast-area{position:static;pointer-events:none;display:flex;justify-content:flex-end;width:100%;max-width:100%;min-width:0;padding:var(--sh-spacing-sm)}' +
      '@media (max-width:768px){.shell{grid-template-columns:minmax(0,min(var(--sh-sidebar-width),80%)) minmax(0,1fr)}.shell.sidebar-collapsed{grid-template-columns:0 minmax(0,1fr)}.sidebar{overflow:hidden}.content{padding:var(--sh-spacing-sm)}}',
      '<div class="shell"><aside class="sidebar" aria-label="Sidebar"><slot name="sidebar"></slot></aside><div class="main"><div class="topbar"><slot name="topbar"></slot></div><main class="content"><slot></slot></main></div></div><div class="toast-area"><slot name="toast-host"></slot></div>'
    );
    if (!this._onClick) {
      this._onClick = (event) => {
        const t = event.target; if (!t || typeof t.closest !== 'function') return;
        if (t.closest('sh-topbar') || t.closest('sh-metric-card')) return;
        const el = t.closest('[data-page]');
        if (el && !(el.tagName && el.tagName.indexOf('SH-') === 0)) { this.emitShared('sh-navigate', { page: el.getAttribute('data-page') || 'dashboard' }); this.closeMobile(); }
      };
      this._onKey = (event) => { if (event.key === 'Escape') this.closeMobile(); };
    }
    this.addEventListener('click', this._onClick);
    if (this.ownerDocument) this.ownerDocument.addEventListener('keydown', this._onKey);
    const sb = this.querySelector('sh-sidebar');
    if (sb && !this._observer && typeof MutationObserver !== 'undefined') {
      this._observer = new MutationObserver(() => this._sync());
      this._observer.observe(sb, { attributes: true, attributeFilter: ['collapsed'] });
    }
    this._sync();
  }
  disconnectedCallback() {
    if (this._onClick) this.removeEventListener('click', this._onClick);
    if (this.ownerDocument && this._onKey) this.ownerDocument.removeEventListener('keydown', this._onKey);
    if (this._observer) { this._observer.disconnect(); this._observer = null; }
  }
  attributeChangedCallback() {}
  _isMobile() { const v = this.ownerDocument && this.ownerDocument.defaultView; return !!(v && v.matchMedia && v.matchMedia('(max-width:768px)').matches); }
  _sidebar() { return this.querySelector('sh-sidebar'); }
  _sync() {
    const s = this.shadowRoot && this.shadowRoot.querySelector('.shell'); if (!s) return;
    const sb = this._sidebar();
    const collapsed = !!(sb && sb.getAttribute('collapsed') === 'true');
    s.classList.toggle('sidebar-collapsed', collapsed);
    if (sb) { if (collapsed && this._isMobile()) sb.setAttribute('aria-hidden', 'true'); else sb.removeAttribute('aria-hidden'); }
    const tb = this.querySelector('sh-topbar'); if (tb && typeof tb._sync === 'function') tb._sync();
  }
  toggleMobile() {
    const sb = this._sidebar();
    if (sb) sb.setAttribute('collapsed', sb.getAttribute('collapsed') === 'true' ? 'false' : 'true');
    this._sync();
    return !!(sb && sb.getAttribute('collapsed') !== 'true');
  }
  openMobile() { const sb = this._sidebar(); if (sb) sb.setAttribute('collapsed', 'false'); this._sync(); }
  closeMobile() { if (!this._isMobile()) return; const sb = this._sidebar(); if (sb && sb.getAttribute('collapsed') === 'true') return; if (sb) sb.setAttribute('collapsed', 'true'); this._sync(); }
  navigate(page) { this.emitShared('sh-navigate', { page: String(page || 'dashboard') }); this.closeMobile(); }
  showToast(message, type) { this.emitShared('sh-toast', { message: String(message || ''), type: String(type || 'info') }); const h = this.querySelector('sh-toast-host'); if (h && typeof h.showToast === 'function') h.showToast(message, type); }
}

class ShSidebar extends TKSharedElement {
  static get observedAttributes() { return ['active-page', 'collapsed']; }
  connectedCallback() {
    const pages = [['dashboard','Dashboard'],['tasks','Tasks'],['run-log','Run Log'],['notes','Notes'],['artifacts','Artifacts'],['settings','Settings']];
    const btns = pages.map((p) => '<button type="button" class="nav-item" data-page="' + p[0] + '" aria-label="' + p[1] + '"><span class="nav-label">' + p[1] + '</span></button>').join('');
    this.renderShadow(
      ':host{display:block;width:100%;max-width:100%;min-width:0;height:100%;background:var(--sh-surface);color:var(--sh-text);position:static}' +
      'nav{display:flex;flex-direction:column;flex-wrap:wrap;gap:var(--sh-spacing-sm);padding:var(--sh-spacing);height:100%;width:100%;max-width:100%;min-width:0}' +
      '.nav-item{font:inherit;text-align:left;color:var(--sh-text);background:transparent;border:1px solid transparent;border-radius:var(--sh-radius-sm);padding:8px 10px;cursor:pointer;width:100%;max-width:100%;min-width:0;min-height:44px;overflow-wrap:anywhere;white-space:normal}' +
      '.nav-item:hover{background:var(--sh-surface-2);border-color:var(--sh-border)}' +
      '.nav-item.active{background:var(--sh-accent);color:var(--sh-accent-text)}' +
      '.nav-item:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}' +
      '.footer{margin-top:auto;padding-top:var(--sh-spacing);border-top:1px solid var(--sh-border);color:var(--sh-text-muted);width:100%;max-width:100%;min-width:0;overflow-wrap:anywhere}' +
      ':host([collapsed="true"]) nav{padding:var(--sh-spacing-sm);align-items:center}' +
      ':host([collapsed="true"]) .nav-label{display:none}' +
      ':host([collapsed="true"]) .nav-item{text-align:center}' +
      ':host([collapsed="true"]) .footer{width:100%;max-width:100%;text-align:center}' +
      '@media (max-width:768px){:host{width:100%;max-width:100%}nav{padding:var(--sh-spacing-sm);flex-wrap:wrap}.nav-item{min-height:44px;width:100%;white-space:normal;overflow-wrap:anywhere}:host([collapsed="true"]){visibility:hidden;pointer-events:none;transform:translateX(-105%)}:host(:not([collapsed="true"])){visibility:visible;pointer-events:auto;transform:none}}',
      '<nav aria-label="Primary navigation">' + btns + '<slot></slot><div class="footer"><slot name="footer"></slot></div></nav>'
    );
    this._sync();
    if (!this._onShadowClick) {
      this._onShadowClick = (event) => {
        const btn = event.target.closest ? event.target.closest('[data-page]') : null; if (!btn) return;
        this.emitShared('sh-navigate', { page: btn.getAttribute('data-page') || 'dashboard' });
        const shell = this.closest('sh-app-shell'); if (shell && typeof shell.closeMobile === 'function') shell.closeMobile();
      };
      this._onLightClick = (event) => {
        const t = event.target; if (!t || typeof t.closest !== 'function') return;
        if (t.closest('sh-topbar, sh-metric-card')) return;
        const el = t.closest('[data-page]'); if (!el) return;
        if (el.tagName && el.tagName.indexOf('SH-') === 0) return;
        this.emitShared('sh-navigate', { page: el.getAttribute('data-page') || 'dashboard' });
        const shell = this.closest('sh-app-shell'); if (shell && typeof shell.closeMobile === 'function') shell.closeMobile();
      };
    }
    this.shadowRoot.addEventListener('click', this._onShadowClick);
    this.addEventListener('click', this._onLightClick);
  }
  disconnectedCallback() {
    if (this._onShadowClick && this.shadowRoot) this.shadowRoot.removeEventListener('click', this._onShadowClick);
    if (this._onLightClick) this.removeEventListener('click', this._onLightClick);
  }
  attributeChangedCallback() { if (this.shadowRoot) this._sync(); }
  _sync() {
    const root = this.shadowRoot; if (!root) return;
    const active = this.getAttribute('active-page') || '';
    root.querySelectorAll('[data-page]').forEach((b) => { const on = b.getAttribute('data-page') === active; b.classList.toggle('active', on); if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); });
  }
  navigate(page) { this.emitShared('sh-navigate', { page: String(page || 'dashboard') }); const s = this.closest('sh-app-shell'); if (s && s.closeMobile) s.closeMobile(); }
}

class ShTopbar extends TKSharedElement {
  static get observedAttributes() { return ['theme', 'query', 'health-status', 'agent-profile']; }
  connectedCallback() {
    const theme = this.getAttribute('theme') || 'dark'; const query = this.getAttribute('query') || ''; const health = this.getAttribute('health-status') || ''; const profile = this.getAttribute('agent-profile') || '';
    this.renderShadow(
      ':host{display:block;width:100%;max-width:100%;min-width:0;background:var(--sh-surface);color:var(--sh-text);position:static}' + LIGHT_CSS +
      '.bar{display:flex;align-items:center;gap:var(--sh-spacing-sm);flex-wrap:wrap;width:100%;max-width:100%;min-height:var(--sh-topbar-height);padding:0 var(--sh-spacing);min-width:0}' +
      'button{font:inherit;color:var(--sh-text);background:var(--sh-surface-2);border:1px solid var(--sh-border);border-radius:var(--sh-radius-sm);padding:6px 12px;cursor:pointer;flex:0 1 auto;min-width:0;max-width:100%;min-height:44px;overflow-wrap:anywhere}' +
      'button:hover{border-color:var(--sh-accent)}button:focus-visible,input:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}' +
      '.primary{background:var(--sh-accent);color:var(--sh-accent-text);border-color:var(--sh-accent)}' +
      '.search{flex:1 1 30%;max-width:100%;display:flex;min-width:0}' +
      'input{width:100%;max-width:100%;min-width:0;min-height:44px;font:inherit;color:var(--sh-text);background:var(--sh-surface-2);border:1px solid var(--sh-border);border-radius:var(--sh-radius-sm);padding:6px 10px}' +
      '.spacer{flex:1 1 auto;min-width:0}.status{display:inline-flex;align-items:center;gap:6px;color:var(--sh-text-muted);flex:1 1 auto;min-width:0;max-width:100%;overflow-wrap:anywhere}' +
      '.dot{width:9px;height:9px;border-radius:50%;background:var(--sh-text-muted);display:inline-block;flex:0 0 auto}' +
      '.dot.ok{background:var(--sh-success)}.dot.warn{background:var(--sh-warning)}.dot.bad{background:var(--sh-danger)}' +
      '.profile{color:var(--sh-text-muted);flex:1 1 auto;min-width:0;max-width:100%;overflow-wrap:anywhere}' +
      '.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}' +
      '@media (max-width:768px){.bar{padding:8px var(--sh-spacing-sm);flex-wrap:wrap}button{min-height:44px;flex:1 1 40%}input{min-height:44px}.search{order:5;flex:1 1 100%;max-width:100%}.status,.profile{flex:1 1 45%}}',
      '<header class="bar">' +
      '<button type="button" data-action="menu" aria-label="Toggle navigation menu" aria-expanded="true">\u2630</button>' +
      '<button type="button" data-action="home" aria-label="Go to dashboard">Dashboard</button>' +
      '<div class="search"><label class="sr-only" for="global-search">Global search</label><input id="global-search" type="search" aria-label="Global search" placeholder="Search..." value="' + this.esc(query) + '"></div>' +
      '<span class="status"><span class="dot" aria-hidden="true"></span><span class="health-text">' + this.esc(health) + '</span></span>' +
      '<span class="profile">' + this.esc(profile) + '</span>' +
      '<span class="spacer"></span>' +
      '<slot name="actions"></slot>' +
      '<button type="button" data-action="settings" aria-label="Open settings">Settings</button>' +
      '<button type="button" data-action="theme" aria-label="Toggle theme">' + this.esc(theme) + '</button>' +
      '<button type="button" data-action="refresh" aria-label="Refresh data">Refresh</button>' +
      '<button type="button" data-action="new-task" class="primary" aria-label="New task">New Task</button>' +
      '</header>'
    );
    const root = this.shadowRoot; const input = root.querySelector('input');
    if (!this._onInput) {
      this._onInput = () => { this.emitShared('sh-global-search', { query: input.value }); };
      this._onSearch = () => { this.emitShared('sh-global-search', { query: input.value }); };
      this._onKeyInput = (e) => { if (e.key === 'Enter') { e.preventDefault(); this.emitShared('sh-global-search', { query: input.value }); } };
      this._onClick = (event) => {
        const btn = event.target.closest ? event.target.closest('[data-action]') : null; if (!btn) return;
        const action = btn.getAttribute('data-action');
        if (action === 'menu') {
          const shell = this.closest('sh-app-shell');
          if (shell && typeof shell.toggleMobile === 'function') shell.toggleMobile();
          else { const sb = this.ownerDocument.querySelector('sh-sidebar'); if (sb) sb.setAttribute('collapsed', sb.getAttribute('collapsed') === 'true' ? 'false' : 'true'); }
          this._sync();
        }
        if (action === 'home') this.emitShared('sh-navigate', { page: 'dashboard' });
        if (action === 'settings') this.emitShared('sh-navigate', { page: 'settings' });
        if (action === 'theme') { const order = ['light','dark','system']; const cur = this.getAttribute('theme') || 'dark'; const next = order[(order.indexOf(cur) + 1) % order.length] || 'dark'; this.emitShared('sh-theme-change', { theme: next }); }
        if (action === 'refresh') this.emitShared('sh-refresh-data', {});
        if (action === 'new-task') this.emitShared('sh-open-new-task', {});
      };
      this._onDocKey = (event) => {
        const key = event.key || '';
        const mod = event.ctrlKey || event.metaKey;
        if (mod && (key === 'k' || key === 'K')) { event.preventDefault(); const inp = this.shadowRoot.querySelector('input'); if (inp) { inp.focus(); inp.select(); } return; }
        if (mod && event.altKey && (key === 'n' || key === 'N')) { event.preventDefault(); this.emitShared('sh-open-new-task', {}); return; }
        if (key === 'Escape') { const shell = this.closest('sh-app-shell'); if (shell && shell.closeMobile) shell.closeMobile(); const inp = this.shadowRoot.querySelector('input'); if (inp && this.shadowRoot.activeElement === inp) inp.blur(); this._sync(); return; }
        if (key === '/' && !mod && !event.altKey) {
          const t = event.target; const tag = t && t.tagName ? String(t.tagName).toUpperCase() : '';
          const typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable);
          if (!typing) { event.preventDefault(); const inp = this.shadowRoot.querySelector('input'); if (inp) inp.focus(); }
        }
      };
    }
    input.addEventListener('input', this._onInput);
    input.addEventListener('search', this._onSearch);
    input.addEventListener('keydown', this._onKeyInput);
    root.addEventListener('click', this._onClick);
    if (this.ownerDocument) this.ownerDocument.addEventListener('keydown', this._onDocKey);
    this._sync();
  }
  disconnectedCallback() {
    const root = this.shadowRoot; if (!root) return;
    const input = root.querySelector('input');
    if (input && this._onInput) { input.removeEventListener('input', this._onInput); input.removeEventListener('search', this._onSearch); input.removeEventListener('keydown', this._onKeyInput); }
    if (this._onClick) root.removeEventListener('click', this._onClick);
    if (this.ownerDocument && this._onDocKey) this.ownerDocument.removeEventListener('keydown', this._onDocKey);
  }
  attributeChangedCallback() { if (this.shadowRoot) this._sync(); }
  _sync() {
    const root = this.shadowRoot; if (!root) return;
    const health = this.getAttribute('health-status') || '';
    const dot = root.querySelector('.dot'); const healthText = root.querySelector('.health-text');
    if (dot) dot.className = 'dot' + (/ok|healthy|up|success/i.test(health) ? ' ok' : /warn|degrad/i.test(health) ? ' warn' : /bad|down|error|fail/i.test(health) ? ' bad' : '');
    if (healthText) healthText.textContent = health;
    const profile = root.querySelector('.profile'); if (profile) profile.textContent = this.getAttribute('agent-profile') || '';
    const themeBtn = root.querySelector('[data-action="theme"]'); if (themeBtn) themeBtn.textContent = this.getAttribute('theme') || 'dark';
    const menuBtn = root.querySelector('[data-action="menu"]');
    if (menuBtn) { const shell = this.closest('sh-app-shell'); const sb = shell ? shell.querySelector('sh-sidebar') : (this.ownerDocument ? this.ownerDocument.querySelector('sh-sidebar') : null); const collapsed = !!(sb && sb.getAttribute('collapsed') === 'true'); menuBtn.setAttribute('aria-expanded', String(!collapsed)); }
    const input = root.querySelector('input');
    if (input && root.activeElement !== input) { const q = this.getAttribute('query') || ''; if (input.value !== q) input.value = q; }
  }
}

class ShMetricCard extends TKSharedElement {
  static get observedAttributes() { return ['title', 'value', 'label', 'page']; }
  connectedCallback() {
    this.renderShadow(
      ':host{display:block;flex:1 1 22%;min-width:min(100%,180px);max-width:100%;width:100%}' +
      '.card{font:inherit;text-align:left;width:100%;max-width:100%;min-width:0;background:var(--sh-surface);color:var(--sh-text);border:1px solid var(--sh-border);border-radius:var(--sh-radius);padding:var(--sh-spacing);box-shadow:var(--sh-shadow);height:100%;cursor:pointer;display:block;overflow-wrap:anywhere}' +
      '.card:hover{border-color:var(--sh-accent)}' +
      '.card:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}' +
      '.title{color:var(--sh-text-muted);font-size:12px;text-transform:uppercase;letter-spacing:.04em;margin:0 0 var(--sh-spacing-sm);overflow-wrap:anywhere;min-width:0}' +
      '.value{font-size:28px;font-weight:700;line-height:1.1;margin:0;overflow-wrap:anywhere;min-width:0}' +
      '.label{color:var(--sh-text-muted);margin:var(--sh-spacing-sm) 0 0;overflow-wrap:anywhere;min-width:0}' +
      '@media (max-width:768px){:host{flex:1 1 100%;min-width:min(100%,180px);max-width:100%}}',
      '<button type="button" class="card" aria-label="Metric card"><h3 class="title"></h3><p class="value"></p><p class="label"></p><slot></slot></button>'
    );
    this._sync();
    if (!this._onActivate) {
      this._onActivate = () => { const page = this.getAttribute('page'); if (page) this.emitShared('sh-navigate', { page: String(page) }); };
      this._onKeyActivate = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this._onActivate(); } };
    }
    const card = this.shadowRoot.querySelector('.card');
    if (card) { card.addEventListener('click', this._onActivate); card.addEventListener('keydown', this._onKeyActivate); }
  }
  disconnectedCallback() { const c = this.shadowRoot && this.shadowRoot.querySelector('.card'); if (c && this._onActivate) { c.removeEventListener('click', this._onActivate); c.removeEventListener('keydown', this._onKeyActivate); } }
  attributeChangedCallback() { if (this.shadowRoot) this._sync(); }
  _sync() {
    const root = this.shadowRoot; if (!root) return;
    const setText = (sel, val) => { const el = root.querySelector(sel); if (el) el.textContent = val || ''; };
    setText('.title', this.getAttribute('title')); setText('.value', this.getAttribute('value')); setText('.label', this.getAttribute('label'));
    const card = root.querySelector('.card'); if (card) card.setAttribute('aria-label', (this.getAttribute('title') || 'Metric card') + (this.getAttribute('value') ? ': ' + this.getAttribute('value') : ''));
  }
}

class ShToastHost extends TKSharedElement {
  connectedCallback() {
      ':host{display:block;width:min(92%,420px);max-width:100%;min-width:0;pointer-events:none;position:static}' +
      '.stack{display:flex;flex-direction:column;flex-wrap:wrap;gap:var(--sh-spacing-sm);width:100%;max-width:100%;min-width:0;pointer-events:none}' +
      '.toast{display:flex;flex-wrap:wrap;gap:var(--sh-spacing-sm);align-items:flex-start;width:100%;max-width:100%;min-width:0;background:var(--sh-surface-2);color:var(--sh-text);border:1px solid var(--sh-border);border-left:4px solid var(--sh-accent);border-radius:var(--sh-radius-sm);padding:10px 12px;box-shadow:var(--sh-shadow);pointer-events:auto}' +
      '.toast.success{border-left-color:var(--sh-success)}.toast.warning{border-left-color:var(--sh-warning)}.toast.error,.toast.danger{border-left-color:var(--sh-danger)}' +
      '.msg{flex:1 1 auto;min-width:0;max-width:100%;overflow-wrap:anywhere}.close{font:inherit;background:transparent;border:0;color:var(--sh-text-muted);cursor:pointer;padding:0 2px;min-width:44px;min-height:44px;flex:0 0 auto;pointer-events:auto}' +
      '.close:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}',
      '.close:focus-visible{outline:2px solid var(--sh-accent);outline-offset:2px}',
      '<div class="stack" aria-live="polite" aria-atomic="false"></div>'
    );
  }
  showToast(message, type) {
    const msg = String(message || ''); const tp = String(type || 'info');
    this.emitShared('sh-toast', { message: msg, type: tp });
    const stack = this.shadowRoot.querySelector('.stack'); if (!stack) return;
    const toast = document.createElement('div'); toast.className = 'toast ' + tp; toast.setAttribute('role', 'status');
    const span = document.createElement('span'); span.className = 'msg'; span.textContent = msg;
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'close'; btn.setAttribute('aria-label', 'Dismiss notification'); btn.textContent = '\u00d7';
    btn.addEventListener('click', () => { toast.remove(); });
    toast.appendChild(span); toast.appendChild(btn); stack.appendChild(toast);
    setTimeout(() => { if (toast.parentNode) toast.remove(); }, 4000);
  }
}

if (!customElements.get('sh-app-shell')) customElements.define('sh-app-shell', ShAppShell);
if (!customElements.get('sh-sidebar')) customElements.define('sh-sidebar', ShSidebar);
if (!customElements.get('sh-topbar')) customElements.define('sh-topbar', ShTopbar);
if (!customElements.get('sh-metric-card')) customElements.define('sh-metric-card', ShMetricCard);
if (!customElements.get('sh-toast-host')) customElements.define('sh-toast-host', ShToastHost);
})();
