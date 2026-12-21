// >>> draw
function draw(ctx) { return (
(ctx) => {
  const styleEl = ctx.html('style', 'fe-notif-style', {}, '@media (prefers-color-scheme: dark){.fe-notif-root{--bg:#111827;--fg:#f3f4f6;--muted:#9ca3af;--border:#374151;--input:#1f2937;--accent:#60a5fa}} .fe-notif-root{--bg:#ffffff;--fg:#111827;--muted:#6b7280;--border:#d1d5db;--input:#ffffff;--accent:#2563eb;background:var(--bg);color:var(--fg);font-family:system-ui,sans-serif;padding:16px;box-sizing:border-box;width:100%} .fe-notif-root *{box-sizing:border-box} .fe-notif-table-wrap{overflow-x:auto} .fe-notif-table{width:100%;border-collapse:collapse;min-width:560px} .fe-notif-table th,.fe-notif-table td{border:1px solid var(--border);padding:8px;text-align:left;vertical-align:top} .fe-notif-input,.fe-notif-select,.fe-notif-textarea{width:100%;padding:8px;border:1px solid var(--border);border-radius:6px;background:var(--input);color:var(--fg)} .fe-notif-btn{padding:8px 14px;border:1px solid var(--border);border-radius:6px;background:var(--accent);color:#fff;cursor:pointer} .fe-notif-btn-secondary{background:var(--input);color:var(--fg)} .fe-notif-btn:disabled,.fe-notif-input:disabled,.fe-notif-select:disabled,.fe-notif-textarea:disabled{opacity:.55;cursor:not-allowed} @media (max-width:640px){.fe-notif-controls{flex-direction:column;align-items:stretch}.fe-notif-root{padding:10px}}');
  const root = ctx.html('div', 'fe-notif-root', {class: 'fe-notif-root'});
  const errorEl = ctx.html('div', 'fe-notif-error', {role: 'alert', style: 'display:none;color:#b91c1c;border:1px solid #fca5a5;background:#fef2f2;padding:10px;border-radius:6px;margin-bottom:12px'});
  const listView = ctx.html('section', 'fe-notif-list-view', {});
  const listTitle = ctx.html('h2', 'fe-notif-list-title', {}, 'Notifications');
  const newBtn = ctx.html('button', 'fe-notif-new-btn', {type: 'button', class: 'fe-notif-btn'}, 'New Notification');
  const controls = ctx.html('div', 'fe-notif-controls', {class: 'fe-notif-controls', style: 'display:flex;gap:12px;flex-wrap:wrap;align-items:end;margin:12px 0'});
  const searchWrap = ctx.html('div', 'fe-notif-search-wrap', {style: 'flex:1;min-width:180px'});
  const searchLabel = ctx.html('label', 'fe-notif-search-label', {for: 'fe-notif-search'}, 'Search');
  const searchEl = ctx.html('input', 'fe-notif-search', {type: 'search', class: 'fe-notif-input', placeholder: 'Search title or message'});
  const filterWrap = ctx.html('div', 'fe-notif-status-filter-wrap', {style: 'min-width:160px'});
  const filterLabel = ctx.html('label', 'fe-notif-status-filter-label', {for: 'fe-notif-status-filter'}, 'Status');
  const filterEl = ctx.html('select', 'fe-notif-status-filter', {class: 'fe-notif-select'});
  filterEl.innerHTML = '<option value="">All statuses</option><option value="pending">pending</option><option value="sent">sent</option><option value="read">read</option><option value="failed">failed</option>';
  const tableWrap = ctx.html('div', 'fe-notif-table-wrap', {class: 'fe-notif-table-wrap'});
  const tableEl = ctx.html('table', 'fe-notif-table', {class: 'fe-notif-table'});
  tableEl.innerHTML = '<thead><tr><th>Title</th><th>Message</th><th>Due Date</th><th>Status</th><th>Actions</th></tr></thead>';
  const tbodyEl = ctx.html('tbody', 'fe-notif-tbody', {});
  const emptyEl = ctx.html('p', 'fe-notif-empty', {style: 'color:var(--muted)'}, 'No notifications found.');
  const formView = ctx.html('section', 'fe-notif-form-view', {style: 'display:none'});
  const formTitle = ctx.html('h2', 'fe-notif-form-title', {}, 'Create Notification');
  const formEl = ctx.html('form', 'fe-notif-form', {style: 'display:grid;gap:12px;max-width:640px'});
  const idEl = ctx.html('input', 'fe-notif-id', {type: 'hidden'});
  const titleLabel = ctx.html('label', 'fe-notif-title-label', {for: 'fe-notif-title-input'}, 'Title');
  const titleEl = ctx.html('input', 'fe-notif-title-input', {type: 'text', class: 'fe-notif-input', placeholder: 'Title'});
  const msgLabel = ctx.html('label', 'fe-notif-message-label', {for: 'fe-notif-message-input'}, 'Message');
  const msgEl = ctx.html('textarea', 'fe-notif-message-input', {class: 'fe-notif-textarea', rows: '4', placeholder: 'Message'});
  const dueLabel = ctx.html('label', 'fe-notif-due-label', {for: 'fe-notif-due-input'}, 'Due Date');
  const dueEl = ctx.html('input', 'fe-notif-due-input', {type: 'date', class: 'fe-notif-input'});
  const statusLabel = ctx.html('label', 'fe-notif-status-label', {for: 'fe-notif-status-input'}, 'Status');
  const statusEl = ctx.html('select', 'fe-notif-status-input', {class: 'fe-notif-select'});
  statusEl.innerHTML = '<option value="pending">pending</option><option value="sent">sent</option><option value="read">read</option><option value="failed">failed</option>';
  const actionsWrap = ctx.html('div', 'fe-notif-form-actions', {style: 'display:flex;gap:10px;flex-wrap:wrap'});
  const saveBtn = ctx.html('button', 'fe-notif-save-btn', {type: 'submit', class: 'fe-notif-btn'}, 'Save');
  const cancelBtn = ctx.html('button', 'fe-notif-cancel-btn', {type: 'button', class: 'fe-notif-btn fe-notif-btn-secondary'}, 'Cancel');
  const esc = (v) => String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  const setControlsEnabled = (enabled) => { root.querySelectorAll('input,select,textarea,button').forEach((el) => { el.disabled = !enabled; }); };
  const clearForm = () => { idEl.value = ''; titleEl.value = ''; msgEl.value = ''; dueEl.value = ''; statusEl.value = 'pending'; };
  const showListView = () => { listView.style.display = ''; formView.style.display = 'none'; };
  const showCreateView = () => { clearForm(); formTitle.textContent = 'Create Notification'; listView.style.display = 'none'; formView.style.display = ''; };
  const showUpdateView = () => { formTitle.textContent = 'Edit Notification'; listView.style.display = 'none'; formView.style.display = ''; };
  ctx.expose('renderRows', (rows) => { const list = Array.isArray(rows) ? rows : []; if (!list.length) { tbodyEl.innerHTML = ''; emptyEl.style.display = ''; return; } emptyEl.style.display = 'none'; tbodyEl.innerHTML = list.map((r) => { const id = esc(r.notification_id || r.id || ''); return '<tr data-notification-id="' + id + '"><td>' + esc(r.title) + '</td><td>' + esc(r.message) + '</td><td>' + esc(r.due_date) + '</td><td>' + esc(r.status) + '</td><td><button type="button" class="fe-notif-btn fe-notif-btn-secondary" data-action="edit" data-notification-id="' + id + '">Edit</button></td></tr>'; }).join(''); }, 'render notification rows into table body');
  ctx.expose('setError', (msg) => { errorEl.textContent = msg ? String(msg) : ''; errorEl.style.display = msg ? '' : 'none'; }, 'set error message');
  ctx.expose('clearError', () => { errorEl.textContent = ''; errorEl.style.display = 'none'; }, 'clear error message');
  ctx.expose('getSearch', () => searchEl.value || '', 'get search filter value');
  ctx.expose('getStatusFilter', () => filterEl.value || '', 'get status filter value');
  ctx.expose('getFilters', () => ({search: searchEl.value || '', status: filterEl.value || ''}), 'get search and status filters');
  ctx.expose('getFormValues', () => ({notification_id: idEl.value || '', title: titleEl.value || '', message: msgEl.value || '', due_date: dueEl.value || '', status: statusEl.value || ''}), 'get form values including hidden notification_id');
  ctx.expose('setFormValues', (v) => { const vals = v || {}; idEl.value = vals.notification_id || vals.id || ''; titleEl.value = vals.title || ''; msgEl.value = vals.message || ''; dueEl.value = vals.due_date || ''; if (vals.status) statusEl.value = String(vals.status); }, 'set form values including hidden notification_id');
  ctx.expose('clearForm', clearForm, 'clear form values including hidden notification_id');
  ctx.expose('showListView', showListView, 'show list view');
  ctx.expose('showCreateView', showCreateView, 'show create view with cleared form');
  ctx.expose('showUpdateView', showUpdateView, 'show update/edit view');
  ctx.expose('setControlsEnabled', setControlsEnabled, 'enable or disable all controls for double-submit guard');
  ctx.expose('enableControls', () => setControlsEnabled(true), 'enable all controls');
  ctx.expose('disableControls', () => setControlsEnabled(false), 'disable all controls');
  ctx.render('fe-notifications');
}
)(ctx); }
// <<< draw
