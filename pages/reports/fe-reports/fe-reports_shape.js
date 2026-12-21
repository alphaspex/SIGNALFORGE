// >>> draw
function draw(ctx) { return (
(ctx) => {
  const css = '.fr-root{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#111827;background:#ffffff;border:1px solid #e5e7eb;border-radius:12px;padding:20px;max-width:1100px;margin:0 auto;box-sizing:border-box}.fr-title{font-size:22px;font-weight:700;margin:0 0 4px}.fr-sub{color:#6b7280;font-size:14px;margin:0 0 16px}.fr-error{background:#fef2f2;color:#991b1b;border:1px solid #fecaca;border-radius:8px;padding:10px 12px;margin:0 0 14px;font-size:14px}.fr-toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:0 0 14px}.fr-input,.fr-select,.fr-textarea{border:1px solid #d1d5db;border-radius:8px;padding:9px 11px;font-size:14px;background:#fff;color:#111827;box-sizing:border-box}.fr-input{flex:1 1 220px}.fr-btn{border:1px solid #d1d5db;background:#111827;color:#fff;border-radius:8px;padding:9px 14px;font-size:14px;cursor:pointer}.fr-btn-secondary{background:#fff;color:#111827}.fr-btn:disabled,.fr-input:disabled,.fr-select:disabled,.fr-textarea:disabled{opacity:.55;cursor:not-allowed}.fr-table-wrap{overflow-x:auto;border:1px solid #e5e7eb;border-radius:10px}.fr-table{width:100%;border-collapse:collapse;font-size:14px;min-width:640px}.fr-table th{text-align:left;background:#f9fafb;color:#374151;padding:11px 12px;border-bottom:1px solid #e5e7eb;white-space:nowrap}.fr-table td{padding:11px 12px;border-bottom:1px solid #f3f4f6;color:#111827;vertical-align:top}.fr-empty{color:#6b7280;text-align:center;padding:22px}.fr-form{display:grid;grid-template-columns:1fr 1fr;gap:14px}.fr-field{display:flex;flex-direction:column;gap:6px}.fr-field label{font-size:13px;font-weight:600;color:#374151}.fr-field-full{grid-column:1/-1}.fr-actions{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}.fr-badge{display:inline-block;padding:2px 8px;border-radius:999px;background:#eef2ff;color:#3730a3;font-size:12px;font-weight:600}@media(max-width:640px){.fr-root{padding:14px;border-radius:10px}.fr-form{grid-template-columns:1fr}.fr-title{font-size:19px}}@media(prefers-color-scheme:dark){.fr-root{background:#111827;color:#f9fafb;border-color:#374151}.fr-sub{color:#9ca3af}.fr-error{background:#450a0a;color:#fecaca;border-color:#7f1d1d}.fr-input,.fr-select,.fr-textarea{background:#1f2937;color:#f9fafb;border-color:#4b5563}.fr-btn{background:#f9fafb;color:#111827;border-color:#f9fafb}.fr-btn-secondary{background:#1f2937;color:#f9fafb;border-color:#4b5563}.fr-table-wrap{border-color:#374151}.fr-table th{background:#1f2937;color:#e5e7eb;border-bottom-color:#374151}.fr-table td{color:#f9fafb;border-bottom-color:#1f2937}.fr-empty{color:#9ca3af}.fr-field label{color:#d1d5db}.fr-badge{background:#312e81;color:#c7d2fe}}';
  ctx.html('style','fe-reports-style',{},css);
  const root = ctx.html('div','fe-reports',{class:'fr-root'});
  ctx.html('h1','fe-reports-heading',{class:'fr-title'},'Reports');
  ctx.html('p','fe-reports-subtitle',{class:'fr-sub'},'Create, generate and review reports.');
  const err = ctx.html('div','fe-reports-error',{class:'fr-error',role:'alert',style:'display:none'},'');
  const toolbar = ctx.html('div','fe-reports-toolbar',{class:'fr-toolbar'});
  const search = ctx.html('input','fe-reports-search',{class:'fr-input',type:'search',placeholder:'Search reports...','aria-label':'Search reports'});
  const statusFilter = ctx.html('select','fe-reports-status-filter',{class:'fr-select','aria-label':'Filter by status'});
  ctx.html('option','fe-reports-status-all',{value:''},'All statuses');
  ctx.html('option','fe-reports-status-draft',{value:'draft'},'Draft');
  ctx.html('option','fe-reports-status-pending',{value:'pending'},'Pending');
  ctx.html('option','fe-reports-status-ready',{value:'ready'},'Ready');
  ctx.html('option','fe-reports-status-failed',{value:'failed'},'Failed');
  const btnCreate = ctx.html('button','fe-reports-show-create',{class:'fr-btn fr-btn-secondary',type:'button'},'New Report');
  const btnGenerate = ctx.html('button','fe-reports-show-generate',{class:'fr-btn',type:'button'},'Generate Report');
  const listView = ctx.html('div','fe-reports-list-view',{});
  const wrap = ctx.html('div','fe-reports-table-wrap',{class:'fr-table-wrap'});
  const table = ctx.html('table','fe-reports-table',{class:'fr-table'});
  const thead = ctx.html('thead','fe-reports-thead',{});
  const headRow = ctx.html('tr','fe-reports-head-row',{});
  ctx.html('th','fe-reports-th-id',{},'Report ID');
  ctx.html('th','fe-reports-th-title',{},'Title');
  ctx.html('th','fe-reports-th-module',{},'Module');
  ctx.html('th','fe-reports-th-status',{},'Status');
  ctx.html('th','fe-reports-th-config',{},'Config');
  const tbody = ctx.html('tbody','fe-reports-tbody',{});
  ctx.html('tr','fe-reports-empty-row',{},'');
  const emptyCell = ctx.html('td','fe-reports-empty',{class:'fr-empty',colspan:'5'},'No reports yet');
  const formView = ctx.html('div','fe-reports-form-view',{style:'display:none'});
  const formTitle = ctx.html('h2','fe-reports-form-title',{class:'fr-title',style:'font-size:18px'},'Create Report');
  const form = ctx.html('div','fe-reports-form',{class:'fr-form'});
  ctx.html('div','fe-reports-field-title',{class:'fr-field'});
  ctx.html('label','fe-reports-label-title',{for:'fe-reports-title'},'Title');
  const titleInput = ctx.html('input','fe-reports-title',{class:'fr-input',type:'text',placeholder:'Report title'});
  ctx.html('div','fe-reports-field-module',{class:'fr-field'});
  ctx.html('label','fe-reports-label-module',{for:'fe-reports-module-id'},'Module ID');
  const moduleInput = ctx.html('input','fe-reports-module-id',{class:'fr-input',type:'text',placeholder:'module_id'});
  ctx.html('div','fe-reports-field-config',{class:'fr-field fr-field-full'});
  ctx.html('label','fe-reports-label-config',{for:'fe-reports-config-value'},'Config Value');
  const configInput = ctx.html('textarea','fe-reports-config-value',{class:'fr-textarea',rows:'4',placeholder:'config_value'});
  ctx.html('div','fe-reports-field-status',{class:'fr-field'});
  ctx.html('label','fe-reports-label-status',{for:'fe-reports-status'},'Status');
  const statusSelect = ctx.html('select','fe-reports-status',{class:'fr-select','aria-label':'Status'});
  ctx.html('option','fe-reports-form-status-draft',{value:'draft'},'Draft');
  ctx.html('option','fe-reports-form-status-pending',{value:'pending'},'Pending');
  ctx.html('option','fe-reports-form-status-ready',{value:'ready'},'Ready');
  ctx.html('option','fe-reports-form-status-failed',{value:'failed'},'Failed');
  const actions = ctx.html('div','fe-reports-form-actions',{class:'fr-actions fr-field-full'});
  const submitBtn = ctx.html('button','fe-reports-submit',{class:'fr-btn',type:'button'},'Create Report');
  const cancelBtn = ctx.html('button','fe-reports-cancel',{class:'fr-btn fr-btn-secondary',type:'button'},'Cancel');
  const controls = [search,statusFilter,btnCreate,btnGenerate,titleInput,moduleInput,configInput,statusSelect,submitBtn,cancelBtn];
  const esc = (v) => String(v == null ? '' : v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
  const setEnabled = (enabled) => { controls.forEach((c) => { if (c) c.disabled = !enabled; }); };
  const renderReports = (reports) => {
    const list = Array.isArray(reports) ? reports : [];
    if (!list.length) { tbody.innerHTML = '<tr><td class="fr-empty" colspan="5">No reports yet</td></tr>'; return; }
    tbody.innerHTML = list.map((r) => {
      const o = r || {};
      const id = o.report_id != null ? o.report_id : (o.id != null ? o.id : '');
      const status = o.status != null ? o.status : '';
      return '<tr><td>' + esc(id) + '</td><td>' + esc(o.title) + '</td><td>' + esc(o.module_id) + '</td><td><span class="fr-badge">' + esc(status) + '</span></td><td>' + esc(o.config_value) + '</td></tr>';
    }).join('');
  };
  const showList = () => { listView.style.display = ''; formView.style.display = 'none'; };
  const showCreate = () => { formTitle.textContent = 'Create Report'; submitBtn.textContent = 'Create Report'; listView.style.display = 'none'; formView.style.display = ''; };
  const showGenerate = () => { formTitle.textContent = 'Generate Report'; submitBtn.textContent = 'Generate Report'; listView.style.display = 'none'; formView.style.display = ''; };
  ctx.expose('getSearchValue', () => search.value || '', 'get current search text');
  ctx.expose('getStatusFilter', () => statusFilter.value || '', 'get current status filter value');
  ctx.expose('getFormValues', () => ({ title: titleInput.value || '', module_id: moduleInput.value || '', config_value: configInput.value || '', status: statusSelect.value || '' }), 'get create/generate form values');
  ctx.expose('setError', (msg) => { err.textContent = msg ? String(msg) : ''; err.style.display = msg ? '' : 'none'; }, 'show error message');
  ctx.expose('clearError', () => { err.textContent = ''; err.style.display = 'none'; }, 'clear error message');
  ctx.expose('renderReports', renderReports, 'render reports table rows');
  ctx.expose('setReports', renderReports, 'alias for renderReports');
  ctx.expose('setControlsEnabled', () => setEnabled(true), 'enable all controls');
  ctx.expose('setControlsDisabled', () => setEnabled(false), 'disable all controls for double-submit guard');
  ctx.expose('showList', showList, 'show reports list view');
  ctx.expose('showCreate', showCreate, 'show create report form');
  ctx.expose('showGenerate', showGenerate, 'show generate report form');
  ctx.render('app-root');
}
)(ctx); }
// <<< draw
