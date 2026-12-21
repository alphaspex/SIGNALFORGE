// >>> draw
function draw(ctx) { return (
(ctx) => {
  const styleEl = ctx.html('style','bookings-style',{}, '.bookings-wrap{font-family:system-ui,sans-serif;max-width:1100px;margin:0 auto;padding:16px;color:#111;background:#fff} .bookings-wrap *{box-sizing:border-box} .bookings-toolbar{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0} .bookings-toolbar input,.bookings-toolbar select,.bookings-form input,.bookings-form select{padding:8px;border:1px solid #888;border-radius:6px;background:#fff;color:#111} .bookings-table-wrap{overflow-x:auto} .bookings-table{width:100%;border-collapse:collapse;min-width:640px} .bookings-table th,.bookings-table td{border:1px solid #bbb;padding:8px;text-align:left} .bookings-error{background:#fee;color:#900;border:1px solid #900;padding:10px;border-radius:6px;margin:10px 0} .bookings-form{display:grid;gap:10px;max-width:520px} .bookings-form label{display:grid;gap:4px} .bookings-btn{padding:8px 14px;border-radius:6px;border:1px solid #555;cursor:pointer;background:#eee;color:#111} @media (prefers-color-scheme: dark){.bookings-wrap{color:#eee;background:#111}.bookings-toolbar input,.bookings-toolbar select,.bookings-form input,.bookings-form select{background:#222;color:#eee;border-color:#666}.bookings-table th,.bookings-table td{border-color:#555}.bookings-btn{background:#333;color:#eee;border-color:#888}.bookings-error{background:#400;color:#fbb}} @media (max-width:640px){.bookings-wrap{padding:10px}.bookings-toolbar{flex-direction:column}}');
  const root = ctx.html('div','bookings-wrap',{class:'bookings-wrap'});
  const heading = ctx.html('h1','bookings-heading',{},'Bookings'); root.appendChild(heading);
  const errorEl = ctx.html('div','bookings-error',{class:'bookings-error',role:'alert',style:'display:none'}); root.appendChild(errorEl);
  const listView = ctx.html('section','bookings-list-view',{}); root.appendChild(listView);
  const toolbar = ctx.html('div','bookings-toolbar',{class:'bookings-toolbar'}); listView.appendChild(toolbar);
  const searchEl = ctx.html('input','bookings-search',{type:'search',placeholder:'Search bookings',name:'search','aria-label':'Search bookings'}); toolbar.appendChild(searchEl);
  const filterEl = ctx.html('select','bookings-status-filter',{name:'status_filter','aria-label':'Filter by status'}); toolbar.appendChild(filterEl);
  [['','All statuses'],['pending','Pending'],['confirmed','Confirmed'],['cancelled','Cancelled'],['completed','Completed']].forEach((o,i)=>{ const opt=ctx.html('option','bookings-filter-opt-'+i,{value:o[0]},o[1]); filterEl.appendChild(opt); });
  const createBtn = ctx.html('button','bookings-create-btn',{class:'bookings-btn',type:'button'},'Create booking'); toolbar.appendChild(createBtn);
  const tableWrap = ctx.html('div','bookings-table-wrap',{class:'bookings-table-wrap'}); listView.appendChild(tableWrap);
  const table = ctx.html('table','bookings-table',{class:'bookings-table'}); tableWrap.appendChild(table);
  const thead = ctx.html('thead','bookings-thead',{}); table.appendChild(thead);
  const headRow = ctx.html('tr','bookings-head-row',{}); thead.appendChild(headRow);
  ['Booking ID','Customer ID','Title','Status','Date','Actions'].forEach((h,i)=>{ const th=ctx.html('th','bookings-th-'+i,{},h); headRow.appendChild(th); });
  const tbody = ctx.html('tbody','bookings-tbody',{}); table.appendChild(tbody);
  const emptyEl = ctx.html('p','bookings-empty',{},'No bookings found.'); listView.appendChild(emptyEl);
  const formView = ctx.html('section','bookings-form-view',{style:'display:none'}); root.appendChild(formView);
  const formHeading = ctx.html('h2','bookings-form-heading',{},'Booking'); formView.appendChild(formHeading);
  const form = ctx.html('form','bookings-form',{class:'bookings-form',novalidate:'novalidate'}); formView.appendChild(form);
  const mkField=(labelText,id,type)=>{ const lab=ctx.html('label','bookings-label-'+id,{},labelText); const inp=ctx.html('input',id,{type:type,name:id,id:id}); lab.appendChild(inp); form.appendChild(lab); return inp; };
  const customerEl = mkField('Customer ID','bookings-customer_id','text'); customerEl.setAttribute('name','customer_id');
  const titleEl = mkField('Title','bookings-title','text'); titleEl.setAttribute('name','title');
  const statusLab = ctx.html('label','bookings-label-status',{},'Status'); form.appendChild(statusLab);
  const statusEl = ctx.html('select','bookings-status',{name:'status',id:'bookings-status'}); statusLab.appendChild(statusEl);
  [['pending','Pending'],['confirmed','Confirmed'],['cancelled','Cancelled'],['completed','Completed']].forEach((o,i)=>{ const opt=ctx.html('option','bookings-status-opt-'+i,{value:o[0]},o[1]); statusEl.appendChild(opt); });
  const dateEl = mkField('Date','bookings-date','date'); dateEl.setAttribute('name','date');
  const submitBtn = ctx.html('button','bookings-submit',{class:'bookings-btn',type:'submit'},'Save booking'); form.appendChild(submitBtn);
  const cancelBtn = ctx.html('button','bookings-cancel',{class:'bookings-btn',type:'button'},'Cancel'); form.appendChild(cancelBtn);
  let currentBookingId = '';
  const controls=[searchEl,filterEl,createBtn,customerEl,titleEl,statusEl,dateEl,submitBtn,cancelBtn];
  const setBookings=(rows)=>{ tbody.textContent=''; const list=Array.isArray(rows)?rows:[]; emptyEl.style.display=list.length?'none':'block'; list.forEach((r,i)=>{ const tr=ctx.html('tr','bookings-row-'+i,{}); tbody.appendChild(tr); const vals=[String(r.booking_id||r.id||''),String(r.customer_id||''),String(r.title||''),String(r.status||''),String(r.date||'')]; vals.forEach((v,j)=>{ const td=ctx.html('td','bookings-cell-'+i+'-'+j,{},v); tr.appendChild(td); }); const act=ctx.html('td','bookings-cell-'+i+'-actions',{}); tr.appendChild(act); const editBtn=ctx.html('button','bookings-edit-'+i,{class:'bookings-btn',type:'button','data-booking-id':String(r.booking_id||r.id||'')},'Edit'); act.appendChild(editBtn); }); };
  const setError=(msg)=>{ errorEl.textContent=msg?String(msg):''; errorEl.style.display=msg?'block':'none'; };
  const clearError=()=>setError('');
  const getFormValues=()=>({booking_id:currentBookingId,customer_id:customerEl.value,title:titleEl.value,status:statusEl.value,date:dateEl.value});
  const setFormValues=(v)=>{ const d=v||{}; currentBookingId=String(d.booking_id||d.id||currentBookingId||''); if(d.customer_id!==undefined)customerEl.value=String(d.customer_id); if(d.title!==undefined)titleEl.value=String(d.title); if(d.status!==undefined)statusEl.value=String(d.status); if(d.date!==undefined)dateEl.value=String(d.date); };
  const clearForm=()=>{ currentBookingId=''; customerEl.value=''; titleEl.value=''; statusEl.value='pending'; dateEl.value=''; };
  const showList=()=>{ listView.style.display='block'; formView.style.display='none'; };
  const showCreate=()=>{ clearForm(); formHeading.textContent='Create booking'; listView.style.display='none'; formView.style.display='block'; };
  const showUpdate=(v)=>{ if(v)setFormValues(v); formHeading.textContent='Edit booking'; listView.style.display='none'; formView.style.display='block'; };
  const setControlsEnabled=(enabled)=>{ controls.forEach(c=>{ c.disabled=!enabled; }); };
  ctx.expose('setBookings',setBookings,'render bookings rows into table');
  ctx.expose('renderBookings',setBookings,'render bookings rows into table');
  ctx.expose('setError',setError,'show error message');
  ctx.expose('clearError',clearError,'clear error message');
  ctx.expose('getFormValues',getFormValues,'get customer_id title status date and booking_id');
  ctx.expose('setFormValues',setFormValues,'set form values including date');
  ctx.expose('clearForm',clearForm,'clear form values');
  ctx.expose('getSearchValue',()=>searchEl.value,'get search input value');
  ctx.expose('getStatusFilter',()=>filterEl.value,'get status filter value');
  ctx.expose('showCreate',showCreate,'show create form');
  ctx.expose('showList',showList,'show bookings list');
  ctx.expose('showUpdate',showUpdate,'show edit form optionally with values');
  ctx.expose('setControlsEnabled',setControlsEnabled,'enable or disable controls for double-submit guard');
  ctx.expose('setControlsDisabled',(d)=>setControlsEnabled(!d),'disable or enable controls');
  ctx.expose('getBookingId',()=>currentBookingId,'get current booking_id for update');
  ctx.render('fe-bookings-root');
}
)(ctx); }
// <<< draw
