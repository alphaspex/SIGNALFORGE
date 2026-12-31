class ShAppShell extends TKSharedElement{
 constructor(){super();this.attachShadow({mode:"open"});this.shadowRoot.innerHTML=`<style>:host{display:block;min-height:100vh;background:var(--sh-bg);color:var(--sh-text);font-family:var(--sh-font)} .shell{display:grid;grid-template-rows:var(--sh-nav-height) 1fr;min-height:100vh} ::slotted([slot=nav]){position:sticky;top:0;z-index:var(--sh-z-nav)} main{width:100%;max-width:var(--sh-content-max);margin:0 auto;padding:20px}</style><div class="shell"><slot name="nav"></slot><main><slot></slot></main></div>`;}
}
class ShNav extends TKSharedElement{
 constructor(){super();this.attachShadow({mode:"open"});this.shadowRoot.innerHTML=`<style>:host{display:block;background:var(--sh-surface);border-bottom:1px solid var(--sh-border);color:var(--sh-text);font-family:var(--sh-font)} nav{height:var(--sh-nav-height);display:flex;align-items:center;gap:16px;padding:0 18px;max-width:var(--sh-content-max);margin:0 auto} .brand{font-weight:800;color:var(--sh-text);text-decoration:none} .links{display:flex;gap:8px;margin-left:8px} button{background:transparent;color:var(--sh-muted);border:1px solid transparent;border-radius:8px;padding:7px 10px} button:hover{color:var(--sh-text);border-color:var(--sh-border)} .sp{flex:1} .user{color:var(--sh-muted);font-size:13px}</style><nav><a class="brand" href="#" data-nav="board">PulseBoard</a><div class="links"><button data-nav="board">Board</button><button data-nav="analytics">Analytics</button></div><div class="sp"></div><span class="user"></span><button class="logout">Logout</button></nav>`;
  this.shadowRoot.querySelectorAll("[data-nav]").forEach(el=>el.addEventListener("click",e=>{e.preventDefault();this.dispatchEvent(new CustomEvent("navigate",{bubbles:true,composed:true,detail:{page:el.getAttribute("data-nav")}}));}));
  this.shadowRoot.querySelector(".logout").addEventListener("click",()=>this.dispatchEvent(new CustomEvent("logout",{bubbles:true,composed:true,detail:{}})));
  this._onAuth=e=>{const u=(e.detail&&e.detail.user)||null;this.shadowRoot.querySelector(".user").textContent=u?((u.display_name||u.name||u.email||"User")):"";};
  document.addEventListener("auth-changed",this._onAuth);
 }
 static get observedAttributes(){return["user-name","user-email"];}
 attributeChangedCallback(n,o,v){if(v&&this.shadowRoot){const el=this.shadowRoot.querySelector(".user");if(el)el.textContent=v;}}
 disconnectedCallback(){document.removeEventListener("auth-changed",this._onAuth);}
}
class ShBadge extends TKSharedElement{
 constructor(){super();this.attachShadow({mode:"open"});this.shadowRoot.innerHTML=`<style>:host{display:inline-flex} span{font-size:11px;font-weight:700;letter-spacing:.02em;padding:3px 8px;border-radius:999px;border:1px solid var(--sh-border);background:var(--sh-surface-2);color:var(--sh-text);text-transform:capitalize} span[data-k=done],span[data-k=low]{color:var(--sh-success)} span[data-k=in_progress],span[data-k=medium]{color:var(--sh-info)} span[data-k=review],span[data-k=high]{color:var(--sh-warning)} span[data-k=backlog]{color:var(--sh-muted)} span[data-k=urgent]{color:#fff;background:var(--sh-danger);border-color:var(--sh-danger)}</style><span></span>`;}
 static get observedAttributes(){return["value","kind"];}
 attributeChangedCallback(n,o,v){if(this.shadowRoot){const s=this.shadowRoot.querySelector("span");const val=v||this.getAttribute("value")||"";s.textContent=val.replace(/_/g," ");s.dataset.k=val;}}
 connectedCallback(){const v=this.getAttribute("value")||"";if(this.shadowRoot){const s=this.shadowRoot.querySelector("span");s.textContent=v.replace(/_/g," ");s.dataset.k=v;}}
}
class ShModal extends TKSharedElement{
 constructor(){super();this.attachShadow({mode:"open"});this.shadowRoot.innerHTML=`<style>:host{display:none} :host([open]){display:block} .back{position:fixed;inset:0;background:rgba(0,0,0,.55);z-index:var(--sh-z-modal);display:flex;align-items:center;justify-content:center;padding:16px} .box{background:var(--sh-surface);color:var(--sh-text);border:1px solid var(--sh-border);border-radius:var(--sh-radius);width:min(560px,100%);max-height:90vh;overflow:auto;padding:18px;box-shadow:var(--sh-shadow)} .head{display:flex;justify-content:space-between;align-items:center} .title{font-weight:800;font-size:17px} .x{background:transparent;border:1px solid var(--sh-border);color:var(--sh-text);border-radius:8px;padding:5px 9px}</style><div class="back"><div class="box"><div class="head"><span class="title"></span><button class="x">Close</button></div><slot></slot></div></div>`;
  this.shadowRoot.querySelector(".x").addEventListener("click",()=>this.close());
  this.shadowRoot.querySelector(".back").addEventListener("click",e=>{if(e.target.classList.contains("back"))this.close();});
 }
 static get observedAttributes(){return["open","title"];}
 attributeChangedCallback(n,o,v){if(this.shadowRoot&&n==="title")this.shadowRoot.querySelector(".title").textContent=v||"";}
 openModal(t){if(t)this.setAttribute("title",t);this.setAttribute("open","");}
 close(){this.removeAttribute("open");this.dispatchEvent(new CustomEvent("modal-closed",{bubbles:true,composed:true,detail:{}}));}
}
class ShToast extends TKSharedElement{
 constructor(){super();this.attachShadow({mode:"open"});this.shadowRoot.innerHTML=`<style>:host{position:fixed;right:16px;bottom:16px;z-index:var(--sh-z-toast);font-family:var(--sh-font)} .t{display:none;background:var(--sh-surface);color:var(--sh-text);border:1px solid var(--sh-border);border-left:4px solid var(--sh-accent);border-radius:10px;padding:12px 14px;box-shadow:var(--sh-shadow);max-width:360px} .t.show{display:block} .t.error{border-left-color:var(--sh-danger)} .t.success{border-left-color:var(--sh-success)}</style><div class="t"></div>`;
  this._on=e=>{const d=e.detail||{};const el=this.shadowRoot.querySelector(".t");el.textContent=d.message||d.msg||"Done";el.className="t show "+(d.kind||"");clearTimeout(this._tm);this._tm=setTimeout(()=>el.classList.remove("show"),3200);};
  document.addEventListener("toast-show",this._on);
 }
 disconnectedCallback(){document.removeEventListener("toast-show",this._on);}
}
customElements.define("sh-app-shell",ShAppShell);
customElements.define("sh-nav",ShNav);
customElements.define("sh-badge",ShBadge);
customElements.define("sh-modal",ShModal);
customElements.define("sh-toast",ShToast);
