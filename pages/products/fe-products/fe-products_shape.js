// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div','fe-products-root',{},'');
  root.setAttribute('data-component','fe-products');
  const styleEl = ctx.html('style','fe-products-style',{},'');
  styleEl.textContent = '#fe-products-root{--fp-bg:#ffffff;--fp-fg:#111827;--fp-muted:#6b7280;--fp-border:#d1d5db;--fp-input:#ffffff;--fp-error-bg:#fef2f2;--fp-error-fg:#991b1b;--fp-error-border:#fecaca;background:var(--fp-bg);color:var(--fp-fg);font-family:system-ui,sans-serif;padding:16px;box-sizing:border-box;max-width:100%}#fe-products-root *{box-sizing:border-box}#fe-products-root input,#fe-products-root select{width:100%;padding:8px;border:1px solid var(--fp-border);border-radius:6px;background:var(--fp-input);color:var(--fp-fg)}#fe-products-root input:focus,#fe-products-root select:focus{outline:2px solid #2563eb;outline-offset:1px}#fe-products-root table{border-collapse:collapse;width:100%}#fe-products-root th,#fe-products-root td{border:1px solid var(--fp-border);padding:8px;text-align:left;overflow-wrap:anywhere}@media (prefers-color-scheme: dark){#fe-products-root{--fp-bg:#111827;--fp-fg:#f9fafb;--fp-muted:#9ca3af;--fp-border:#374151;--fp-input:#1f2937;--fp-error-bg:#450a0a;--fp-error-fg:#fecaca;--fp-error-border:#7f1d1d}}';
  root.appendChild(styleEl);
  const errorEl = ctx.html('div','fe-products-error',{},'');
  errorEl.setAttribute('role','alert'); errorEl.setAttribute('data-field','error'); errorEl.hidden = true;
  errorEl.style.cssText = 'display:none;padding:10px;margin-bottom:12px;border:1px solid var(--fp-error-border);background:var(--fp-error-bg);color:var(--fp-error-fg);border-radius:6px';
  root.appendChild(errorEl);
  const toolbar = ctx.html('div','fe-products-toolbar',{},'');
  toolbar.style.cssText = 'display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px';
  const searchWrap = ctx.html('div','fe-products-search-wrap',{},''); searchWrap.style.cssText='flex:1 1 200px;min-width:0';
  const searchLabel = ctx.html('label','fe-products-search-label',{},'Search'); searchLabel.setAttribute('for','fe-products-search');
  const searchEl = ctx.html('input','fe-products-search',{},''); searchEl.type='search'; searchEl.setAttribute('data-field','search'); searchEl.setAttribute('placeholder','Search products'); searchEl.setAttribute('aria-label','Search products');
  searchWrap.appendChild(searchLabel); searchWrap.appendChild(searchEl); toolbar.appendChild(searchWrap);
  const filterWrap = ctx.html('div','fe-products-filter-wrap',{},''); filterWrap.style.cssText='flex:1 1 180px;min-width:0';
  const filterLabel = ctx.html('label','fe-products-status-filter-label',{},'Status'); filterLabel.setAttribute('for','fe-products-status-filter');
  const filterEl = ctx.html('select','fe-products-status-filter',{},''); filterEl.setAttribute('data-field','statusFilter'); filterEl.setAttribute('aria-label','Filter by status');
  const filterPlaceholder = ctx.html('option','fe-products-status-filter-placeholder',{},'All statuses'); filterPlaceholder.value=''; filterEl.appendChild(filterPlaceholder);
  filterWrap.appendChild(filterLabel); filterWrap.appendChild(filterEl); toolbar.appendChild(filterWrap);
  root.appendChild(toolbar);
  const tableWrap = ctx.html('div','fe-products-table-wrap',{},''); tableWrap.style.cssText='overflow-x:auto;margin-bottom:16px';
  const tableEl = ctx.html('table','fe-products-table',{},''); tableEl.setAttribute('data-field','productsTable');
  const thead = ctx.html('thead','fe-products-thead',{},'');
  const headRow = ctx.html('tr','fe-products-head-row',{},'');
  ['Product ID','Name','Price','Status'].forEach((h,i)=>{ const th=ctx.html('th','fe-products-head-'+i,{},h); headRow.appendChild(th); });
  thead.appendChild(headRow); tableEl.appendChild(thead);
  const tbody = ctx.html('tbody','fe-products-tbody',{},''); tableEl.appendChild(tbody);
  tableWrap.appendChild(tableEl); root.appendChild(tableWrap);
  const formEl = ctx.html('form','fe-products-form',{},''); formEl.setAttribute('data-field','form'); formEl.hidden=true; formEl.style.cssText='display:none;flex-direction:column;gap:10px;max-width:520px';
  const formTitle = ctx.html('h2','fe-products-form-title',{},'Create product'); formEl.appendChild(formTitle);
  const idEl = ctx.html('input','fe-products-product-id',{},''); idEl.type='hidden'; idEl.setAttribute('data-field','product_id'); formEl.appendChild(idEl);
  const nameLabel = ctx.html('label','fe-products-name-label',{},'Name'); nameLabel.setAttribute('for','fe-products-name'); formEl.appendChild(nameLabel);
  const nameEl = ctx.html('input','fe-products-name',{},''); nameEl.type='text'; nameEl.setAttribute('data-field','name'); nameEl.setAttribute('name','name'); formEl.appendChild(nameEl);
  const priceLabel = ctx.html('label','fe-products-price-label',{},'Price'); priceLabel.setAttribute('for','fe-products-price'); formEl.appendChild(priceLabel);
  const priceEl = ctx.html('input','fe-products-price',{},''); priceEl.type='number'; priceEl.step='any'; priceEl.setAttribute('data-field','price'); priceEl.setAttribute('name','price'); formEl.appendChild(priceEl);
  const statusLabel = ctx.html('label','fe-products-status-label',{},'Status'); statusLabel.setAttribute('for','fe-products-status'); formEl.appendChild(statusLabel);
  const statusEl = ctx.html('select','fe-products-status',{},''); statusEl.setAttribute('data-field','status'); statusEl.setAttribute('name','status');
  const statusPlaceholder = ctx.html('option','fe-products-status-placeholder',{},'Select status'); statusPlaceholder.value=''; statusEl.appendChild(statusPlaceholder); formEl.appendChild(statusEl);
  root.appendChild(formEl);
  const safe = (v)=> (v===null||v===undefined)?'':String(v);
  const fmtPrice = (v)=>{ if(v===null||v===undefined||v==='') return ''; const n=Number(v); return Number.isFinite(n)&&typeof v==='number'? n.toFixed(2): String(v); };
  const ensureOption = (sel,val)=>{ if(!val) return; const exists=Array.from(sel.options).some(o=>o.value===val); if(!exists){ const o=document.createElement('option'); o.value=val; o.textContent=val; sel.appendChild(o); } };
  const clearErrorFn = ()=>{ errorEl.textContent=''; errorEl.hidden=true; errorEl.style.display='none'; };
  const clearFormFn = ()=>{ idEl.value=''; nameEl.value=''; priceEl.value=''; statusEl.value=''; };
  ctx.expose('renderProducts',(products)=>{ tbody.replaceChildren(); const list=Array.isArray(products)?products:[]; if(!list.length){ const tr=document.createElement('tr'); const td=document.createElement('td'); td.colSpan=4; td.textContent='No products found'; tr.appendChild(td); tbody.appendChild(tr); return; } list.forEach((p)=>{ const item=p||{}; if(item.status) { ensureOption(filterEl,safe(item.status)); ensureOption(statusEl,safe(item.status)); } const tr=document.createElement('tr'); [safe(item.product_id),safe(item.name),fmtPrice(item.price),safe(item.status)].forEach((v)=>{ const td=document.createElement('td'); td.textContent=v; tr.appendChild(td); }); tbody.appendChild(tr); }); },'render products list into table');
  ctx.expose('clearError',clearErrorFn,'clear and hide error area');
  ctx.expose('setError',(msg)=>{ if(msg===null||msg===undefined||String(msg)===''){ clearErrorFn(); return; } errorEl.textContent=String(msg); errorEl.hidden=false; errorEl.style.display='block'; },'show error message or clear if empty');
  ctx.expose('clearForm',clearFormFn,'clear create/edit form fields');
  ctx.expose('getFormValues',()=>{ const raw=priceEl.value; let price=''; if(raw!==''){ const n=Number(raw); price=Number.isFinite(n)?n:raw; } return {product_id:idEl.value||'',name:nameEl.value||'',price:price,status:statusEl.value||''}; },'get current form values');
  ctx.expose('setFormValues',(values)=>{ const v=values||{}; idEl.value=safe(v.product_id); nameEl.value=safe(v.name); priceEl.value=(v.price===null||v.price===undefined)?'':String(v.price); if(v.status){ ensureOption(statusEl,safe(v.status)); } statusEl.value=safe(v.status); },'set form values for editing');
  ctx.expose('getSearchValue',()=>searchEl.value||'','get search input value');
  ctx.expose('getStatusFilter',()=>filterEl.value||'','get status filter value');
  ctx.expose('showCreate',()=>{ clearFormFn(); formTitle.textContent='Create product'; formEl.hidden=false; formEl.style.display='flex'; },'show empty create form');
  ctx.expose('showList',()=>{ formEl.hidden=true; formEl.style.display='none'; },'hide form and show list');
  ctx.expose('showUpdate',()=>{ formTitle.textContent='Edit product'; formEl.hidden=false; formEl.style.display='flex'; },'show edit form preserving values');
  ctx.render('fe-products-root');
}
)(ctx); }
// <<< draw
