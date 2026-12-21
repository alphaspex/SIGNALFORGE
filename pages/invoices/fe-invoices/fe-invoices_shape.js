// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div','fe-invoices-root',{},'');
  const css = ':root{--fi-bg:#ffffff;--fi-fg:#111827;--fi-muted:#6b7280;--fi-border:#d1d5db;--fi-input:#ffffff;--fi-head:#f3f4f6;--fi-error-bg:#fef2f2;--fi-error-fg:#991b1b;--fi-accent:#2563eb}@media (prefers-color-scheme:dark){:root{--fi-bg:#111827;--fi-fg:#f9fafb;--fi-muted:#9ca3af;--fi-border:#374151;--fi-input:#1f2937;--fi-head:#1f2937;--fi-error-bg:#450a0a;--fi-error-fg:#fecaca;--fi-accent:#60a5fa}}#fe-invoices-root{background:var(--fi-bg);color:var(--fi-fg);font-family:system-ui,sans-serif;padding:16px;box-sizing:border-box;width:100%}#fe-invoices-root *{box-sizing:border-box}#fe-invoices-error{background:var(--fi-error-bg);color:var(--fi-error-fg);border:1px solid var(--fi-border);padding:10px 12px;border-radius:6px;margin-bottom:12px}#fe-invoices-list-view,#fe-invoices-form-view{width:100%}.fe-invoices-toolbar{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:12px}.fe-invoices-toolbar input,.fe-invoices-toolbar select,.fe-invoices-field input,.fe-invoices-field select{background:var(--fi-input);color:var(--fi-fg);border:1px solid var(--fi-border);border-radius:6px;padding:8px 10px;min-height:38px}.fe-invoices-toolbar input{flex:1 1 220px}.fe-invoices-table-wrap{overflow-x:auto;border:1px solid var(--fi-border);border-radius:8px}table{border-collapse:collapse;width:100%;min-width:640px}th,td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--fi-border);white-space:nowrap}th{background:var(--fi-head)}#fe-invoices-empty{color:var(--fi-muted);padding:16px;text-align:center}.fe-invoices-field{display:flex;flex-direction:column;gap:6px;margin-bottom:12px;max-width:480px}.fe-invoices-field label{font-weight:600}.fe-invoices-actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}.fe-invoices-actions button{padding:9px 16px;border-radius:6px;border:1px solid var(--fi-border);background:var(--fi-accent);color:#fff;cursor:pointer}@media (max-width:600px){#fe-invoices-root{padding:10px}.fe-invoices-toolbar{flex-direction:column}.fe-invoices-toolbar input,.fe-invoices-toolbar select{width:100%}}';
  const styleEl = ctx.html('style','fe-invoices-style',{},css);
  root.appendChild(styleEl);
  const errorEl = ctx.html('div','fe-invoices-error',{},'');
  errorEl.style.display = 'none';
  root.appendChild(errorEl);
  const listView = ctx.html('div','fe-invoices-list-view',{},'');
  const title = ctx.html('h2','fe-invoices-title',{},'Invoices');
  listView.appendChild(title);
  const toolbar = ctx.html('div','fe-invoices-toolbar',{'class':'fe-invoices-toolbar'},'');
  const searchEl = ctx.html('input','fe-invoices-search',{type:'search',placeholder:'Search invoices...'},'');
  const filterEl = ctx.html('select','fe-invoices-status-filter',{},'');
  const filterOpts = [['','All statuses'],['draft','Draft'],['sent','Sent'],['paid','Paid'],['overdue','Overdue'],['cancelled','Cancelled']];
  filterOpts.forEach(function(o){ const op=document.createElement('option'); op.value=o[0]; op.textContent=o[1]; filterEl.appendChild(op); });
  toolbar.appendChild(searchEl); toolbar.appendChild(filterEl);
  listView.appendChild(toolbar);
  const wrap = ctx.html('div','fe-invoices-table-wrap',{'class':'fe-invoices-table-wrap'},'');
  const table = ctx.html('table','fe-invoices-table',{},'');
  const thead = ctx.html('thead','fe-invoices-thead',{},'');
  const headRow = ctx.html('tr','fe-invoices-head-row',{},'');
  ['Invoice ID','Customer ID','Amount','Due Date','Status'].forEach(function(h){ const th=document.createElement('th'); th.textContent=h; headRow.appendChild(th); });
  thead.appendChild(headRow);
  const tbody = ctx.html('tbody','fe-invoices-tbody',{},'');
  table.appendChild(thead); table.appendChild(tbody);
  wrap.appendChild(table);
  listView.appendChild(wrap);
  const emptyEl = ctx.html('div','fe-invoices-empty',{},'No invoices found.');
  listView.appendChild(emptyEl);
  root.appendChild(listView);
  const formView = ctx.html('div','fe-invoices-form-view',{},'');
  formView.style.display = 'none';
  const formTitle = ctx.html('h2','fe-invoices-form-title',{},'Create Invoice');
  formView.appendChild(formTitle);
  const invoiceIdEl = ctx.html('input','fe-invoices-invoice-id',{type:'hidden'},'');
  formView.appendChild(invoiceIdEl);
  function makeField(id,labelText,input){
    const f = ctx.html('div','fe-invoices-field-'+id,{'class':'fe-invoices-field'},'');
    const l = ctx.html('label','fe-invoices-label-'+id,{},labelText);
    l.setAttribute('for', input.id);
    f.appendChild(l); f.appendChild(input); formView.appendChild(f); return f;
  }
  const customerEl = ctx.html('input','fe-invoices-customer-id',{type:'text',placeholder:'Customer ID'},'');
  makeField('customer-id','Customer ID',customerEl);
  const amountEl = ctx.html('input','fe-invoices-amount',{type:'number',step:'0.01',min:'0',placeholder:'0.00'},'');
  makeField('amount','Amount',amountEl);
  const dueEl = ctx.html('input','fe-invoices-due-date',{type:'date'},'');
  makeField('due-date','Due Date',dueEl);
  const statusEl = ctx.html('select','fe-invoices-status',{},'');
  [['draft','Draft'],['sent','Sent'],['paid','Paid'],['overdue','Overdue'],['cancelled','Cancelled']].forEach(function(o){ const op=document.createElement('option'); op.value=o[0]; op.textContent=o[1]; statusEl.appendChild(op); });
  makeField('status','Status',statusEl);
  const actions = ctx.html('div','fe-invoices-actions',{'class':'fe-invoices-actions'},'');
  const saveBtn = ctx.html('button','fe-invoices-save',{type:'button'},'Save Invoice');
  const cancelBtn = ctx.html('button','fe-invoices-cancel',{type:'button'},'Cancel');
  actions.appendChild(saveBtn); actions.appendChild(cancelBtn);
  formView.appendChild(actions);
  root.appendChild(formView);
  function clearFormFn(){ invoiceIdEl.value=''; customerEl.value=''; amountEl.value=''; dueEl.value=''; statusEl.value='draft'; }
  function getFormFn(){ return { invoice_id: invoiceIdEl.value || null, customer_id: customerEl.value.trim(), amount: amountEl.value==='' ? null : Number(amountEl.value), due_date: dueEl.value || null, status: statusEl.value }; }
  function setFormFn(data){ const d=data||{}; invoiceIdEl.value=d.invoice_id||''; customerEl.value=d.customer_id||''; amountEl.value=(d.amount===undefined||d.amount===null)?'':String(d.amount); dueEl.value=d.due_date||''; if(d.status) statusEl.value=d.status; }
  function showListFn(){ listView.style.display='block'; formView.style.display='none'; }
  function showCreateFn(){ clearFormFn(); formTitle.textContent='Create Invoice'; listView.style.display='none'; formView.style.display='block'; }
  function showEditFn(data){ setFormFn(data||{}); formTitle.textContent='Edit Invoice'; listView.style.display='none'; formView.style.display='block'; }
  ctx.expose('renderRows', function(rows){ const list=Array.isArray(rows)?rows:[]; tbody.textContent=''; list.forEach(function(r){ const tr=document.createElement('tr'); const vals=[r.invoice_id||r.id||'', r.customer_id||'', (r.amount===undefined||r.amount===null)?'':String(r.amount), r.due_date||'', r.status||'']; vals.forEach(function(v){ const td=document.createElement('td'); td.textContent=v; tr.appendChild(td); }); tbody.appendChild(tr); }); emptyEl.style.display=list.length?'none':'block'; }, 'render invoice rows into table');
  ctx.expose('getForm', getFormFn, 'get create/edit form values');
  ctx.expose('setForm', setFormFn, 'set create/edit form values');
  ctx.expose('clearForm', clearFormFn, 'clear create/edit form');
  ctx.expose('getSearch', function(){ return searchEl.value; }, 'get search text');
  ctx.expose('getStatusFilter', function(){ return filterEl.value; }, 'get status filter value');
  ctx.expose('setError', function(msg){ if(!msg){ errorEl.style.display='none'; errorEl.textContent=''; } else { errorEl.textContent=String(msg); errorEl.style.display='block'; } }, 'show error message');
  ctx.expose('clearError', function(){ errorEl.textContent=''; errorEl.style.display='none'; }, 'clear error message');
  ctx.expose('showList', showListFn, 'show list view');
  ctx.expose('showCreate', showCreateFn, 'show create form view');
  ctx.expose('showEdit', showEditFn, 'show edit form view with optional data');
  ctx.expose('showForm', function(mode,data){ if(mode==='edit'){ showEditFn(data); } else { showCreateFn(); if(data) setFormFn(data); } }, 'show create or edit form view');
  ctx.render('fe-invoices-root');
}
)(ctx); }
// <<< draw
