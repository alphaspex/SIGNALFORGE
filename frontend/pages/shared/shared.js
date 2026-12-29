class ShAppShell extends TKSharedElement {
  constructor(){ super(); this.attachShadow({mode:'open'}); }
  connectedCallback(){
    this.shadowRoot.innerHTML = `<style>:host{display:block;width:100%;min-height:100vh;background:var(--sh-bg)} .shell{display:grid;grid-template-rows:auto 1fr;width:100%;min-height:100vh} main{width:var(--sh-content-w);margin:0 auto;padding:1.25rem 0;display:block}</style><div class="shell"><slot name="topbar"></slot><main><slot></slot></main></div>`;
  }
}
customElements.define('sh-app-shell', ShAppShell);
class ShTopbar extends TKSharedElement {
  constructor(){ super(); this.attachShadow({mode:'open'}); }
  connectedCallback(){
    this.shadowRoot.innerHTML = `<style>:host{display:block;width:100%;position:sticky;top:0;z-index:var(--sh-z-nav);background:var(--sh-surface);border-bottom:0.06rem solid var(--sh-border)} .bar{width:var(--sh-content-w);margin:0 auto;display:flex;align-items:center;justify-content:space-between;padding:0.9rem 0} .brand{font-weight:800;font-size:1.25rem;letter-spacing:0.02rem} ::slotted(*){margin-left:auto}</style><div class="bar"><span class="brand">Test</span><slot></slot></div>`;
  }
}
customElements.define('sh-topbar', ShTopbar);
class ShCard extends TKSharedElement {
  constructor(){ super(); this.attachShadow({mode:'open'}); }
  connectedCallback(){
    this.shadowRoot.innerHTML = `<style>:host{display:block;width:var(--sh-card-w);margin:2rem auto;background:var(--sh-surface);border:0.06rem solid var(--sh-border);border-radius:var(--sh-radius);padding:1.5rem;box-sizing:border-box} @media (max-width:47.9rem){:host{width:92%}}</style><slot></slot>`;
  }
}
customElements.define('sh-card', ShCard);
