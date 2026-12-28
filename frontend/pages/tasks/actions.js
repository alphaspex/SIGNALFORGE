(function () {
  'use strict';
  function $(id) { return document.getElementById(id); }
  function val(id) { var el = $(id); return el ? String(el.value || '').trim() : ''; }
  function setVal(id, v) { var el = $(id); if (el) el.value = v == null ? '' : String(v); }
  function parseTags(raw) {
    if (Array.isArray(raw)) return raw.map(function (t) { return String(t).trim(); }).filter(Boolean);
    if (!raw) return [];
    return String(raw).split(',').map(function (t) { return t.trim(); }).filter(Boolean);
  }
  function formatTags(tags) {
    if (Array.isArray(tags)) return tags.join(', ');
    if (tags == null) return '';
    return String(tags);
  }
  function toast(message, type) {
    try { document.dispatchEvent(new CustomEvent('sh-toast', { detail: { message: String(message || ''), type: type || 'success' }, bubbles: true, composed: true })); } catch (e) {}
  }
  function isError(p) {
    if (!p || typeof p !== 'object') return false;
    if (p.error) return true;
    if (typeof p.status_code === 'number' && p.status_code >= 400) return true;
    if (typeof p.status === 'number' && p.status >= 400) return true;
    return false;
  }
  function errMsg(p, fallback) {
    if (p && typeof p === 'object') {
      if (typeof p.error === 'string' && p.error) return p.error;
      if (p.error && typeof p.error.message === 'string') return p.error.message;
      if (typeof p.message === 'string' && p.message && isError(p)) return p.message;
    }
    return fallback || 'Request failed';
  }
  function errMsgAny(d, payload, fallback) {
    if (isError(d)) return errMsg(d, fallback);
    return errMsg(payload, fallback);
  }
  function unwrapPayload(d) {
    if (!d || typeof d !== 'object') return {};
    var payload = (d.items === undefined && d.data && typeof d.data === 'object' && !Array.isArray(d.data)) ? d.data : d;
    if (payload && typeof payload === 'object') {
      if (!Array.isArray(payload.items) && payload.result && typeof payload.result === 'object' && !Array.isArray(payload.result)) payload = payload.result;
      else if (!Array.isArray(payload.items) && payload.data && typeof payload.data === 'object' && !Array.isArray(payload.data)) payload = payload.data;
    }
    return payload || {};
  }
  function getItems(p) {
    if (Array.isArray(p)) return p;
    if (!p || typeof p !== 'object') return [];
    if (Array.isArray(p.items)) return p.items;
    if (Array.isArray(p.tasks)) return p.tasks;
    if (Array.isArray(p.records)) return p.records;
    if (Array.isArray(p.run_events)) return p.run_events;
    if (Array.isArray(p.artifacts)) return p.artifacts;
    if (Array.isArray(p.notes)) return p.notes;
    if (Array.isArray(p.results)) return p.results;
    if (Array.isArray(p.data)) return p.data;
    if (p.data && typeof p.data === 'object') {
      if (Array.isArray(p.data.items)) return p.data.items;
      if (Array.isArray(p.data.tasks)) return p.data.tasks;
      if (Array.isArray(p.data.records)) return p.data.records;
      if (Array.isArray(p.data.results)) return p.data.results;
      if (Array.isArray(p.data.run_events)) return p.data.run_events;
      if (Array.isArray(p.data.artifacts)) return p.data.artifacts;
      if (Array.isArray(p.data.notes)) return p.data.notes;
    }
    if (p.result && typeof p.result === 'object') {
      if (Array.isArray(p.result.items)) return p.result.items;
      if (Array.isArray(p.result.tasks)) return p.result.tasks;
      if (Array.isArray(p.result.records)) return p.result.records;
      if (Array.isArray(p.result.results)) return p.result.results;
    }
    return [];
  }
  function getTaskFromPayload(payload) {
    if (!payload || typeof payload !== 'object') return payload || {};
    if (payload.task && typeof payload.task === 'object') return payload.task;
    if (payload.data && typeof payload.data === 'object' && !Array.isArray(payload.data)) {
      if (payload.data.task && typeof payload.data.task === 'object') return payload.data.task;
      return payload.data;
    }
    return payload;
  }
  function toLocalInput(v) {
    if (!v) return '';
    var s = String(v);
    if (s.length >= 16) return s.slice(0, 16);
    return s;
  }
  function debounce(fn, ms) {
    var t = null;
    return function () { var a = arguments, c = this; clearTimeout(t); t = setTimeout(function () { fn.apply(c, a); }, ms); };
  }
  function clean(v) { return v == null ? '' : String(v).trim(); }
  function isOmittable(v) { var s = clean(v); return s === '' || s === 'all'; }
  function positiveInt(v) { var n = parseInt(v, 10); return (!isNaN(n) && n > 0) ? n : null; }
  var ALLOWED_STATUS = ['backlog', 'queued', 'in_progress', 'blocked', 'done', 'cancelled'];
  var tasksById = {};
  var currentTaskId = null;
  try { var saved = tk.getState('selected_task_id'); if (saved != null && saved !== '') currentTaskId = saved; } catch (e) {}
  var currentPage = 1;
  var totalPages = 1;
  function updatePagination(payload, d) {
    var p = payload || {};
    var pageVal = positiveInt(p.page) || positiveInt(d && d.page) || positiveInt(p.current_page) || positiveInt(d && d.current_page);
    var pagesVal = positiveInt(p.pages) || positiveInt(p.total_pages) || positiveInt(p.totalPages) || positiveInt(d && d.pages) || positiveInt(d && d.total_pages) || positiveInt(d && d.totalPages);
    var totalVal = positiveInt(p.total) || positiveInt(d && d.total);
    var hasPages = false;
    if (pageVal) currentPage = pageVal;
    if (pagesVal) { totalPages = pagesVal; hasPages = true; }
    else if (totalVal) { totalPages = totalVal; hasPages = true; }
    var info = $('task-page-info');
    if (info) info.textContent = hasPages ? ('Page ' + currentPage + ' of ' + totalPages) : ('Page ' + currentPage);
    var prev = $('task-prev'); if (prev) prev.disabled = currentPage <= 1;
    var next = $('task-next'); if (next) next.disabled = currentPage >= totalPages;
  }
  function currentFilters() {
    var f = {};
    var q = clean(val('task-search')); if (!isOmittable(q)) f.q = q;
    var status = clean(val('task-status-filter')); if (!isOmittable(status) && ALLOWED_STATUS.indexOf(status) !== -1) f.status = status;
    var priority = clean(val('task-priority-filter')); if (!isOmittable(priority)) f.priority = priority;
    var tag = clean(val('task-tag-filter')); if (!isOmittable(tag)) f.tag = tag;
    var sort = clean(val('task-sort')); if (!isOmittable(sort)) f.sort = sort;
    f.page = currentPage;
    return f;
  }
  function loadList() {
    var list = $('task-list'), empty = $('task-list-empty'), err = $('task-list-error');
    if (list) list.textContent = 'Loading...';
    if (empty) empty.hidden = true;
    if (err) err.hidden = true;
    try { document.dispatchEvent(new CustomEvent('task_list_ops.list_tasks', { detail: currentFilters(), bubbles: true, composed: true })); } catch (e) { if (err) err.hidden = false; }
  }
  function loadRunEvents() {
    var tid = positiveInt(currentTaskId); if (!tid) return;
    try { document.dispatchEvent(new CustomEvent('run_event_list_ops.list_run_events', { detail: { task_id: tid }, bubbles: true, composed: true })); } catch (e) {}
  }
  function loadArtifacts() {
    var tid = positiveInt(currentTaskId); if (!tid) return;
    try { document.dispatchEvent(new CustomEvent('artifact_list_ops.list_artifacts', { detail: { task_id: tid }, bubbles: true, composed: true })); } catch (e) {}
  }
  function loadNotes() {
    try { document.dispatchEvent(new CustomEvent('note_list_ops.list_notes', { detail: {}, bubbles: true, composed: true })); } catch (e) {}
  }
  function loadSubLists() { loadRunEvents(); loadArtifacts(); loadNotes(); }
  function openDialog(id) {
    var d = $(id); if (!d) return;
    try { if (typeof d.showModal === 'function') { if (!d.open) d.showModal(); } else if (!d.open) { d.setAttribute('open', ''); } } catch (e) {}
  }
  function closeDialog(id) {
    var d = $(id); if (!d) return;
    try { if (typeof d.close === 'function') { if (d.open) d.close(); } else d.removeAttribute('open'); } catch (e) {}
  }
  function renderTasks(items) {
    var list = $('task-list'), empty = $('task-list-empty'), err = $('task-list-error');
    if (!list) return;
    list.textContent = '';
    tasksById = {};
    if (err) err.hidden = true;
    if (!items || items.length === 0) { if (empty) empty.hidden = false; return; }
    if (empty) empty.hidden = true;
    items.forEach(function (item) {
      if (!item || typeof item !== 'object') return;
      var id = item.id;
      if (id != null) tasksById[String(id)] = item;
      var row = document.createElement('div');
      row.setAttribute('role', 'listitem');
      row.style.cursor = 'pointer';
      row.style.border = '1px solid var(--sh-border)';
      row.style.borderRadius = 'var(--sh-radius-sm)';
      row.style.padding = '10px 12px';
      row.style.display = 'flex';
      row.style.flexWrap = 'wrap';
      row.style.gap = '8px';
      row.style.alignItems = 'center';
      if (id != null) row.setAttribute('data-task-id', String(id));
      var title = document.createElement('span');
      title.textContent = item.title != null ? String(item.title) : (id != null ? 'Task ' + id : 'Task');
      title.style.fontWeight = '600';
      title.style.flex = '1 1 160px';
      row.appendChild(title);
      var stSpan = document.createElement('span');
      stSpan.textContent = item.status != null ? String(item.status) : '';
      row.appendChild(stSpan);
      if (item.priority) { var pr = document.createElement('span'); pr.textContent = String(item.priority); row.appendChild(pr); }
      var tags = formatTags(item.tags);
      if (tags) { var tg = document.createElement('span'); tg.textContent = tags; row.appendChild(tg); }
      if (item.due_at) { var du = document.createElement('span'); du.textContent = String(item.due_at); row.appendChild(du); }
      if (item.updated_at) { var up = document.createElement('span'); up.textContent = String(item.updated_at); row.appendChild(up); }
      if (item.description) { var de = document.createElement('span'); de.textContent = String(item.description); de.style.flexBasis = '100%'; row.appendChild(de); }
      row.addEventListener('click', function () { openTask(id, item); });
      list.appendChild(row);
    });
  }
  function populateDetail(task) {
    if (!task || typeof task !== 'object') return;
    var id = task.id != null ? task.id : currentTaskId;
    if (id != null) {
      currentTaskId = id;
      try { tk.setState('selected_task_id', id); } catch (e) {}
    }
    setVal('task-detail-title', task.title || '');
    setVal('task-detail-description', task.description || '');
    setVal('task-detail-status', task.status || '');
    setVal('task-detail-priority', task.priority || '');
    setVal('task-detail-tags', formatTags(task.tags));
    setVal('task-detail-due', toLocalInput(task.due_at || task.due || ''));
    var detail = $('task-detail'); if (detail) detail.hidden = false;
  }
  function openTask(id, cached) {
    if (id == null) return;
    var normId = positiveInt(id) || id;
    currentTaskId = normId;
    try { tk.setState('selected_task_id', normId); } catch (e) {}
    if (cached) populateDetail(cached);
    var detail = $('task-detail'); if (detail) detail.hidden = false;
    var gid = positiveInt(normId);
    if (gid) { try { document.dispatchEvent(new CustomEvent('task_detail_ops.get_task', { detail: { id: gid }, bubbles: true, composed: true })); } catch (e) {} }
    loadSubLists();
  }
  function clearDetail() {
    currentTaskId = null;
    try { tk.setState('selected_task_id', null); } catch (e) {}
    ['task-detail-title','task-detail-description','task-detail-status','task-detail-priority','task-detail-tags','task-detail-due'].forEach(function (id) { setVal(id, ''); });
    var r = $('run-event-list'); if (r) r.textContent = '';
    var a = $('task-artifact-list'); if (a) a.textContent = '';
    var n = $('task-notes-list'); if (n) n.textContent = '';
  }
  function renderRunEvents(items) {
    var list = $('run-event-list'); if (!list) return;
    list.textContent = '';
    if (!items || !items.length) { var li = document.createElement('li'); li.textContent = 'No run events.'; list.appendChild(li); return; }
    items.forEach(function (it) {
      if (!it || typeof it !== 'object') return;
      var li = document.createElement('li');
      var parts = [];
      if (it.type) parts.push(String(it.type));
      if (it.severity) parts.push(String(it.severity));
      if (it.created_at) parts.push(String(it.created_at));
      var head = document.createElement('div'); head.textContent = parts.join(' \u00b7 '); head.style.fontWeight = '600'; li.appendChild(head);
      var body = document.createElement('div'); body.textContent = it.content != null ? String(it.content) : ''; li.appendChild(body);
      list.appendChild(li);
    });
  }
  function renderArtifacts(items) {
    var list = $('task-artifact-list'); if (!list) return;
    list.textContent = '';
    if (!items || !items.length) { var li = document.createElement('li'); li.textContent = 'No artifacts.'; list.appendChild(li); return; }
    items.forEach(function (it) {
      if (!it || typeof it !== 'object') return;
      var li = document.createElement('li');
      var head = document.createElement('div'); head.style.fontWeight = '600';
      head.textContent = [it.name, it.media_type].filter(Boolean).join(' \u00b7 '); li.appendChild(head);
      var body = document.createElement('div'); body.textContent = it.text_content != null ? String(it.text_content) : (it.content != null ? String(it.content) : ''); li.appendChild(body);
      list.appendChild(li);
    });
  }
  function renderNotes(items) {
    var list = $('task-notes-list'); if (!list) return;
    list.textContent = '';
    if (!items || !items.length) { var li = document.createElement('li'); li.textContent = 'No notes.'; list.appendChild(li); return; }
    items.forEach(function (it) {
      var li = document.createElement('li');
      if (it && typeof it === 'object') {
        var txt = it.content != null ? String(it.content) : (it.text != null ? String(it.text) : (it.title != null ? String(it.title) : (it.body != null ? String(it.body) : '')));
        if (!txt) { var parts = []; ['title','content','text','body','created_at'].forEach(function (k) { if (it[k] != null) parts.push(String(it[k])); }); txt = parts.join(' \u00b7 '); }
        li.textContent = txt;
      } else { li.textContent = String(it == null ? '' : it); }
      list.appendChild(li);
    });
  }
  function switchTab(name) {
    var tabs = { 'overview': 'tab-overview', 'run-log': 'tab-run-log', 'artifacts': 'tab-artifacts', 'notes': 'tab-notes' };
    Object.keys(tabs).forEach(function (k) {
      var btn = $(tabs[k]);
      if (btn) { btn.setAttribute('aria-selected', k === name ? 'true' : 'false'); if (k === name) btn.classList.add('active'); else btn.classList.remove('active'); }
    });
    document.querySelectorAll('[data-panel]').forEach(function (p) {
      p.hidden = p.getAttribute('data-panel') !== name;
    });
    if (name === 'run-log') loadRunEvents();
    else if (name === 'artifacts') loadArtifacts();
    else if (name === 'notes') loadNotes();
  }
  if (!window.__tasksListenersRegistered) {
    window.__tasksListenersRegistered = true;
    document.addEventListener('sh-global-search', function (event) { var payload = (event && event.detail) || {};
      var q = '';
      if (payload && typeof payload === 'object') q = payload.query != null ? String(payload.query) : (payload.q != null ? String(payload.q) : '');
      else if (typeof payload === 'string') q = payload;
      setVal('task-search', q);
      try { tk.setState('global_search_query', q); } catch (e) {}
      currentPage = 1;
      loadList();
    });
    document.addEventListener('sh-open-new-task', function (event) { openDialog('new-task-dialog'); });
    document.addEventListener('sh-refresh-data', function (event) { loadList(); });
    document.addEventListener('task_list_ops.list_tasks_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      var empty = $('task-list-empty'), err = $('task-list-error');
      updatePagination(payload, d);
      if (isError(d) || isError(payload)) {
        if (err) err.hidden = false;
        if (empty) empty.hidden = true;
        var list = $('task-list'); if (list) list.textContent = '';
        toast(errMsgAny(d, payload, 'Failed to load tasks'), 'error');
        return;
      }
      renderTasks(getItems(payload));
    });
    document.addEventListener('task_create_ops.create_task_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to create task'), 'error'); return; }
      closeDialog('new-task-dialog');
      ['new-task-title','new-task-description','new-task-status','new-task-priority','new-task-tags','new-task-due'].forEach(function (id) { setVal(id, ''); });
      toast('Task created', 'success');
      loadList();
    });
    document.addEventListener('task_detail_ops.get_task_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to load task'), 'error'); return; }
      var task = getTaskFromPayload(payload);
      if (task && (task.id != null || task.title != null)) populateDetail(task);
      loadSubLists();
    });
    document.addEventListener('task_detail_ops.update_task_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to update task'), 'error'); return; }
      toast('Task saved', 'success');
      loadList();
      var t = getTaskFromPayload(payload);
      if (t && (t.id != null || t.title != null)) { populateDetail(t); }
      else { var sid2 = positiveInt(currentTaskId); if (sid2) { try { document.dispatchEvent(new CustomEvent('task_detail_ops.get_task', { detail: { id: sid2 }, bubbles: true, composed: true })); } catch (e) {} } }
    });
    document.addEventListener('task_delete_ops.delete_task_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to delete task'), 'error'); return; }
      closeDialog('task-delete-confirm');
      clearDetail();
      toast('Task deleted', 'success');
      loadList();
    });
    document.addEventListener('run_event_list_ops.list_run_events_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to load run events'), 'error'); renderRunEvents([]); return; }
      renderRunEvents(getItems(payload));
    });
    document.addEventListener('run_event_create_ops.create_run_event_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to add run event'), 'error'); return; }
      setVal('run-event-content', '');
      toast('Run event added', 'success');
      loadRunEvents();
    });
    document.addEventListener('artifact_list_ops.list_artifacts_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to load artifacts'), 'error'); renderArtifacts([]); return; }
      renderArtifacts(getItems(payload));
    });
    document.addEventListener('artifact_create_ops.create_artifact_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to create artifact'), 'error'); return; }
      setVal('artifact-name-input', ''); setVal('artifact-media-type-input', ''); setVal('artifact-text-input', '');
      var af = $('artifact-file-input'); if (af) af.value = '';
      toast('Artifact created', 'success');
      loadArtifacts();
    });
    document.addEventListener('note_list_ops.list_notes_result', function (event) { var d = (event && event.detail) || {}; var payload = unwrapPayload(d);
      if (isError(d) || isError(payload)) { toast(errMsgAny(d, payload, 'Failed to load notes'), 'error'); renderNotes([]); return; }
      renderNotes(getItems(payload));
    });
    var debouncedLoad = debounce(function () { currentPage = 1; loadList(); }, 300);
    var searchEl = $('task-search');
    if (searchEl) searchEl.addEventListener('input', debouncedLoad);
    ['task-status-filter','task-priority-filter','task-sort'].forEach(function (id) { var el = $(id); if (el) el.addEventListener('change', function () { currentPage = 1; loadList(); }); });
    var tagEl = $('task-tag-filter');
    if (tagEl) { tagEl.addEventListener('input', debouncedLoad); tagEl.addEventListener('change', function () { currentPage = 1; loadList(); }); }
    var retry = $('task-retry'); if (retry) retry.addEventListener('click', function () { loadList(); });
    var prevBtn = $('task-prev'); if (prevBtn) prevBtn.addEventListener('click', function () { if (currentPage > 1) { currentPage--; loadList(); } });
    var nextBtn = $('task-next'); if (nextBtn) nextBtn.addEventListener('click', function () { if (currentPage < totalPages) { currentPage++; loadList(); } });
    var newBtn = $('new-task-btn'); if (newBtn) newBtn.addEventListener('click', function () { openDialog('new-task-dialog'); });
    document.addEventListener('click', function (ev) {
      var t = ev.target;
      if (!t || typeof t.getAttribute !== 'function') return;
      var action = t.getAttribute('data-action');
      if (action === 'new-task-submit') {
        var title = clean(val('new-task-title'));
        if (!title) { toast('Title is required', 'error'); return; }
        var payload = { title: title };
        var desc = clean(val('new-task-description')); if (!isOmittable(desc)) payload.description = desc;
        var st = clean(val('new-task-status')); if (!isOmittable(st)) payload.status = st;
        var pr = clean(val('new-task-priority')); if (!isOmittable(pr)) payload.priority = pr;
        var tags = parseTags(val('new-task-tags')); if (tags.length) payload.tags = tags;
        var due = clean(val('new-task-due')); if (!isOmittable(due)) payload.due_at = due;
        try { document.dispatchEvent(new CustomEvent('task_create_ops.create_task', { detail: payload, bubbles: true, composed: true })); } catch (e) { toast('Failed to create task', 'error'); }
      } else if (action === 'new-task-cancel') { closeDialog('new-task-dialog'); }
      else if (action === 'delete-confirm') {
        var did = positiveInt(currentTaskId); if (!did) { toast('No task selected', 'error'); return; }
        try { document.dispatchEvent(new CustomEvent('task_delete_ops.delete_task', { detail: { id: did }, bubbles: true, composed: true })); } catch (e) { toast('Failed to delete task', 'error'); }
      } else if (action === 'delete-cancel') { closeDialog('task-delete-confirm'); }
    });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') { closeDialog('new-task-dialog'); closeDialog('task-delete-confirm'); }
    });
    ['new-task-dialog','task-delete-confirm'].forEach(function (id) {
      var d = $(id); if (d) d.addEventListener('cancel', function (ev) { ev.preventDefault(); closeDialog(id); });
    });
    var saveBtn = $('task-save-btn');
    if (saveBtn) saveBtn.addEventListener('click', function () {
      var sid = positiveInt(currentTaskId); if (!sid) { toast('No task selected', 'error'); return; }
      var title = clean(val('task-detail-title'));
      if (!title) { toast('Title is required', 'error'); return; }
      var payload = { id: sid, title: title };
      var desc2 = clean(val('task-detail-description')); if (!isOmittable(desc2)) payload.description = desc2;
      var st2 = clean(val('task-detail-status')); if (!isOmittable(st2)) payload.status = st2;
      var pr2 = clean(val('task-detail-priority')); if (!isOmittable(pr2)) payload.priority = pr2;
      var tags2 = parseTags(val('task-detail-tags')); if (tags2.length) payload.tags = tags2;
      var due2 = clean(val('task-detail-due')); if (!isOmittable(due2)) payload.due_at = due2;
      try { document.dispatchEvent(new CustomEvent('task_detail_ops.update_task', { detail: payload, bubbles: true, composed: true })); } catch (e) { toast('Failed to save task', 'error'); }
    });
    var delBtn = $('task-delete-btn');
    if (delBtn) delBtn.addEventListener('click', function () {
      if (currentTaskId == null || currentTaskId === '') { toast('No task selected', 'error'); return; }
      openDialog('task-delete-confirm');
    });
    [['tab-overview','overview'],['tab-run-log','run-log'],['tab-artifacts','artifacts'],['tab-notes','notes']].forEach(function (pair) {
      var el = $(pair[0]); if (el) el.addEventListener('click', function () { switchTab(pair[1]); });
    });
    var runAdd = $('run-event-add');
    if (runAdd) runAdd.addEventListener('click', function () {
      var rid2 = positiveInt(currentTaskId); if (!rid2) { toast('No task selected', 'error'); return; }
      var type = clean(val('run-event-type')), content = clean(val('run-event-content'));
      if (!type || !content) { toast('Event type and content are required', 'error'); return; }
      var payload = { task_id: rid2, type: type, content: content };
      var sev = clean(val('run-event-severity')); if (!isOmittable(sev)) payload.severity = sev;
      try { document.dispatchEvent(new CustomEvent('run_event_create_ops.create_run_event', { detail: payload, bubbles: true, composed: true })); } catch (e) { toast('Failed to add run event', 'error'); }
    });
    var artBtn = $('artifact-create-btn');
    if (artBtn) artBtn.addEventListener('click', function () {
      var name = clean(val('artifact-name-input'));
      var text = val('artifact-text-input');
      var fileEl = $('artifact-file-input');
      var file = fileEl && fileEl.files && fileEl.files.length ? fileEl.files[0] : null;
      function doEmit(content) {
        var c = content == null ? '' : String(content);
        if (!name || !c.trim()) { toast('Artifact name and text are required', 'error'); return; }
        var payload = { name: name, text_content: c };
        var mt = clean(val('artifact-media-type-input')); if (!isOmittable(mt)) payload.media_type = mt;
        var atid = positiveInt(currentTaskId); if (atid) payload.task_id = atid;
        try { document.dispatchEvent(new CustomEvent('artifact_create_ops.create_artifact', { detail: payload, bubbles: true, composed: true })); } catch (e) { toast('Failed to create artifact', 'error'); }
      }
      if (file) {
        if (!file.size) { toast('Artifact file is empty', 'error'); return; }
        if (!name) { toast('Artifact name and text are required', 'error'); return; }
        if (typeof file.text === 'function') {
          file.text().then(function (c) { doEmit(c); }).catch(function () { toast('Failed to read artifact file', 'error'); });
        } else if (typeof FileReader !== 'undefined') {
          var reader = new FileReader();
          reader.onload = function () { doEmit(String(reader.result || '')); };
          reader.onerror = function () { toast('Failed to read artifact file', 'error'); };
          reader.readAsText(file);
        } else { toast('Failed to read artifact file', 'error'); }
        return;
      }
      doEmit(text);
    });
    try {
      var initialQ = tk.getState('global_search_query');
      if (initialQ) setVal('task-search', String(initialQ));
    } catch (e) {}
    loadList();
  }
})();
