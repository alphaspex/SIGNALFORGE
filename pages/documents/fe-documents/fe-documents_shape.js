// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div', 'fe-documents-root', {}, '');
  root.style.cssText = 'font-family:inherit;color:inherit;max-width:100%;box-sizing:border-box;';
  const listView = ctx.html('div', 'fe-documents-list-view', {}, '');
  listView.style.cssText = 'display:block;max-width:100%;';
  root.appendChild(listView);
  const toolbar = ctx.html('div', 'fe-documents-toolbar', {}, '');
  toolbar.style.cssText = 'display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:12px;';
  listView.appendChild(toolbar);
  const search = ctx.html('input', 'fe-documents-search', { type: 'search', placeholder: 'Search' }, '');
  search.style.cssText = 'flex:1 1 180px;min-width:140px;padding:6px 8px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:4px;box-sizing:border-box;';
  toolbar.appendChild(search);
  const statusFilter = ctx.html('select', 'fe-documents-status-filter', {}, '');
  statusFilter.style.cssText = 'padding:6px 8px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:4px;box-sizing:border-box;';
  const allOpt = document.createElement('option'); allOpt.value = ''; allOpt.textContent = 'All'; statusFilter.appendChild(allOpt);
  toolbar.appendChild(statusFilter);
  const createBtn = ctx.html('button', 'fe-documents-create-btn', { type: 'button' }, 'Create');
  createBtn.style.cssText = 'padding:6px 12px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:4px;cursor:pointer;';
  toolbar.appendChild(createBtn);
  const errorEl = ctx.html('div', 'fe-documents-error', { role: 'alert' }, '');
  errorEl.style.cssText = 'display:none;margin-bottom:12px;padding:8px;border:1px solid currentColor;border-radius:4px;';
  listView.appendChild(errorEl);
  const tableWrap = ctx.html('div', 'fe-documents-table-wrap', {}, '');
  tableWrap.style.cssText = 'overflow-x:auto;max-width:100%;';
  listView.appendChild(tableWrap);
  const table = ctx.html('table', 'fe-documents-table', {}, '');
  table.style.cssText = 'width:100%;border-collapse:collapse;min-width:560px;';
  tableWrap.appendChild(table);
  const thead = document.createElement('thead');
  const headRow = document.createElement('tr');
  ['Title', 'File Name', 'Description', 'Status', 'Actions'].forEach((h) => { const th = document.createElement('th'); th.textContent = h; th.style.cssText = 'text-align:left;padding:8px;border-bottom:1px solid currentColor;white-space:nowrap;'; headRow.appendChild(th); });
  thead.appendChild(headRow); table.appendChild(thead);
  const tbody = ctx.html('tbody', 'fe-documents-tbody', {}, '');
  table.appendChild(tbody);
  const formView = ctx.html('div', 'fe-documents-form-view', {}, '');
  formView.style.cssText = 'display:none;max-width:100%;';
  root.appendChild(formView);
  const formError = ctx.html('div', 'fe-documents-form-error', { role: 'alert' }, '');
  formError.style.cssText = 'display:none;margin-bottom:12px;padding:8px;border:1px solid currentColor;border-radius:4px;';
  formView.appendChild(formError);
  const fieldStyle = 'display:block;width:100%;padding:6px 8px;margin:4px 0 12px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:4px;box-sizing:border-box;';
  const labelStyle = 'display:block;font-weight:600;';
  function makeField(labelText, tag, id, attrs) {
    const wrap = document.createElement('div'); wrap.style.cssText = 'margin-bottom:4px;';
    const lab = document.createElement('label'); lab.textContent = labelText; lab.htmlFor = id; lab.style.cssText = labelStyle; wrap.appendChild(lab);
    const field = ctx.html(tag, id, attrs || {}, ''); field.style.cssText = fieldStyle; wrap.appendChild(field); formView.appendChild(wrap); return field;
  }
  const titleField = makeField('Title', 'input', 'fe-documents-title', { type: 'text' });
  const fileNameField = makeField('File Name', 'input', 'fe-documents-file-name', { type: 'text' });
  const descriptionField = makeField('Description', 'textarea', 'fe-documents-description', {});
  descriptionField.rows = 4;
  const statusField = makeField('Status', 'input', 'fe-documents-status', { type: 'text' });
  const docIdField = ctx.html('input', 'fe-documents-document-id', { type: 'hidden' }, '');
  formView.appendChild(docIdField);
  const formActions = document.createElement('div'); formActions.style.cssText = 'display:flex;flex-wrap:wrap;gap:8px;'; formView.appendChild(formActions);
  const btnStyle = 'padding:6px 12px;color:inherit;background:transparent;border:1px solid currentColor;border-radius:4px;cursor:pointer;';
  const saveBtn = ctx.html('button', 'fe-documents-save-btn', { type: 'button' }, 'Save'); saveBtn.style.cssText = btnStyle; formActions.appendChild(saveBtn);
  const cancelBtn = ctx.html('button', 'fe-documents-cancel-btn', { type: 'button' }, 'Cancel'); cancelBtn.style.cssText = btnStyle; formActions.appendChild(cancelBtn);
  let controlsDisabled = false;
  function cell(text) { const td = document.createElement('td'); td.textContent = (text === undefined || text === null) ? '' : String(text); td.style.cssText = 'padding:8px;border-bottom:1px solid currentColor;vertical-align:top;overflow-wrap:anywhere;'; return td; }
  function renderRow(doc) {
    const d = doc || {};
    const tr = document.createElement('tr');
    tr.appendChild(cell(d.title)); tr.appendChild(cell(d.file_name)); tr.appendChild(cell(d.description)); tr.appendChild(cell(d.status));
    const actions = document.createElement('td'); actions.style.cssText = 'padding:8px;border-bottom:1px solid currentColor;white-space:nowrap;';
    const idVal = (d.document_id === undefined || d.document_id === null) ? '' : String(d.document_id);
    [['edit', 'Edit'], ['delete', 'Delete']].forEach((pair) => { const b = document.createElement('button'); b.type = 'button'; b.disabled = controlsDisabled; b.textContent = pair[1]; b.style.cssText = btnStyle + 'margin-right:6px;'; b.setAttribute('data-action', pair[0]); b.setAttribute('data-document-id', idVal); actions.appendChild(b); });
    tr.appendChild(actions); tbody.appendChild(tr); return tr;
  }
  function setFormEnabled(enabled) { const dis = !enabled; [titleField, fileNameField, descriptionField, statusField, docIdField, saveBtn, cancelBtn].forEach((el) => { el.disabled = dis; }); }
  function setControlsEnabled(enabled) {
    const dis = !enabled; controlsDisabled = dis;
    [search, statusFilter, createBtn].forEach((el) => { el.disabled = dis; });
    setFormEnabled(enabled);
    tbody.querySelectorAll('button').forEach((b) => { b.disabled = dis; });
  }
  ctx.expose('showListView', () => { listView.style.display = 'block'; formView.style.display = 'none'; }, 'show list view and hide form view');
  ctx.expose('showFormView', () => { formView.style.display = 'block'; listView.style.display = 'none'; }, 'show form view and hide list view');
  ctx.expose('renderRow', (doc) => { renderRow(doc); }, 'append one document row to tbody');
  ctx.expose('renderRows', (docs) => { tbody.textContent = ''; (docs || []).forEach((d) => { renderRow(d); }); }, 'replace tbody rows with supplied documents');
  ctx.expose('getFormValues', () => ({ title: titleField.value || '', file_name: fileNameField.value || '', description: descriptionField.value || '', status: statusField.value || '', document_id: docIdField.value || '' }), 'get current form values including hidden document_id');
  ctx.expose('setFormValues', (v) => { const vals = v || {}; if (vals.title !== undefined) titleField.value = vals.title || ''; if (vals.file_name !== undefined) fileNameField.value = vals.file_name || ''; if (vals.description !== undefined) descriptionField.value = vals.description || ''; if (vals.status !== undefined) statusField.value = vals.status || ''; if (vals.document_id !== undefined) docIdField.value = vals.document_id || ''; }, 'set provided form fields preserving others');
  ctx.expose('clearForm', () => { titleField.value = ''; fileNameField.value = ''; descriptionField.value = ''; statusField.value = ''; docIdField.value = ''; formError.textContent = ''; formError.style.display = 'none'; }, 'clear all form fields hidden id and form error');
  ctx.expose('getSearchValue', () => search.value || '', 'get current search toolbar value');
  ctx.expose('getStatusFilter', () => statusFilter.value || '', 'get current status filter value');
  ctx.expose('setStatusFilterOptions', (options) => { const current = statusFilter.value || ''; statusFilter.textContent = ''; const o = document.createElement('option'); o.value = ''; o.textContent = 'All'; statusFilter.appendChild(o); (options || []).forEach((opt) => { const item = document.createElement('option'); if (opt && typeof opt === 'object') { item.value = (opt.value === undefined ? '' : String(opt.value)); item.textContent = (opt.label === undefined ? String(opt.value || '') : String(opt.label)); } else { item.value = String(opt); item.textContent = String(opt); } statusFilter.appendChild(item); }); statusFilter.value = current; }, 'populate status filter options keeping generic All');
  ctx.expose('setError', (msg) => { errorEl.textContent = msg ? String(msg) : ''; errorEl.style.display = msg ? 'block' : 'none'; }, 'show list error text');
  ctx.expose('clearError', () => { errorEl.textContent = ''; errorEl.style.display = 'none'; }, 'hide and clear list error');
  ctx.expose('setFormError', (msg) => { formError.textContent = msg ? String(msg) : ''; formError.style.display = msg ? 'block' : 'none'; }, 'show form error text');
  ctx.expose('clearFormError', () => { formError.textContent = ''; formError.style.display = 'none'; }, 'hide and clear form error');
  ctx.expose('setControlsEnabled', (enabled) => { setControlsEnabled(!!enabled); }, 'enable or disable toolbar form and row controls for double-submit guard');
  ctx.expose('setFormEnabled', (enabled) => { setFormEnabled(!!enabled); }, 'enable or disable form fields and save cancel buttons');
  ctx.render('fe-documents-root');
}
)(ctx); }
// <<< draw
