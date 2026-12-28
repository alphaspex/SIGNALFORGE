(function () {
  'use strict';
  var MAX_BYTES = 1048576;
  var els = {};
  var debounceTimer = null;
  var previewInvoker = null;
  var _win = (typeof window !== 'undefined' ? window : null);
  var alreadyRegistered = !!(_win && _win.__artifactsListenersRegistered);
  if (_win && !alreadyRegistered) _win.__artifactsListenersRegistered = true;

  function byId(id) { return document.getElementById(id); }
  function emitSignal(name, payload) {
    document.dispatchEvent(new CustomEvent(name, { detail: payload, bubbles: true, composed: true }));
  }
  function toast(message, type) { emitSignal('sh-toast', { message: message, type: type }); }
  function cacheEls() {
    ['artifact-search','artifact-media-filter','artifact-task-filter','artifact-list','artifact-list-empty','artifact-list-error','artifact-retry','artifact-prev','artifact-next','artifact-page-info','artifact-create-form','artifact-name-input','artifact-media-type-input','artifact-task-id-input','artifact-text-input','artifact-file-input','artifact-create-btn','artifact-preview-modal','artifact-preview-content','artifact-preview-close','artifact-download-btn','artifact-delete-confirm','artifact-delete-cancel','artifact-delete-confirm-btn','artifact-delete-message','artifact-create-error'].forEach(function (id) { els[id] = byId(id); });
  }
  function parseTaskId(raw) {
    if (raw === null || raw === undefined) return undefined;
    var s = String(raw).trim();
    if (!s) return undefined;
    var n = parseInt(s, 10);
    if (!Number.isFinite(n) || n <= 0) return undefined;
    return n;
  }
  function currentFilters() {
    var q = els['artifact-search'] ? String(els['artifact-search'].value || '').trim() : '';
    var media = els['artifact-media-filter'] ? String(els['artifact-media-filter'].value || '').trim() : '';
    var taskRaw = els['artifact-task-filter'] ? els['artifact-task-filter'].value : '';
    var payload = {};
    if (q) payload.q = q;
    if (media && media.toLowerCase() !== 'all') payload.media_type = media;
    var tid = parseTaskId(taskRaw);
    if (tid !== undefined) payload.task_id = tid;
    return payload;
  }
  function setLoading(v) {
    try { tk.setState('artifacts_loading', !!v); } catch (e) {}
    if (els['artifact-prev']) els['artifact-prev'].disabled = !!v || !( (tk.getState('artifacts_page') || 1) > 1 );
    if (els['artifact-next']) els['artifact-next'].disabled = !!v || !( (tk.getState('artifacts_page') || 1) < (tk.getState('artifacts_pages') || 1) );
    if (els['artifact-retry']) els['artifact-retry'].disabled = !!v;
    updatePagination();
  }
  function updatePagination() {
    var page = Number(tk.getState('artifacts_page')) || 1;
    var pages = Number(tk.getState('artifacts_pages')) || 1;
    var total = Number(tk.getState('artifacts_total')) || 0;
    if (els['artifact-page-info']) els['artifact-page-info'].textContent = 'Page ' + page + ' of ' + pages + ' (' + total + ' artifacts)';
    var loading = tk.getState('artifacts_loading');
    if (els['artifact-prev']) els['artifact-prev'].disabled = !!loading || page <= 1;
    if (els['artifact-next']) els['artifact-next'].disabled = !!loading || page >= pages;
  }
  function emitList(page) {
    var filters = currentFilters();
    var payload = {};
    if (filters.q !== undefined) payload.q = filters.q;
    if (filters.media_type !== undefined) payload.media_type = filters.media_type;
    if (filters.task_id !== undefined) payload.task_id = filters.task_id;
    var p = parseInt(page, 10);
    var pageInt = (Number.isFinite(p) && p > 0) ? p : 1;
    payload.page = pageInt;
    try { tk.setState('artifacts_page', pageInt); } catch (e) {}
    setLoading(true);
    updatePagination();
    emitSignal('artifact_list_ops.list_artifacts', payload);
  }
  function showListError(message) {
    var box = els['artifact-list-error'];
    var msg = message || 'Failed to load artifacts.';
    if (box) {
      var span = box.querySelector ? box.querySelector('.artifacts-error-text') : null;
      if (span) span.textContent = msg;
      else box.textContent = msg;
      box.hidden = false;
      box.style.display = '';
    }
    if (els['artifact-retry']) { els['artifact-retry'].hidden = false; els['artifact-retry'].style.display = ''; }
    try { tk.setState('artifacts_error', msg); } catch (e) {}
  }
  function hideListError() {
    var box = els['artifact-list-error'];
    if (box) {
      var span = box.querySelector ? box.querySelector('.artifacts-error-text') : null;
      if (span) span.textContent = '';
      box.hidden = true;
      box.style.display = 'none';
    }
    if (els['artifact-retry']) { els['artifact-retry'].hidden = true; els['artifact-retry'].style.display = 'none'; }
    try { tk.setState('artifacts_error', null); } catch (e) {}
  }
  function showCreateError(message) {
    var box = els['artifact-create-error'];
    if (box) { box.textContent = message; box.hidden = false; }
  }
  function hideCreateError() {
    var box = els['artifact-create-error'];
    if (box) { box.textContent = ''; box.hidden = true; }
  }
  function isErrorPayload(p) {
    if (!p) return true;
    if (p.error) return true;
    if (typeof p.status === 'number' && p.status >= 400) return true;
    if (typeof p.status_code === 'number' && p.status_code >= 400) return true;
    return false;
  }
  function errorMessage(p, fallback) {
    if (p && p.error) return String(p.error);
    if (p && typeof p.status === 'number' && p.status >= 400) return 'Request failed (' + p.status + ')';
    if (p && typeof p.status_code === 'number' && p.status_code >= 400) return 'Request failed (' + p.status_code + ')';
    return fallback;
  }
  function unwrapPayload(d) {
    var payload = d || {};
    if (payload && payload.items === undefined && payload.artifacts === undefined && payload.records === undefined && payload.data && typeof payload.data === 'object') payload = payload.data;
    if (payload && payload.items === undefined && payload.artifacts === undefined && payload.records === undefined && payload.result && typeof payload.result === 'object') payload = payload.result;
    return payload;
  }
  function combinedError(d, payload) {
    return isErrorPayload(d) || isErrorPayload(payload);
  }
  function combinedErrorMessage(d, payload, fallback) {
    if (d && (d.error || (typeof d.status === 'number' && d.status >= 400) || (typeof d.status_code === 'number' && d.status_code >= 400))) return errorMessage(d, fallback);
    return errorMessage(payload, fallback);
  }
  function renderRows(items) {
    var table = els['artifact-list'];
    if (!table) return;
    var tbody = table.querySelector ? table.querySelector('tbody') : null;
    if (!tbody) { tbody = document.createElement('tbody'); table.appendChild(tbody); }
    while (tbody.firstChild) tbody.removeChild(tbody.firstChild);
    items.forEach(function (item) {
      if (!item) return;
      var tr = document.createElement('tr');
      var fields = [item.name || '-', item.media_type || '-', (item.size_bytes !== undefined && item.size_bytes !== null ? String(item.size_bytes) : '-'), (item.task_id !== undefined && item.task_id !== null ? String(item.task_id) : '-'), item.created_at || '-'];
      fields.forEach(function (val) { var td = document.createElement('td'); td.textContent = String(val); tr.appendChild(td); });
      var actionTd = document.createElement('td');
      var previewBtn = document.createElement('button');
      previewBtn.type = 'button'; previewBtn.className = 'artifacts-btn'; previewBtn.textContent = 'Preview';
      if (item.id !== undefined && item.id !== null) previewBtn.setAttribute('data-id', String(item.id));
      previewBtn.addEventListener('click', function () {
        var id = parseInt(previewBtn.getAttribute('data-id'), 10);
        if (Number.isFinite(id)) { previewInvoker = previewBtn; emitSignal('artifact_detail_ops.get_artifact', { id: id }); }
      });
      var deleteBtn = document.createElement('button');
      deleteBtn.type = 'button'; deleteBtn.className = 'artifacts-btn artifacts-btn-danger'; deleteBtn.textContent = 'Delete';
      if (item.id !== undefined && item.id !== null) deleteBtn.setAttribute('data-id', String(item.id));
      deleteBtn.addEventListener('click', function () {
        var id = parseInt(deleteBtn.getAttribute('data-id'), 10);
        if (!Number.isFinite(id)) return;
        try { tk.setState('artifact_pending_delete_id', id); } catch (e) {}
        if (els['artifact-delete-message']) els['artifact-delete-message'].textContent = 'Delete artifact ' + (item.name || id) + '?';
        openDeleteDialog();
      });
      actionTd.appendChild(previewBtn);
      actionTd.appendChild(document.createTextNode(' '));
      actionTd.appendChild(deleteBtn);
      tr.appendChild(actionTd);
      tbody.appendChild(tr);
    });
  }
  function openDeleteDialog() {
    var d = els['artifact-delete-confirm'];
    if (!d) return;
    if (typeof d.showModal === 'function') { if (!d.open) d.showModal(); }
    else d.setAttribute('open', '');
  }
  function closeDeleteDialog() {
    var d = els['artifact-delete-confirm'];
    if (!d) return;
    if (typeof d.close === 'function' && d.open) d.close();
    else d.removeAttribute('open');
  }
  function openPreview() {
    if (els['artifact-preview-modal']) els['artifact-preview-modal'].hidden = false;
    if (els['artifact-preview-close'] && typeof els['artifact-preview-close'].focus === 'function') els['artifact-preview-close'].focus();
  }
  function closePreview() {
    if (els['artifact-preview-modal']) els['artifact-preview-modal'].hidden = true;
    try { tk.setState('artifact_selected', null); } catch (e) {}
    if (els['artifact-preview-content']) els['artifact-preview-content'].textContent = '';
    if (previewInvoker && typeof previewInvoker.focus === 'function') { try { previewInvoker.focus(); } catch (e) {} }
    previewInvoker = null;
  }
  function byteSize(text) {
    try { return new TextEncoder().encode(text).length; } catch (e) { return new Blob([text]).size; }
  }
  function bindDom() {
    cacheEls();
    if (els['artifact-search']) els['artifact-search'].addEventListener('input', function () {
      if (debounceTimer) clearTimeout(debounceTimer);
      debounceTimer = setTimeout(function () { try { tk.setState('artifacts_page', 1); } catch (e) {} emitList(1); }, 300);
    });
    if (els['artifact-media-filter']) els['artifact-media-filter'].addEventListener('change', function () { emitList(1); });
    if (els['artifact-task-filter']) els['artifact-task-filter'].addEventListener('change', function () { emitList(1); });
    if (els['artifact-prev']) els['artifact-prev'].addEventListener('click', function () { var p = tk.getState('artifacts_page') || 1; if (p > 1) emitList(p - 1); });
    if (els['artifact-next']) els['artifact-next'].addEventListener('click', function () { var p = tk.getState('artifacts_page') || 1; var pages = tk.getState('artifacts_pages') || 1; if (p < pages) emitList(p + 1); });
    if (els['artifact-retry']) els['artifact-retry'].addEventListener('click', function () { emitList(tk.getState('artifacts_page') || 1); });
    if (els['artifact-preview-close']) els['artifact-preview-close'].addEventListener('click', closePreview);
    if (els['artifact-preview-modal']) els['artifact-preview-modal'].addEventListener('click', function (ev) { if (ev.target === els['artifact-preview-modal']) closePreview(); });
    document.addEventListener('keydown', function (ev) {
      var modal = els['artifact-preview-modal'];
      if (!modal || modal.hidden) return;
      if (ev.key === 'Escape') { closePreview(); return; }
      if (ev.key === 'Tab') {
        var focusables = [];
        var nodes = modal.querySelectorAll ? modal.querySelectorAll('button') : [];
        for (var i = 0; i < nodes.length; i++) { if (!nodes[i].disabled) focusables.push(nodes[i]); }
        if (!focusables.length) return;
        var first = focusables[0];
        var last = focusables[focusables.length - 1];
        if (ev.shiftKey) { if (document.activeElement === first) { ev.preventDefault(); last.focus(); } }
        else if (document.activeElement === last) { ev.preventDefault(); first.focus(); }
      }
    });
    if (els['artifact-download-btn']) els['artifact-download-btn'].addEventListener('click', function () {
      var sel = tk.getState('artifact_selected');
      if (!sel || !sel.text_content) return;
      var blob = new Blob([sel.text_content], { type: sel.media_type || 'text/plain' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = sel.name || 'artifact.txt';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 0);
    });
    if (els['artifact-delete-cancel']) els['artifact-delete-cancel'].addEventListener('click', function () { closeDeleteDialog(); try { tk.setState('artifact_pending_delete_id', null); } catch (e) {} });
    if (els['artifact-delete-confirm-btn']) els['artifact-delete-confirm-btn'].addEventListener('click', function () {
      var id = tk.getState('artifact_pending_delete_id');
      if (id !== null && id !== undefined) emitSignal('artifact_detail_ops.delete_artifact', { id: id });
    });
    if (els['artifact-file-input']) els['artifact-file-input'].addEventListener('change', function () {
      var file = els['artifact-file-input'].files && els['artifact-file-input'].files[0];
      if (!file) return;
      if (file.size > MAX_BYTES) { showCreateError('File exceeds 1MB limit'); toast('File exceeds 1MB limit', 'error'); return; }
      if (typeof file.text === 'function') {
        file.text().then(function (txt) { if (els['artifact-text-input']) els['artifact-text-input'].value = txt; }).catch(function () {});
      }
    });
    if (els['artifact-create-form']) els['artifact-create-form'].addEventListener('submit', async function (ev) {
      ev.preventDefault();
      var name = els['artifact-name-input'] ? String(els['artifact-name-input'].value || '').trim() : '';
      var textContentVal = els['artifact-text-input'] ? String(els['artifact-text-input'].value || '') : '';
      if (!textContentVal && els['artifact-file-input'] && els['artifact-file-input'].files && els['artifact-file-input'].files[0]) {
        try { textContentVal = await els['artifact-file-input'].files[0].text(); } catch (e) {}
      }
      var mediaRaw = els['artifact-media-type-input'] ? String(els['artifact-media-type-input'].value || '').trim() : '';
      var taskId = parseTaskId(els['artifact-task-id-input'] ? els['artifact-task-id-input'].value : '');
      if (!name) { showCreateError('Name is required'); toast('Name is required', 'error'); return; }
      if (byteSize(textContentVal) > MAX_BYTES) { showCreateError('Text exceeds 1MB limit'); toast('Text exceeds 1MB limit', 'error'); return; }
      hideCreateError();
      if (els['artifact-create-btn']) els['artifact-create-btn'].disabled = true;
      var payload = { name: name, text_content: textContentVal };
      if (mediaRaw) payload.media_type = mediaRaw;
      if (taskId !== undefined) payload.task_id = taskId;
      emitSignal('artifact_create_ops.create_artifact', payload);
    });
    updatePagination();
  }
  if (!alreadyRegistered) {
    document.addEventListener('artifact_list_ops.list_artifacts_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      cacheEls();
      if (combinedError(d, payload)) {
        setLoading(false);
        var msg = combinedErrorMessage(d, payload, 'Failed to load artifacts.');
        showListError(msg);
        if (els['artifact-list-empty']) els['artifact-list-empty'].hidden = true;
        toast(msg, 'error');
        updatePagination();
        return;
      }
      hideListError();
      setLoading(false);
      var items = Array.isArray(payload.items) ? payload.items : (Array.isArray(payload.artifacts) ? payload.artifacts : (Array.isArray(payload.records) ? payload.records : []));
      var page = typeof payload.page === 'number' ? payload.page : (Number(tk.getState('artifacts_page')) || 1);
      var pages = typeof payload.pages === 'number' ? payload.pages : (Number(tk.getState('artifacts_pages')) || 1);
      var total = typeof payload.total === 'number' ? payload.total : (tk.getState('artifacts_total') !== undefined && tk.getState('artifacts_total') !== null ? Number(tk.getState('artifacts_total')) || 0 : items.length);
      try { tk.setState('artifacts_items', items); tk.setState('artifacts_page', page); tk.setState('artifacts_pages', pages); tk.setState('artifacts_total', total); tk.setState('artifacts_loading', false); tk.setState('artifacts_error', null); } catch (e) {}
      renderRows(items);
      if (els['artifact-list-empty']) els['artifact-list-empty'].hidden = items.length > 0;
      updatePagination();
    });
    document.addEventListener('artifact_create_ops.create_artifact_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      cacheEls();
      if (els['artifact-create-btn']) els['artifact-create-btn'].disabled = false;
      if (combinedError(d, payload)) {
        var msg = combinedErrorMessage(d, payload, 'Failed to create artifact.');
        showCreateError(msg); toast(msg, 'error'); return;
      }
      var artifact = payload.artifact || payload.data || payload;
      void artifact;
      hideCreateError();
      toast('Artifact created', 'success');
      if (els['artifact-create-form'] && typeof els['artifact-create-form'].reset === 'function') els['artifact-create-form'].reset();
      else { ['artifact-name-input','artifact-media-type-input','artifact-task-id-input','artifact-text-input','artifact-file-input'].forEach(function (id) { if (els[id]) els[id].value = ''; }); }
      emitList(1);
    });
    document.addEventListener('artifact_detail_ops.get_artifact_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      cacheEls();
      if (combinedError(d, payload)) {
        var msg = combinedErrorMessage(d, payload, 'Failed to load artifact.');
        showListError(msg); toast(msg, 'error'); return;
      }
      var artifact = payload.artifact || payload.data || payload;
      if (artifact && artifact.artifact) artifact = artifact.artifact;
      else if (artifact && artifact.data && typeof artifact.data === 'object') artifact = artifact.data;
      var selected = { id: artifact.id, name: artifact.name, media_type: artifact.media_type, size_bytes: artifact.size_bytes, task_id: artifact.task_id, text_content: artifact.text_content, created_at: artifact.created_at };
      try { tk.setState('artifact_selected', selected); } catch (e) {}
      if (els['artifact-preview-content']) els['artifact-preview-content'].textContent = artifact.text_content || '';
      openPreview();
    });
    document.addEventListener('artifact_detail_ops.delete_artifact_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      cacheEls();
      if (combinedError(d, payload)) {
        var msg = combinedErrorMessage(d, payload, 'Failed to delete artifact.');
        showListError(msg); toast(msg, 'error'); return;
      }
      toast('Artifact deleted', 'success');
      closeDeleteDialog();
      try { tk.setState('artifact_pending_delete_id', null); } catch (e) {}
      emitList(tk.getState('artifacts_page') || 1);
    });
    document.addEventListener('sh-refresh-data', function () { cacheEls(); emitList(tk.getState('artifacts_page') || 1); });
    bindDom();
    try {
      if (tk.getState('artifacts_page') === undefined || tk.getState('artifacts_page') === null) tk.setState('artifacts_page', 1);
      if (tk.getState('artifacts_items') === undefined) tk.setState('artifacts_items', []);
      if (tk.getState('artifacts_pages') === undefined) tk.setState('artifacts_pages', 1);
      if (tk.getState('artifacts_total') === undefined) tk.setState('artifacts_total', 0);
      if (tk.getState('artifacts_loading') === undefined) tk.setState('artifacts_loading', false);
      if (tk.getState('artifacts_error') === undefined) tk.setState('artifacts_error', null);
      if (tk.getState('artifact_selected') === undefined) tk.setState('artifact_selected', null);
      if (tk.getState('artifact_pending_delete_id') === undefined) tk.setState('artifact_pending_delete_id', null);
    } catch (e) {}
    emitList(1);
  }
})();
