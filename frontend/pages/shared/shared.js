const shHostCss = `:host{all:initial;font-family:var(--sh-font-family,system-ui,-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif);color:var(--sh-color-text,#0f172a);box-sizing:border-box;font-size:var(--sh-font-size-base,16px);line-height:var(--sh-line-height,1.5);display:block;} :host *, :host *::before, :host *::after{box-sizing:border-box;} :host :focus-visible{outline:3px solid var(--sh-color-focus,#93c5fd);outline-offset:2px;}`;
function shEmit(el,name,detail){ el.dispatchEvent(new CustomEvent(name,{bubbles:true,composed:true,detail:detail||{}})); }
function shFallback(el,text){ if(text && !el.textContent.trim()) el.textContent=text; }
class ShHeader extends HTMLElement{
  static get observedAttributes(){return ['title','subtitle'];}
  constructor(){super(); this.attachShadow({mode:'open'});}
  connectedCallback(){ shFallback(this,this.getAttribute('title')||''); this.render(); }
  attributeChangedCallback(){ if(this.shadowRoot && this.shadowRoot.innerHTML) this.render(); }
  render(){
    this.shadowRoot.innerHTML = `<style>${shHostCss} header{padding:var(--sh-space-lg,24px) var(--sh-space-md,16px);background:var(--sh-color-surface,#ffffff);border-bottom:1px solid var(--sh-color-border,#e2e8f0);} h1{margin:0;font-size:var(--sh-font-size-xl,28px);line-height:1.2;} p{margin:var(--sh-space-xs,4px) 0 0;color:var(--sh-color-text-muted,#64748b);font-size:var(--sh-font-size-sm,14px);} .slot{margin-top:var(--sh-space-sm,8px);} @media(max-width:600px){header{padding:var(--sh-space-md,16px);} h1{font-size:var(--sh-font-size-lg,20px);}}</style><header><h1 id="t"></h1><p id="s"></p><div class="slot"><slot></slot></div></header>`;
    const t=this.shadowRoot.getElementById('t'), s=this.shadowRoot.getElementById('s');
    t.textContent=this.getAttribute('title')||''; s.textContent=this.getAttribute('subtitle')||'';
    t.style.display=t.textContent?'block':'none'; s.style.display=s.textContent?'block':'none';
  }
}
class ShSpinner extends HTMLElement{
  static get observedAttributes(){return ['label'];}
  constructor(){super(); this.attachShadow({mode:'open'});}
  connectedCallback(){ shFallback(this,this.getAttribute('label')||'Loading'); this.render(); }
  attributeChangedCallback(){ if(this.shadowRoot && this.shadowRoot.innerHTML){ const l=this.shadowRoot.getElementById('l'); if(l) l.textContent=this.getAttribute('label')||'Loading'; this.setAttribute('aria-label', this.getAttribute('label')||'Loading'); } }
  render(){
    const label=this.getAttribute('label')||'Loading'; this.setAttribute('role','status'); this.setAttribute('aria-label',label);
    this.shadowRoot.innerHTML = `<style>${shHostCss} .wrap{display:inline-flex;align-items:center;gap:var(--sh-space-sm,8px);} .spin{width:20px;height:20px;border-radius:50%;border:3px solid var(--sh-color-border,#e2e8f0);border-top-color:var(--sh-color-primary,#2563eb);animation:s 0.8s linear infinite;} @keyframes s{to{transform:rotate(360deg);}} @media(prefers-reduced-motion:reduce){.spin{animation-duration:2s;}}</style><span class="wrap"><span class="spin" aria-hidden="true"></span><span id="l"></span></span>`;
    this.shadowRoot.getElementById('l').textContent=label;
  }
}
class ShEmptyState extends HTMLElement{
  static get observedAttributes(){return ['title','description'];}
  constructor(){super(); this.attachShadow({mode:'open'});}
  connectedCallback(){ shFallback(this,this.getAttribute('title')||''); this.render(); }
  attributeChangedCallback(){ if(this.shadowRoot && this.shadowRoot.innerHTML) this.render(); }
  render(){
    this.shadowRoot.innerHTML = `<style>${shHostCss} .box{text-align:center;padding:var(--sh-space-xl,32px) var(--sh-space-md,16px);background:var(--sh-color-surface,#ffffff);border:1px dashed var(--sh-color-border,#e2e8f0);border-radius:var(--sh-radius-lg,14px);} h2{margin:0 0 var(--sh-space-sm,8px);font-size:var(--sh-font-size-lg,20px);} p{margin:0;color:var(--sh-color-text-muted,#64748b);} .act{margin-top:var(--sh-space-md,16px);}</style><div class="box"><h2 id="t"></h2><p id="d"></p><div class="act"><slot name="action"></slot></div></div>`;
    const t=this.shadowRoot.getElementById('t'), d=this.shadowRoot.getElementById('d');
    t.textContent=this.getAttribute('title')||''; d.textContent=this.getAttribute('description')||'';
    t.style.display=t.textContent?'block':'none'; d.style.display=d.textContent?'block':'none';
  }
}
class ShErrorState extends HTMLElement{
  static get observedAttributes(){return ['title','message','retry-label'];}
  constructor(){super(); this.attachShadow({mode:'open'});}
  connectedCallback(){ shFallback(this,this.getAttribute('message')||this.getAttribute('title')||'Something went wrong'); this.render(); }
  attributeChangedCallback(){ if(this.shadowRoot && this.shadowRoot.innerHTML) this.render(); }
  render(){
    this.setAttribute('role','alert');
    this.shadowRoot.innerHTML = `<style>${shHostCss} .box{padding:var(--sh-space-lg,24px);background:var(--sh-color-danger-bg,#fef2f2);border:1px solid var(--sh-color-danger,#dc2626);border-radius:var(--sh-radius-lg,14px);} h2{margin:0 0 var(--sh-space-sm,8px);font-size:var(--sh-font-size-lg,20px);color:var(--sh-color-danger,#dc2626);} p{margin:0 0 var(--sh-space-md,16px);color:var(--sh-color-text,#0f172a);} button{font:inherit;font-size:var(--sh-font-size-sm,14px);padding:var(--sh-space-sm,8px) var(--sh-space-md,16px);border-radius:var(--sh-radius-md,10px);border:1px solid var(--sh-color-danger,#dc2626);background:var(--sh-color-danger,#dc2626);color:#fff;cursor:pointer;transition:background var(--sh-transition,150ms ease);} button:hover{background:var(--sh-color-danger-hover,#b91c1c);}</style><div class="box" role="alert"><h2 id="t"></h2><p id="m"></p><button id="r" type="button"></button></div>`;
    const t=this.shadowRoot.getElementById('t'), m=this.shadowRoot.getElementById('m'), r=this.shadowRoot.getElementById('r');
    t.textContent=this.getAttribute('title')||'Something went wrong'; m.textContent=this.getAttribute('message')||''; r.textContent=this.getAttribute('retry-label')||'Retry';
    m.style.display=m.textContent?'block':'none';
    r.addEventListener('click',()=>{ shEmit(this,'retry',{}); });
  }
}
class ShToast extends HTMLElement{
  static get observedAttributes(){return ['type','message'];}
  constructor(){super(); this.attachShadow({mode:'open'}); this._timer=null;}
  connectedCallback(){ shFallback(this,this.getAttribute('message')||''); this.render(); if(this.getAttribute('message')) this.show(this.getAttribute('message'), this.getAttribute('type')||'info'); }
  disconnectedCallback(){ if(this._timer) clearTimeout(this._timer); }
  attributeChangedCallback(){ if(this.shadowRoot && this.shadowRoot.innerHTML){ const m=this.shadowRoot.getElementById('m'); if(m && this.getAttribute('message')){ m.textContent=this.getAttribute('message'); this.show(this.getAttribute('message'), this.getAttribute('type')||'info'); } } }
  render(){
    this.shadowRoot.innerHTML = `<style>${shHostCss} .toast{display:none;align-items:flex-start;gap:var(--sh-space-sm,8px);padding:var(--sh-space-md,16px);border-radius:var(--sh-radius-md,10px);box-shadow:var(--sh-shadow-md,0 4px 16px rgba(15,23,42,.08));background:var(--sh-color-surface,#ffffff);border:1px solid var(--sh-color-border,#e2e8f0);max-width:var(--sh-max-width,1100px);} .toast.show{display:flex;} .toast[data-type="success"]{border-color:var(--sh-color-success,#16a34a);} .toast[data-type="error"]{background:var(--sh-color-danger-bg,#fef2f2);border-color:var(--sh-color-danger,#dc2626);} #m{flex:1;font-size:var(--sh-font-size-sm,14px);} button{border:0;background:transparent;cursor:pointer;font-size:18px;line-height:1;color:inherit;padding:var(--sh-space-xs,4px);border-radius:var(--sh-radius-sm,6px);}</style><div class="toast" id="box" role="status" aria-live="polite"><span id="m"></span><button id="x" type="button" aria-label="Dismiss">\u00d7</button></div>`;
    this.shadowRoot.getElementById('x').addEventListener('click',()=>this.hide());
  }
  show(message,type){
    const box=this.shadowRoot.getElementById('box'), m=this.shadowRoot.getElementById('m'); if(!box||!m) return;
    const t=type||this.getAttribute('type')||'info';
    if(message!=null) m.textContent=String(message);
    box.dataset.type=t; box.setAttribute('role', t==='error'?'alert':'status'); box.setAttribute('aria-live', t==='error'?'assertive':'polite');
    box.classList.add('show');
    if(this._timer) clearTimeout(this._timer);
    this._timer=setTimeout(()=>this.hide(),4000);
  }
  hide(){
    const box=this.shadowRoot.getElementById('box'); if(this._timer){clearTimeout(this._timer); this._timer=null;}
    if(box && box.classList.contains('show')){ box.classList.remove('show'); shEmit(this,'sh-toast-dismissed',{}); }
  }
}
class ShButton extends HTMLElement{
  static get observedAttributes(){return ['variant','type','disabled'];}
  constructor(){super(); this.attachShadow({mode:'open'});}
  connectedCallback(){ this.render(); }
  attributeChangedCallback(){ if(this.shadowRoot && this.shadowRoot.innerHTML) this.render(); }
  render(){
    const variant=this.getAttribute('variant')||'primary';
    const type=this.getAttribute('type')||'button';
    const disabled=this.hasAttribute('disabled') && this.getAttribute('disabled')!=='false';
    this.shadowRoot.innerHTML = `<style>${shHostCss} button{font:inherit;font-size:var(--sh-font-size-sm,14px);font-weight:600;padding:var(--sh-space-sm,8px) var(--sh-space-md,16px);border-radius:var(--sh-radius-md,10px);border:1px solid transparent;cursor:pointer;transition:background var(--sh-transition,150ms ease),border-color var(--sh-transition,150ms ease);background:var(--sh-color-primary,#2563eb);color:#fff;box-shadow:var(--sh-shadow-sm,0 1px 2px rgba(15,23,42,.06));} button:hover{background:var(--sh-color-primary-hover,#1d4ed8);} button:active{background:var(--sh-color-primary-active,#1e40af);} button[data-variant="secondary"]{background:var(--sh-color-surface,#ffffff);color:var(--sh-color-text,#0f172a);border-color:var(--sh-color-border,#e2e8f0);} button[data-variant="secondary"]:hover{background:var(--sh-color-surface-hover,#f1f5f9);} button[data-variant="danger"]{background:var(--sh-color-danger,#dc2626);} button[data-variant="danger"]:hover{background:var(--sh-color-danger-hover,#b91c1c);} button:disabled{opacity:.55;cursor:not-allowed;}</style><button id="b" data-variant="primary"><slot></slot></button>`;
    const b=this.shadowRoot.getElementById('b'); b.dataset.variant=(variant==='secondary'||variant==='danger')?variant:'primary'; b.type=(type==='submit'||type==='button'||type==='reset')?type:'button'; b.disabled=disabled;
  }
}
if(!customElements.get('sh-header')) customElements.define('sh-header', ShHeader);
if(!customElements.get('sh-spinner')) customElements.define('sh-spinner', ShSpinner);
if(!customElements.get('sh-empty-state')) customElements.define('sh-empty-state', ShEmptyState);
if(!customElements.get('sh-error-state')) customElements.define('sh-error-state', ShErrorState);
if(!customElements.get('sh-toast')) customElements.define('sh-toast', ShToast);
if(!customElements.get('sh-button')) customElements.define('sh-button', ShButton);
