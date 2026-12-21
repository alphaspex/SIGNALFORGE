// >>> wireEmployees
function wireEmployees(ctx) { return (
(ctx) => {
  const ROLES = ['Administrator','Manager','Staff','Regular user'];
  let busy = false;
  let pendingMode = null;
  let pendingLoad = false;
  let editingId = '';
  let cached = [];
  let lastActorRole = '';
  let lastErrorMessage = '';
  const q = (method, arg) => {
    try {
      if (typeof ctx.shapeQuery === 'function') {
        return (arg === undefined) ? ctx.shapeQuery('fe-employees', method) : ctx.shapeQuery('fe-employees', method, arg);
      }
    } catch (e) {}
    return undefined;
  };
  const onSignal = (name, handler) => {
    try { if (typeof ctx.onSignal === 'function') { ctx.onSignal(name, handler); return; } } catch (e) {}
    try { if (typeof ctx.onSignalMessage === 'function') { ctx.onSignalMessage(name, handler); return; } } catch (e) {}
    try { if (typeof ctx.listenSignal === 'function') { ctx.listenSignal(name, handler); return; } } catch (e) {}
  };
  const onDom = (event, targetId, handler) => {
    try { if (typeof ctx.on === 'function') ctx.on(event, targetId, handler); } catch (e) {}
  };
  try { ctx.declareSignal('EMPLOYEES_LOAD', {actor_role:'string', status:'string'}, 'load employees'); } catch(e) {}
  try { ctx.declareSignal('EMPLOYEE_CREATE_REQUEST', {actor_role:'string', email:'string', name:'string', role:'string', status:'string'}, 'create employee'); } catch(e) {}
  try { ctx.declareSignal('EMPLOYEE_UPDATE_REQUEST', {actor_role:'string', email:'string', employee_id:'string', name:'string', role:'string', status:'string'}, 'update employee'); } catch(e) {}
  const rememberActor = (p) => { if (p && typeof p.actor_role === 'string' && p.actor_role) lastActorRole = p.actor_role; };
  const hasList = (p) => !!p && (Array.isArray(p) || Array.isArray(p.employees) || Array.isArray(p.rows) || Array.isArray(p.data) || Array.isArray(p.items) || Array.isArray(p.results));
  const extractList = (p) => {
    if (!p) return [];
    if (Array.isArray(p)) return p;
    if (Array.isArray(p.employees)) return p.employees;
    if (Array.isArray(p.rows)) return p.rows;
    if (Array.isArray(p.data)) return p.data;
    if (Array.isArray(p.items)) return p.items;
    if (Array.isArray(p.results)) return p.results;
    return [];
  };
  const extractMessage = (p) => {
    if (!p) return 'Request failed';
    if (typeof p === 'string') return p;
    return p.message || p.error || p.error_message || p.detail || 'Request failed';
  };
  const doLoad = () => {
    if (busy) return;
    let status = '';
    try { status = q('getStatusFilter') || ''; } catch(e) {}
    pendingLoad = true;
    try { ctx.emit('EMPLOYEES_LOAD', {actor_role: lastActorRole || '', status: String(status)}); } catch(e) {}
  };
  const validate = (v, requireId) => {
    const name = String((v && v.name) || '').trim();
    const email = String((v && v.email) || '').trim();
    const role = String((v && v.role) || '').trim();
    const status = String((v && v.status) || '').trim();
    const employee_id = String((v && (v.employee_id || v.id)) || editingId || '').trim();
    if (!name) { q('setError', 'Name is required'); return null; }
    if (!email) { q('setError', 'Email is required'); return null; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { q('setError', 'Invalid email format'); return null; }
    if (!role) { q('setError', 'Role is required'); return null; }
    if (ROLES.indexOf(role) === -1) { q('setError', 'Invalid role'); return null; }
    if (!status) { q('setError', 'Status is required'); return null; }
    if (requireId && !employee_id) { q('setError', 'Employee ID is required'); return null; }
    return {employee_id, name, email, role, status};
  };
  const submit = (forceMode) => {
    if (busy) return;
    let values = {};
    try { values = q('getFormValues') || {}; } catch(e) {}
    const formId = String((values && (values.employee_id || values.id)) || editingId || '').trim();
    const isUpdate = forceMode ? (forceMode === 'update') : !!formId;
    const valid = validate(values, isUpdate);
    if (!valid) return;
    q('clearError');
    lastErrorMessage = '';
    busy = true;
    pendingMode = isUpdate ? 'update' : 'create';
    try { q('setFormEnabled', false); } catch(e) {}
    try { q('setControlsEnabled', false); } catch(e) {}
    if (isUpdate) {
      try { ctx.emit('EMPLOYEE_UPDATE_REQUEST', {actor_role: lastActorRole || '', email: valid.email, employee_id: valid.employee_id, name: valid.name, role: valid.role, status: valid.status}); } catch(e) {}
    } else {
      try { ctx.emit('EMPLOYEE_CREATE_REQUEST', {actor_role: lastActorRole || '', email: valid.email, name: valid.name, role: valid.role, status: valid.status}); } catch(e) {}
    }
  };
  const handleLoaded = (p) => {
    rememberActor(p);
    if (busy && pendingMode) return;
    pendingLoad = false;
    if (hasList(p)) cached = extractList(p);
    try { q('renderEmployees', cached); } catch(e) {}
  };
  const handleSaved = (p) => {
    rememberActor(p);
    if (!busy && !pendingMode) return;
    busy = false;
    pendingMode = null;
    pendingLoad = false;
    editingId = '';
    lastErrorMessage = '';
    try { q('setFormEnabled', true); } catch(e) {}
    try { q('setControlsEnabled', true); } catch(e) {}
    const hadList = hasList(p);
    if (hadList) { cached = extractList(p); try { q('renderEmployees', cached); } catch(e) {} }
    try { q('clearForm'); } catch(e) {}
    try { q('clearError'); } catch(e) {}
    try { q('showList'); } catch(e) {}
    if (!hadList) doLoad();
  };
  const handleError = (p) => {
    rememberActor(p);
    const msg = extractMessage(p);
    const wasBusy = busy || !!pendingMode;
    const wasLoad = pendingLoad;
    if (!wasBusy && !wasLoad && msg === lastErrorMessage) return;
    busy = false;
    pendingMode = null;
    pendingLoad = false;
    lastErrorMessage = msg;
    try { q('setFormEnabled', true); } catch(e) {}
    try { q('setControlsEnabled', true); } catch(e) {}
    try { q('setError', msg); } catch(e) {}
  };
  ['EMPLOYEES_LOADED','EMPLOYEE_LOADED','EMPLOYEES_LOAD_SUCCESS','EMPLOYEE_LIST_LOADED','EMPLOYEES_RESPONSE'].forEach((n)=>onSignal(n, handleLoaded));
  ['EMPLOYEE_SAVED','EMPLOYEE_CREATE_SUCCESS','EMPLOYEE_UPDATE_SUCCESS','EMPLOYEE_CREATED','EMPLOYEE_UPDATED','EMPLOYEE_SAVE_SUCCESS','EMPLOYEES_SAVED'].forEach((n)=>onSignal(n, handleSaved));
  ['EMPLOYEE_ERROR','EMPLOYEES_ERROR','EMPLOYEE_LOAD_ERROR','EMPLOYEE_SAVE_ERROR','ERROR','EMPLOYEES_LOAD_ERROR'].forEach((n)=>onSignal(n, handleError));
  onDom('input', 'fe-employees-search', () => { if (!busy) doLoad(); });
  onDom('change', 'fe-employees-search', () => { if (!busy) doLoad(); });
  onDom('input', 'fe-employees-status-filter', () => { if (!busy) doLoad(); });
  onDom('change', 'fe-employees-status-filter', () => { if (!busy) doLoad(); });
  onDom('click', 'fe-employees-create-btn', () => { if (busy) return; editingId=''; try{q('clearError');}catch(e){} try{q('clearForm');}catch(e){} try{q('showCreate');}catch(e){} });
  onDom('click', 'fe-employees-add-btn', () => { if (busy) return; editingId=''; try{q('clearError');}catch(e){} try{q('clearForm');}catch(e){} try{q('showCreate');}catch(e){} });
  onDom('click', 'fe-employees-cancel-btn', () => { if (busy) return; editingId=''; pendingMode=null; try{q('clearForm');}catch(e){} try{q('clearError');}catch(e){} try{q('showList');}catch(e){} });
  onDom('click', 'fe-employees-save-btn', () => submit());
  onDom('click', 'fe-employees-submit-btn', () => submit());
  onDom('click', 'fe-employees-create-save-btn', () => submit('create'));
  onDom('click', 'fe-employees-update-save-btn', () => submit('update'));
  onDom('click', 'fe-employees-edit-save-btn', () => submit('update'));
  onDom('submit', 'fe-employees-form', (ev) => { if (ev && ev.preventDefault) ev.preventDefault(); submit(); });
  onDom('submit', 'fe-employees-create-form', (ev) => { if (ev && ev.preventDefault) ev.preventDefault(); submit('create'); });
  onDom('submit', 'fe-employees-edit-form', (ev) => { if (ev && ev.preventDefault) ev.preventDefault(); submit('update'); });
  const handleEdit = (ev) => {
    if (busy) return;
    let id = '';
    try {
      const t = (ev && (ev.target || ev.currentTarget)) || {};
      const ds = t.dataset || {};
      id = ds.employeeId || ds.employee_id || ds.id || (t.getAttribute && (t.getAttribute('data-employee-id') || t.getAttribute('data-employee_id'))) || '';
      if (!id && ev && ev.employee_id) id = ev.employee_id;
      if (!id && ev && ev.id) id = ev.id;
      if (!id && ev && ev.detail && ev.detail.employee_id) id = ev.detail.employee_id;
    } catch(e) {}
    id = String(id || '').trim();
    if (!id) return;
    editingId = id;
    let found = null;
    for (let i=0;i<cached.length;i++) { const c=cached[i]; if (String(c.employee_id||c.id||'')===id) { found=c; break; } }
    try { q('clearError'); } catch(e) {}
    if (found) { try { q('showUpdate', found); } catch(e) {} try { q('setFormValues', found); } catch(e) {} }
    else { try { q('setFormValues', {employee_id:id}); } catch(e) {} try { q('showUpdate', {employee_id:id}); } catch(e) {} }
  };
  onDom('click', '.fe-employees-edit-btn', handleEdit);
  try { q('clearError'); } catch(e) {}
  doLoad();
}
)(ctx); }
// <<< wireEmployees
