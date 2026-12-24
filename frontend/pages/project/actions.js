(function () {
  'use strict';
  var page = 1;
  var totalPages = 1;
  var total = 0;
  var currentTaskId = null;
  var tasksCache = {};
  var currentUser = null;
  var selectedProjectId = null;
  var projectMembers = null;
  var searchTimer = null;
  var allUsers = [];

  function $(id) { return document.getElementById(id); }
  function val(id) { var el = $(id); return el ? el.value : ''; }
  function setHidden(id, hidden) { var el = $(id); if (!el) return; el.hidden = hidden; try { if (hidden) el.setAttribute('hidden', ''); else el.removeAttribute('hidden'); } catch (e) {} }
  function bridge() { return window.ProjectBridge || null; }

  function toast(message, type) {
    var region = document.querySelector('sh-toast-region') || document.querySelector('.toast-region-fallback');
    if (!region) return;
    try {
      var method = region.showToast || region.toast || region.push || region.show;
      if (typeof method === 'function') { method.call(region, message, type || 'success'); return; }
    } catch (e) {}
    var el = document.createElement('div');
    el.textContent = message;
    el.setAttribute('role', type === 'error' ? 'alert' : 'status');
    el.style.cssText = 'padding:.7rem 1rem;margin:.5rem;border-radius:9px;background:' + (type === 'error' ? '#fef2f2' : '#ecfdf5') + ';color:' + (type === 'error' ? '#991b1b' : '#065f46') + ';border:1px solid ' + (type === 'error' ? '#fecaca' : '#a7f3d0');
    region.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 4000);
  }

  function navigate(slug) {
    try { if (typeof tk !== 'undefined' && tk && typeof tk.navigate === 'function') { tk.navigate(slug); return; } } catch (e) {}
    if (slug === 'auth') window.location.href = '../auth/auth.html';
    else if (slug === 'projects') window.location.href = '../projects/projects.html';
  }

  function isUnauthorized(err) {
    if (!err) return false;
    var s = err.status || err.statusCode || err.code;
    return s === 401 || String(s) === '401' || String(err.message || '').indexOf('401') !== -1;
  }

  function handleUnauthorized() {
    currentUser = null;
    try { if (typeof tk !== 'undefined' && tk && typeof tk.setState === 'function') { tk.setState('token', null); tk.setState('currentUser', null); } } catch (e) {}
    navigate('auth');
  }

  function guard() {
    var token = null;
    try { token = tk.getState('token'); } catch (e) {}
    if (!token) { handleUnauthorized(); return false; }
    try { selectedProjectId = tk.getState('selectedProjectId'); } catch (e) {}
    if (!selectedProjectId) { toast('Please select a project first.', 'error'); navigate('projects'); return false; }
    return true;
  }

  function getLimit() { var n = parseInt(val('page-size'), 10); return n > 0 ? n : 20; }

  function userId(u) { return u && (u.id !== undefined ? u.id : u.user_id); }
  function userName(u) {
    if (!u) return '';
    if (typeof u === 'string') return u;
    return u.name || u.username || u.email || (userId(u) != null ? String(userId(u)) : '');
  }

  function populateAssignees(list) {
    var seen = {};
    var opts = [];
    (list || []).forEach(function (u) {
      var id = userId(u);
      if (id === undefined || id === null || id === '') return;
      var key = String(id);
      if (seen[key]) return;
      seen[key] = true;
      opts.push({ id: id, name: userName(u) || String(id) });
    });
    ['filter-assignee', 'task-assignee'].forEach(function (sid) {
      var sel = $(sid);
      if (!sel) return;
      var prev = sel.value;
      while (sel.firstChild) sel.removeChild(sel.firstChild);
      var un = document.createElement('option');
      un.value = ''; un.textContent = 'Unassigned';
      sel.appendChild(un);
      opts.forEach(function (o) {
        var op = document.createElement('option');
        op.value = String(o.id); op.textContent = o.name;
        sel.appendChild(op);
      });
      if (prev && opts.some(function (o) { return String(o.id) === prev; })) sel.value = prev;
    });
  }

  function assigneesFromTasks() {
    var map = {};
    Object.keys(tasksCache).forEach(function (k) {
      var t = tasksCache[k];
      var aid = t.assignee_id !== undefined && t.assignee_id !== null ? t.assignee_id : (t.assignee && userId(t.assignee));
      if (aid === undefined || aid === null || aid === '') return;
      var name = (t.assignee && userName(t.assignee)) || t.assignee_name || String(aid);
      map[String(aid)] = { id: aid, name: name };
    });
    return Object.keys(map).map(function (k) { return map[k]; });
  }

  function refreshFallbackAssignees() {
    if (currentUser && currentUser.role === 'admin' && allUsers.length) return;
    if (projectMembers && projectMembers.length && allUsers.length) return;
    var list = [];
    if (currentUser) list.push(currentUser);
    assigneesFromTasks().forEach(function (u) { list.push(u); });
    populateAssignees(list);
  }

  async function loadProjectMeta() {
    var b = bridge(); if (!b) return;
    try {
      var res = await b.projectsList();
      var projects = (res && (res.projects || res.data || res.items)) || (Array.isArray(res) ? res : []);
      var proj = null;
      for (var i = 0; i < projects.length; i++) { if (String(projects[i].id) === String(selectedProjectId)) { proj = projects[i]; break; } }
      if (proj) {
        var titleEl = $('project-title');
        if (titleEl) titleEl.textContent = proj.title || proj.name || '';
        projectMembers = proj.members || null;
      }
    } catch (e) {}
    if (currentUser && currentUser.role === 'admin') {
      try {
        var ures = await b.usersList();
        var users = (ures && (ures.users || ures.data || ures.items)) || (Array.isArray(ures) ? ures : []);
        allUsers = users;
        var filtered = users;
        if (projectMembers && projectMembers.length) {
          var ids = projectMembers.map(function (m) { return String(typeof m === 'object' ? userId(m) : m); });
          filtered = users.filter(function (u) { return ids.indexOf(String(userId(u))) !== -1; });
          if (!filtered.length) filtered = users;
        }
        populateAssignees(filtered);
      } catch (e) {}
    }
  }

  function extractList(res) {
    if (!res) return { items: [], total: 0 };
    if (Array.isArray(res)) return { items: res, total: res.length };
    var items = res.tasks || res.data || res.items || res.results || [];
    var tot = res.total !== undefined ? res.total : (res.pagination && res.pagination.total !== undefined ? res.pagination.total : items.length);
    return { items: items, total: tot };
  }

  async function loadTasks() {
    if (!guard()) return;
    var b = bridge(); if (!b) return;
    setHidden('tasks-loading', false);
    setHidden('tasks-error', true);
    setHidden('tasks-empty', true);
    var limit = getLimit();
    var query = { page: page, limit: limit };
    var status = val('filter-status');
    var assignee = val('filter-assignee');
    var search = val('task-search');
    if (status) query.status = status;
    if (assignee) query.assignee_id = assignee;
    if (search) query.search = search;
    try {
      var res = await b.tasksList(selectedProjectId, query);
      var parsed = extractList(res);
      var items = parsed.items;
      total = parsed.total;
      totalPages = Math.max(1, Math.ceil(total / limit) || 1);
      if (page > totalPages) page = totalPages;
      tasksCache = {};
      items.forEach(function (t) { if (t && t.id !== undefined) tasksCache[String(t.id)] = t; });
      renderTasks(items);
      var info = $('page-info');
      if (info) info.textContent = 'Page ' + page + ' of ' + totalPages + ' (' + total + ')';
      var prev = $('page-prev'); if (prev) { prev.disabled = page <= 1; if (prev.tagName === 'SH-BUTTON') { if (page <= 1) prev.setAttribute('disabled', ''); else prev.removeAttribute('disabled'); } }
      var next = $('page-next'); if (next) { next.disabled = page >= totalPages; if (next.tagName === 'SH-BUTTON') { if (page >= totalPages) next.setAttribute('disabled', ''); else next.removeAttribute('disabled'); } }
      if (!items.length) setHidden('tasks-empty', false);
      refreshFallbackAssignees();
    } catch (err) {
      if (isUnauthorized(err)) { handleUnauthorized(); return; }
      var errEl = $('tasks-error');
      if (errEl) {
        var errMsg = (err && err.message) || 'Failed to load tasks.';
        setErrorMessage('tasks-error', errMsg);
        setHidden('tasks-error', false);
      }
    } finally { setHidden('tasks-loading', true); }
  }

  function renderTasks(items) {
    var list = $('tasks-list'); if (!list) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    items.forEach(function (task) {
      var card = document.createElement('article');
      card.className = 'task-card';
      card.setAttribute('data-task-id', String(task.id));
      var h = document.createElement('h3'); h.textContent = task.title || ''; card.appendChild(h);
      var p = document.createElement('p'); p.textContent = task.description || ''; card.appendChild(p);
      var badge = null;
      try { badge = document.createElement('sh-badge'); } catch (e) { badge = null; }
      if (!badge || badge.tagName !== 'SH-BADGE') badge = document.createElement('span');
      badge.className = 'badge';
      badge.textContent = task.status || '';
      badge.dataset.status = task.status || '';
      var variantMap = { todo: 'slate', doing: 'amber', done: 'green' };
      var variant = variantMap[task.status] || 'slate';
      badge.setAttribute('variant', variant);
      badge.setAttribute('data-variant', variant);
      card.appendChild(badge);
      var meta = document.createElement('div'); meta.className = 'task-meta';
      var aSpan = document.createElement('span'); aSpan.setAttribute('data-assignee', '');
      var aid = task.assignee_id !== undefined && task.assignee_id !== null ? task.assignee_id : (task.assignee ? userId(task.assignee) : null);
      var aname = task.assignee ? userName(task.assignee) : (task.assignee_name || null);
      aSpan.textContent = aid ? (aname ? aname + ' (' + aid + ')' : String(aid)) : 'Unassigned';
      meta.appendChild(aSpan);
      var due = document.createElement('span'); due.setAttribute('data-due', ''); due.textContent = task.due_date || ''; meta.appendChild(due);
      var ver = document.createElement('span'); ver.setAttribute('data-version', ''); ver.textContent = task.version !== undefined ? 'v' + task.version : ''; meta.appendChild(ver);
      card.appendChild(meta);
      var actions = document.createElement('div'); actions.className = 'task-actions';
      [['Edit', 'data-edit-task', 'btn'], ['Comments', 'data-comments-task', 'btn'], ['Delete', 'data-delete-task', 'btn btn-danger']].forEach(function (cfg) {
        var btn = document.createElement('button');
        btn.type = 'button'; btn.className = cfg[2]; btn.textContent = cfg[0];
        btn.setAttribute(cfg[1], ''); btn.setAttribute('data-task-id', String(task.id));
        actions.appendChild(btn);
      });
      card.appendChild(actions);
      list.appendChild(card);
    });
  }

  function syncModal(id, open) {
    var m = $(id); if (!m) return;
    m.hidden = !open;
    try { m.open = open; } catch (e) {}
    if (m.tagName === 'SH-MODAL' || m.hasAttribute('open') || 'open' in m) {
      if (open) m.setAttribute('open', ''); else m.removeAttribute('open');
    }
  }
  function openModal(id) { syncModal(id, true); }
  function closeModal(id) { syncModal(id, false); }

  function clearTaskForm() {
    var f = $('task-form'); if (f) f.reset();
    var idEl = $('task-id'); if (idEl) idEl.value = '';
    var vEl = $('task-version'); if (vEl) vEl.value = '';
    setHidden('task-form-error', true);
    setErrorMessage('task-form-error', '');
    setHidden('task-reload-btn', true);
  }

  function populateTaskForm(task) {
    clearTaskForm();
    if (!task) return;
    if ($('task-id')) $('task-id').value = String(task.id);
    if ($('task-version')) $('task-version').value = task.version !== undefined && task.version !== null ? String(task.version) : '';
    if ($('task-title')) $('task-title').value = task.title || '';
    if ($('task-description')) $('task-description').value = task.description || '';
    if ($('task-status')) $('task-status').value = task.status || 'todo';
    var aid = task.assignee_id !== undefined && task.assignee_id !== null ? task.assignee_id : (task.assignee ? userId(task.assignee) : '');
    if ($('task-assignee')) $('task-assignee').value = aid ? String(aid) : '';
    if ($('task-due-date')) $('task-due-date').value = task.due_date ? String(task.due_date).slice(0, 10) : '';
  }

  function setErrorMessage(id, msg) {
    var host = $(id); if (!host) return;
    var msgEl = host.querySelector ? host.querySelector('[data-error-message]') : null;
    if (msgEl) msgEl.textContent = msg || '';
    else { try { host.textContent = msg || ''; } catch (e) {} }
  }

  function showFormError(msg) {
    var e = $('task-form-error'); if (!e) return;
    setErrorMessage('task-form-error', msg);
    setHidden('task-form-error', false);
  }

  async function loadComments(taskId) {
    var b = bridge(); if (!b) return;
    setHidden('comments-loading', false);
    setHidden('comments-error', true);
    setHidden('comments-empty', true);
    var listEl = $('comments-list'); if (listEl) { while (listEl.firstChild) listEl.removeChild(listEl.firstChild); }
    try {
      var res = await b.commentsList(taskId, { page: 1, limit: 50 });
      var items = [];
      if (Array.isArray(res)) items = res;
      else if (res) items = res.comments || res.data || res.items || [];
      if (listEl) {
        items.forEach(function (c) {
          var item = document.createElement('div'); item.className = 'comment-item';
          var p = document.createElement('p'); p.textContent = c.body || c.text || ''; item.appendChild(p);
          var meta = document.createElement('div'); meta.className = 'comment-meta';
          var author = c.author ? userName(c.author) : (c.author_name || c.user_id || '');
          meta.textContent = (author ? String(author) + ' ' : '') + (c.created_at || '');
          item.appendChild(meta);
          listEl.appendChild(item);
        });
      }
      if (!items.length) setHidden('comments-empty', false);
    } catch (e) { setHidden('comments-error', false); }
    finally { setHidden('comments-loading', true); }
  }

  function bind() {
    var searchEl = $('task-search');
    if (searchEl) searchEl.addEventListener('input', function () {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(function () { page = 1; loadTasks(); }, 300);
    });
    ['filter-status', 'filter-assignee', 'page-size'].forEach(function (id) {
      var el = $(id);
      if (el) el.addEventListener('change', function () { page = 1; loadTasks(); });
    });
    var prev = $('page-prev'); if (prev) prev.addEventListener('click', function () { if (page > 1) { page--; loadTasks(); } });
    var next = $('page-next'); if (next) next.addEventListener('click', function () { if (page < totalPages) { page++; loadTasks(); } });
    var retry = $('tasks-retry'); if (retry) retry.addEventListener('click', function () { loadTasks(); });
    var newBtn = $('new-task-btn'); if (newBtn) newBtn.addEventListener('click', function () { clearTaskForm(); openModal('task-modal'); });
    var cancel = $('task-cancel'); if (cancel) cancel.addEventListener('click', function () { closeModal('task-modal'); });
    var reloadBtn = $('task-reload-btn');
    if (reloadBtn) reloadBtn.addEventListener('click', async function () {
      var id = val('task-id');
      await loadTasks();
      var fresh = id ? tasksCache[String(id)] : null;
      if (fresh) populateTaskForm(fresh); else closeModal('task-modal');
    });
    var list = $('tasks-list');
    if (list) list.addEventListener('click', async function (ev) {
      var target = ev.target;
      var editBtn = target.closest ? target.closest('[data-edit-task]') : null;
      var delBtn = target.closest ? target.closest('[data-delete-task]') : null;
      var comBtn = target.closest ? target.closest('[data-comments-task]') : null;
      var b = bridge(); if (!b) return;
      if (editBtn) {
        var eid = editBtn.getAttribute('data-task-id');
        populateTaskForm(tasksCache[String(eid)] || null);
        openModal('task-modal');
      } else if (delBtn) {
        var did = delBtn.getAttribute('data-task-id');
        if (!window.confirm('Delete this task?')) return;
        try { await b.tasksDelete(did); await loadTasks(); window.dispatchEvent(new Event('tasks-changed')); toast('Task deleted.', 'success'); }
        catch (e) { toast((e && e.message) || 'Failed to delete task.', 'error'); }
      } else if (comBtn) {
        currentTaskId = comBtn.getAttribute('data-task-id');
        openModal('comments-modal');
        loadComments(currentTaskId);
      }
    });
    var form = $('task-form');
    if (form) form.addEventListener('submit', async function (ev) {
      ev.preventDefault();
      var b = bridge(); if (!b) return;
      var title = val('task-title').trim();
      if (!title) { showFormError('Title is required.'); return; }
      var assigneeVal = val('task-assignee');
      var dueVal = val('task-due-date');
      var body = {
        title: title,
        description: val('task-description'),
        status: val('task-status') || 'todo',
        assignee_id: assigneeVal === '' ? null : parseInt(assigneeVal, 10),
        due_date: dueVal === '' ? null : dueVal
      };
      var id = val('task-id');
      var isCreate = !id;
      try {
        if (isCreate) await b.tasksCreate(selectedProjectId, body);
        else {
          var payload = { version: parseInt(val('task-version'), 10) };
          Object.keys(body).forEach(function (k) { payload[k] = body[k]; });
          await b.tasksUpdate(id, payload);
        }
        closeModal('task-modal');
        if (isCreate) page = 1;
        await loadTasks();
        window.dispatchEvent(new Event('tasks-changed'));
        toast(isCreate ? 'Task created.' : 'Task updated.', 'success');
      } catch (err) {
        var statusCode = err && (err.status || err.statusCode || err.code);
        var msg = (err && err.message) || '';
        if (!isCreate && (statusCode === 409 || String(statusCode) === '409' || msg.indexOf('409') !== -1)) {
          showFormError('This task was changed by someone else. Reload and try again.');
          setHidden('task-reload-btn', false);
        } else {
          showFormError(msg || 'Failed to save task.');
        }
      }
    });
    var cform = $('comment-form');
    if (cform) cform.addEventListener('submit', async function (ev) {
      ev.preventDefault();
      var b = bridge(); if (!b || !currentTaskId) return;
      var bodyText = val('comment-body');
      if (!bodyText.trim()) return;
      try {
        await b.commentsCreate(currentTaskId, { body: bodyText });
        var cb = $('comment-body'); if (cb) cb.value = '';
        await loadComments(currentTaskId);
        toast('Comment added.', 'success');
      } catch (e) { toast((e && e.message) || 'Failed to add comment.', 'error'); }
    });
    var taskSubmit = $('task-submit');
    if (taskSubmit) taskSubmit.addEventListener('click', function () {
      if (taskSubmit.tagName === 'SH-BUTTON' && form && typeof form.requestSubmit === 'function') form.requestSubmit();
    });
    var commentSubmit = $('comment-submit');
    if (commentSubmit) commentSubmit.addEventListener('click', function () {
      if (commentSubmit.tagName === 'SH-BUTTON' && cform && typeof cform.requestSubmit === 'function') cform.requestSubmit();
    });
    ['task-modal', 'comments-modal'].forEach(function (mid) {
      var m = $(mid);
      if (m) m.addEventListener('click', function (ev) { if (ev.target === m) closeModal(mid); });
    });
    window.addEventListener('project-selected', async function (ev) {
      var detailId = ev && ev.detail && (ev.detail.projectId || ev.detail.id || ev.detail.selectedProjectId);
      try { var s = tk.getState('selectedProjectId'); if (s) selectedProjectId = s; } catch (e) {}
      if (!selectedProjectId && detailId) selectedProjectId = detailId;
      if (!selectedProjectId) return;
      page = 1;
      await loadProjectMeta();
      loadTasks();
    });
    window.addEventListener('auth-changed', async function () {
      try { currentUser = tk.getState('currentUser') || currentUser; } catch (e) {}
      if (!guard()) return;
      await initUser();
      await loadProjectMeta();
      page = 1;
      loadTasks();
    });
  }

  async function initUser() {
    try { currentUser = tk.getState('currentUser'); } catch (e) {}
    var b = bridge(); if (!b) return;
    if (!currentUser) {
      try {
        var res = await b.authMe();
        currentUser = (res && (res.user || res.data || res)) || null;
        if (currentUser && typeof currentUser === 'object') { try { tk.setState('currentUser', currentUser); } catch (e) {} }
      } catch (e) {
        if (isUnauthorized(e)) { handleUnauthorized(); return; }
      }
    }
    if (!currentUser) {
      try { var t = tk.getState('token'); if (!t) handleUnauthorized(); } catch (e) {}
    }
  }

  async function init() {
    if (!guard()) return;
    bind();
    await initUser();
    await loadProjectMeta();
    if (!allUsers.length) refreshFallbackAssignees();
    await loadTasks();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
