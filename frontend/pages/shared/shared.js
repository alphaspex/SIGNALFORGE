class TKSharedElement extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }
  renderShadow(css, html) {
    const shadow = this.shadowRoot;
    shadow.innerHTML = `<style>${css}</style>${html}`;
  }
  emitShared(eventName, detail = {}) {
    this.dispatchEvent(new CustomEvent(eventName, {
      bubbles: true,
      composed: true,
      detail
    }));
  }
}

customElements.define('sh-app-shell', class extends TKSharedElement {
  static get observedAttributes() { return []; }
  connectedCallback() {
    const css = `
      :host {
        display: flex;
        flex-direction: column;
        min-height: 100vh;
        font-family: var(--sh-font-family);
        color: var(--sh-color-text);
        background: var(--sh-color-bg);
        box-sizing: border-box;
        margin: 0;
      }
      ::slotted([slot="header"]) {
        padding: var(--sh-space-4);
        border-bottom: 1px solid var(--sh-color-border);
        background: var(--sh-color-surface);
      }
      ::slotted([slot="main"]) {
        flex: 1;
        padding: var(--sh-space-4);
      }
      ::slotted([slot="footer"]) {
        padding: var(--sh-space-2);
        border-top: 1px solid var(--sh-color-border);
        background: var(--sh-color-surface);
      }
    `;
    const html = `
      <slot name="header"></slot>
      <slot name="main"></slot>
      <slot name="footer"></slot>
    `;
    this.renderShadow(css, html);
  }
});

customElements.define('sh-todo-list', class extends TKSharedElement {
  static get observedAttributes() { return ['todos']; }
  attributeChangedCallback() { this.render(); }
  connectedCallback() { this.render(); }
  get todos() {
    try { return JSON.parse(this.getAttribute('todos') || '[]'); }
    catch { return []; }
  }
  render() {
    const css = `
      :host {
        display: block;
        font-family: var(--sh-font-family);
        color: var(--sh-color-text);
        box-sizing: border-box;
      }
      .list {
        display: flex;
        flex-direction: column;
        gap: var(--sh-space-2);
      }
    `;
    const itemsHtml = this.todos.map(t => `
      <sh-todo-item
        id="${escapeHtml(t.id)}"
        title="${escapeHtml(t.title)}"
        done="${t.done}"
        created_at="${escapeHtml(t.created_at || '')}"
      ></sh-todo-item>
    `).join('');
    const html = `<div class="list">${itemsHtml}</div>`;
    this.renderShadow(css, html);
    this.shadowRoot.querySelectorAll('sh-todo-item').forEach(item => {
      item.addEventListener('todo-toggle', (e) => {
        this.emitShared('todo-toggle', { id: e.detail.id, done: e.detail.done });
      });
      item.addEventListener('todo-delete', (e) => {
        this.emitShared('todo-delete', { id: e.detail.id });
      });
    });
  }
});

customElements.define('sh-todo-item', class extends TKSharedElement {
  static get observedAttributes() { return ['id', 'title', 'done', 'created_at']; }
  attributeChangedCallback() { this.render(); }
  connectedCallback() { this.render(); }
  get done() { return this.getAttribute('done') === 'true'; }
  render() {
    const id = escapeHtml(this.getAttribute('id') || '');
    const title = escapeHtml(this.getAttribute('title') || '');
    const created_at = escapeHtml(this.getAttribute('created_at') || '');
    const css = `
      :host {
        display: block;
        font-family: var(--sh-font-family);
        color: var(--sh-color-text);
        box-sizing: border-box;
      }
      .item {
        display: flex;
        align-items: center;
        gap: var(--sh-space-3);
        padding: var(--sh-space-2) var(--sh-space-3);
        background: var(--sh-surface-card);
        border: 1px solid var(--sh-color-border);
        border-radius: var(--sh-radius-md);
      }
      .item.done .title {
        text-decoration: line-through;
        color: var(--sh-color-text-secondary);
      }
      .title {
        flex: 1;
        font-size: var(--sh-text-base);
      }
      button {
        background: transparent;
        border: none;
        color: var(--sh-color-text-secondary);
        cursor: pointer;
        font-size: var(--sh-text-sm);
        padding: var(--sh-space-1);
        border-radius: var(--sh-radius-sm);
      }
      button:hover {
        color: var(--sh-color-error);
        background: rgba(220, 38, 38, 0.1);
      }
    `;
    const html = `
      <div class="item ${this.done ? 'done' : ''}">
        <input type="checkbox" ${this.done ? 'checked' : ''}>
        <span class="title">${title}</span>
        <button type="button" title="Delete">Delete</button>
      </div>
    `;
    this.renderShadow(css, html);
    const checkbox = this.shadowRoot.querySelector('input[type="checkbox"]');
    const deleteBtn = this.shadowRoot.querySelector('button');
    checkbox.addEventListener('change', () => {
      this.emitShared('todo-toggle', { id, done: checkbox.checked });
    });
    deleteBtn.addEventListener('click', () => {
      this.emitShared('todo-delete', { id });
    });
  }
});

customElements.define('sh-todo-form', class extends TKSharedElement {
  static get observedAttributes() { return []; }
  connectedCallback() {
    const css = `
      :host {
        display: block;
        font-family: var(--sh-font-family);
        color: var(--sh-color-text);
        box-sizing: border-box;
      }
      form {
        display: flex;
        gap: var(--sh-space-2);
        align-items: center;
      }
      input {
        flex: 1;
        padding: var(--sh-space-2) var(--sh-space-3);
        font-size: var(--sh-text-base);
        border: 1px solid var(--sh-color-border);
        border-radius: var(--sh-radius-md);
        background: var(--sh-surface-input);
        color: var(--sh-color-text);
        box-sizing: border-box;
      }
      input:focus {
        outline: none;
        border-color: var(--sh-color-primary);
        box-shadow: 0 0 0 2px rgb(37 99 235 / 0.2);
      }
      button {
        padding: var(--sh-space-2) var(--sh-space-4);
        font-size: var(--sh-text-base);
        background: var(--sh-color-primary);
        color: #ffffff;
        border: none;
        border-radius: var(--sh-radius-md);
        cursor: pointer;
      }
      button:hover {
        background: var(--sh-color-primary-hover);
      }
    `;
    const html = `
      <form>
        <slot name="input"></slot>
        <button type="submit">Add</button>
      </form>
    `;
    this.renderShadow(css, html);
    this.shadowRoot.querySelector('form').addEventListener('submit', (e) => {
      e.preventDefault();
      const input = this.shadowRoot.querySelector('slot[name="input"]').assignedElements()[0];
      const title = input ? input.value.trim() : '';
      if (title) {
        this.emitShared('todo-submit', { title });
        input.value = '';
      }
    });
  }
});

customElements.define('sh-toast', class extends TKSharedElement {
  static get observedAttributes() { return ['message', 'type']; }
  attributeChangedCallback() { this.render(); }
  connectedCallback() { this.render(); }
  render() {
    const message = escapeHtml(this.getAttribute('message') || '');
    const type = this.getAttribute('type') || 'success';
    const bg = type === 'error' ? 'var(--sh-color-error)' : 'var(--sh-color-success)';
    const css = `
      :host {
        display: block;
        position: fixed;
        top: var(--sh-space-4);
        right: var(--sh-space-4);
        z-index: 9999;
        font-family: var(--sh-font-family);
        color: #ffffff;
        font-size: var(--sh-text-sm);
        padding: var(--sh-space-3) var(--sh-space-4);
        border-radius: var(--sh-radius-md);
        background: ${bg};
        box-shadow: var(--sh-shadow-lg);
        box-sizing: border-box;
        animation: shToastFade 4000ms forwards;
      }
      @keyframes shToastFade {
        to { opacity: 0; transform: translateY(-10px); }
      }
    `;
    const html = `<div>${message}</div>`;
    this.renderShadow(css, html);
    setTimeout(() => {
      if (this.parentNode) this.parentNode.removeChild(this);
    }, 4000);
  }
});

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}
