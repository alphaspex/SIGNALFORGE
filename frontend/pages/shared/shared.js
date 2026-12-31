const Base = (typeof TKSharedElement !== 'undefined' && TKSharedElement) ? TKSharedElement : HTMLElement;
const css = `:host{display:block;font-family:var(--sh-font);color:var(--sh-text)} *{box-sizing:border-box} button{font:inherit;cursor:pointer;border:1px solid var(--sh-border);background:var(--sh-surface);color:var(--sh-text);border-radius:var(--sh-radius);padding:7px 12px} button.primary{background:var(--sh-accent);color:var(--sh-accent-text);border-color:transparent}`;
function define(name, cls){ if(!customElements.get(name)) customElements.define(name, cls); }

class ShAppShell extends Base{
  constructor(){ super(); this.attachShadow({mode:'open'}); }
  connectedCallback(){ this.shadowRoot.innerHTML = `<style>${css}:host{display:grid;grid-template-rows:var(--sh-nav-height) 1fr;min-height:100vh;background:var(--sh-bg)} main{width:100%;max-width:var(--sh-content-max);margin:0 auto;padding:var(--sh-gap);width:100%}</style><slot name="nav"></slot><main><slot></slot></main>`; }
}
class ShTopNav extends Base{
  constructor(){ super(); this.attachShadow({mode:'open'}); this._user=null; this._onUser=(e)=>{ this._user=e.detail&&e.detail.user; this._render(); this.dispatchEvent(new CustomEvent('user:loaded',{detail:{user:this._user},bubbles:true,composed:true})); }; }
  connectedCallback(){ this._render(); document.addEventListener('user:loaded',this._onUser); document.addEventListener('auth:changed',this._onUser); }
  disconnectedCallback(){ document.removeEventListener('user:loaded',this._onUser); document.removeEventListener('auth:changed',this._onUser); }
  _render(){ const u=this._user||{}; const name=u.name||u.email||u.username||'Guest'; const init=String(name).slice(0,1).toUpperCase();
    this.shadowRoot.innerHTML=`<style>${css}header{height:var(--sh-nav-height);display:flex;align-items:center;justify-content:space-between;padding:0 var(--sh-gap);background:var(--sh-surface);border-bottom:1px solid var(--sh-border);position:sticky;top:0;z-index:var(--sh-z-nav)} .brand{font-weight:700}.right{display:flex;gap:10px;align-items:center}.avatar{width:32px;height:32px;border-radius:50%;background:var(--sh-accent);color:#fff;display:grid;place-items:center;font-weight:700}</style><header><div class="brand">TitanKron</div><div class="right"><span>${name}</span><div class="avatar">${init}</div><button id="logout" class="primary">Logout</button></div></header>`;
    this.shadowRoot.querySelector('#logout').addEventListener('click',()=>{ this.dispatchEvent(new CustomEvent('auth:changed',{detail:{action:'logout'},bubbles:true,composed:true})); }); }
  setUser(u){ this._user=u; this._render(); }
}
class ShBadge extends Base{
  constructor(){ super(); this.attachShadow({mode:'open'}); }
  connectedCallback(){ this._render(); }
  _render(){ const kind=(this.getAttribute('kind')||this.getAttribute('status')||'todo').toLowerCase(); const label=this.getAttribute('label')||this.textContent.trim()||kind;
    const colors={todo:'var(--sh-muted)',in_progress:'var(--sh-info)',inprogress:'var(--sh-info)',done:'var(--sh-success)',closed:'var(--sh-success)',low:'var(--sh-muted)',medium:'var(--sh-warning)',high:'var(--sh-danger)',critical:'var(--sh-danger)',open:'var(--sh-info)'};
    const c=colors[kind]||'var(--sh-accent)';
    this.shadowRoot.innerHTML=`<style>${css}span{display:inline-flex;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600;color:#fff;background:${c};text-transform:capitalize}</style><span>${label}</span>`; }
}
class ShModal extends Base{
  constructor(){ super(); this.attachShadow({mode:'open'}); this._open=false; }
  connectedCallback(){ this._render(); document.addEventListener('modal:open',this._onOpen); }
  disconnectedCallback(){ document.removeEventListener('modal:open',this._onOpen); }
  _onOpen=(e)=>{ if(e.detail&&e.detail.id&&this.id&&e.detail.id!==this.id) return; this.open(e.detail||{}); };
  _render(){ this.shadowRoot.innerHTML=`<style>${css}.wrap{display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:var(--sh-z-modal);place-items:center}.wrap.open{display:grid}.box{background:var(--sh-surface);color:var(--sh-text);border-radius:var(--sh-radius);width:min(640px,92vw);max-height:90vh;overflow:auto;padding:20px;box-shadow:var(--sh-shadow)} .head{display:flex;justify-content:space-between;align-items:center} h3{margin:0}</style><div class="wrap" id="w"><div class="box"><div class="head"><h3 id="t"></h3><button id="x">✕</button></div><slot></slot></div></div>`;
    this.shadowRoot.querySelector('#x').addEventListener('click',()=>this.close());
    this.shadowRoot.querySelector('#w').addEventListener('click',(e)=>{ if(e.target.id==='w') this.close(); }); }
  open(detail){ this._open=true; const w=this.shadowRoot.querySelector('#w'); if(w) w.classList.add('open'); const t=this.shadowRoot.querySelector('#t'); if(t) t.textContent=(detail&&detail.title)||this.getAttribute('title')||''; this.dispatchEvent(new CustomEvent('modal:open',{detail:detail||{},bubbles:true,composed:true})); }
  close(){ this._open=false; const w=this.shadowRoot.querySelector('#w'); if(w) w.classList.remove('open'); this.dispatchEvent(new CustomEvent('modal:close',{detail:{id:this.id},bubbles:true,composed:true})); }
}
class ShToast extends Base{
  constructor(){ super(); this.attachShadow({mode:'open'}); this._onShow=(e)=>this.show(e.detail||{}); }
  connectedCallback(){ this.shadowRoot.innerHTML=`<style>${css}.box{position:fixed;right:16px;bottom:16px;z-index:var(--sh-z-toast);display:flex;flex-direction:column;gap:8px}.t{background:var(--sh-surface);border:1px solid var(--sh-border);border-left:4px solid var(--sh-accent);color:var(--sh-text);padding:12px 16px;border-radius:var(--sh-radius);box-shadow:var(--sh-shadow);max-width:360px}.t.error{border-left-color:var(--sh-danger)}.t.success{border-left-color:var(--sh-success)}</style><div class="box" id="box"></div>`; document.addEventListener('toast:show',this._onShow); }
  disconnectedCallback(){ document.removeEventListener('toast:show',this._onShow); }
  show(detail){ const msg=typeof detail==='string'?detail:(detail.message||detail.text||''); if(!msg) return; const kind=typeof detail==='object'?(detail.kind||detail.type||''):'';
    const el=document.createElement('div'); el.className='t '+kind; el.textContent=msg; this.shadowRoot.querySelector('#box').appendChild(el); setTimeout(()=>el.remove(),4000);
    this.dispatchEvent(new CustomEvent('toast:show',{detail:{message:msg,kind},bubbles:true,composed:true})); }
}
define('sh-app-shell',ShAppShell); define('sh-top-nav',ShTopNav); define('sh-badge',ShBadge); define('sh-modal',ShModal); define('sh-toast',ShToast);
