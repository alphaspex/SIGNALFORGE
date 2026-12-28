(function () {
  'use strict';

  function escapeText(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  class TKSharedElement extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: 'open' });
    }
    renderShadow(css, html) {
      this.shadowRoot.innerHTML = '<style>' + css + '</style>' + html;
    }
    emitShared(eventName, detail) {
      this.dispatchEvent(new CustomEvent(eventName, { bubbles: true, composed: true, detail: detail }));
    }
  }

  class ShAppShell extends TKSharedElement {
    static get observedAttributes() { return ['hide-nav']; }
    connectedCallback() { this.render(); }
    attributeChangedCallback() { if (this.isConnected) { this.render(); } }
    render() {
      var hideNav = this.hasAttribute('hide-nav');
      var css = ':host{display:block;width:100%;height:100%;}'
        + '.shell{display:grid;grid-template-rows:auto 1fr;width:100%;height:100%;box-sizing:border-box;background:var(--sh-color-bg);color:var(--sh-color-text);font-family:var(--sh-font-family);font-size:var(--sh-font-size-base);}'
        + '.nav-row{width:100%;z-index:var(--sh-z-nav, 100);position:relative;}'
        + '.nav-row[hidden]{display:none;}'
        + '.content{width:var(--sh-content-width);max-width:var(--sh-content-max-width);margin:0 auto;display:flex;flex-wrap:wrap;box-sizing:border-box;padding:var(--sh-spacing-md);gap:var(--sh-gutter);}'
        + ':host([hide-nav]) .nav-row{display:none;}'
        + ':host([hide-nav]) ::slotted(sh-top-bar){display:none;}';
      var html = '<div class="shell">'
        + '<div class="nav-row" id="navRow"><sh-top-bar brand="Test"></sh-top-bar></div>'
        + '<div class="content"><slot id="mainSlot"></slot></div>'
        + '</div>';
      this.renderShadow(css, html);
      var navRow = this.shadowRoot.querySelector('#navRow');
      if (navRow && hideNav) { navRow.hidden = true; }
      var slot = this.shadowRoot.querySelector('#mainSlot');
      if (slot) {
        slot.addEventListener('slotchange', function () {
          var assigned = slot.assignedElements ? slot.assignedElements({ flatten: true }) : [];
          var hasTopBar = assigned.some(function (el) { return el && el.tagName && el.tagName.toLowerCase() === 'sh-top-bar'; });
          var row = this.shadowRoot.querySelector('#navRow');
          if (row) { row.hidden = hasTopBar || this.hasAttribute('hide-nav'); }
        }.bind(this));
      }
    }
  }

  class ShTopBar extends TKSharedElement {
    static get observedAttributes() { return ['brand']; }
    connectedCallback() { this.render(); }
    attributeChangedCallback() { if (this.isConnected && this.shadowRoot) { this.render(); } }
    render() {
      var brand = this.getAttribute('brand');
      if (brand == null || brand === '') { brand = 'Test'; }
      var css = ':host{display:block;width:100%;height:var(--sh-nav-height);z-index:var(--sh-z-nav, 100);position:relative;}'
        + '.bar{width:100%;height:100%;min-height:var(--sh-nav-height);display:flex;align-items:center;box-sizing:border-box;padding:var(--sh-spacing-sm) var(--sh-spacing-md);background:var(--sh-color-surface);color:var(--sh-color-text);font-family:var(--sh-font-family);font-size:var(--sh-font-size-heading);z-index:var(--sh-z-nav, 100);position:relative;}';
      var html = '<div class="bar"><span class="brand"></span></div>';
      this.renderShadow(css, html);
      var span = this.shadowRoot.querySelector('.brand');
      if (span) { span.textContent = brand; }
    }
  }

  customElements.define('sh-app-shell', ShAppShell);
  customElements.define('sh-top-bar', ShTopBar);
})();
