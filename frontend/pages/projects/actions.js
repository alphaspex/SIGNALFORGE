(function () {
  'use strict';
  var runtime = null;
  try { if (typeof tk !== 'undefined' && tk) runtime = tk; } catch (e) {}
  if (!runtime && typeof window !== 'undefined' && window.tk) runtime = window.tk;
  if (!runtime) runtime = {};
  function getBridge() {
    try { if (typeof window !== 'undefined' && window.bridge) return window.bridge; } catch (e) {}
    if (runtime && runtime.bridge) return runtime.bridge;
    try { if (typeof bridge !== 'undefined' && bridge) return bridge; } catch (e) {}
    return null;
  }
  function el(id) { return document.getElementById(id); }
  function show(node) { if (!node) return; node.hidden = false; node.removeAttribute('hidden'); node.style.display = ''; }
  function hide(node) { if (!node) return; node.hidden = true; node.setAttribute('hidden', ''); node.style.display = 'none'; }
  function getState(key) { try { if (typeof runtime.getState === 'function') return runtime.getState(key); } catch (e) {} return undefined; }
  function setState(key, val) { try { if (typeof runtime.setState === 'function') runtime.setState(key, val); } catch (e) {} }
  function redirectAuth() { try { window.location.href = '../auth/auth.html'; } catch (e) {} }
  function clearAuth() { try { if (typeof runtime.clearAuth === 'function') runtime.clearAuth(); else if (typeof runtime.logout === 'function') runtime.logout(); } catch (e) {} }
  function isAdmin() { try { if (typeof runtime.isAdmin === 'function') return !!runtime.isAdmin(); } catch (e) {} var u = getState('current_user'); return !!(u && u.role === 'admin'); }
  function statusOf(err) { if (!err) return 0; return err.status || err.statusCode || (err.data && (err.data.status || err.data.statusCode)) || 0; }
  function msgOf(err, fallback) { if (!err) return fallback; return err.message || (err.data && err.data.message) || fallback; }
  var toastTimer = null;
  function toast(message, type) {
    var t = el('app-toast'); if (!t) return;
    t.setAttribute('message', message || '');
    t.setAttribute('type', type || 'success');
    show(t);
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.removeAttribute('message'); hide(t); }, 4000);
  }
  function handleError(err, fallback) {
    var s = statusOf(err);
    if (s === 401) { clearAuth(); redirectAuth(); return true; }
    if (s === 403) { toast('Admin only', 'error'); return true; }
    return false;
  }
  async function bridgeCall(namedNames, requestName, payload) {
    var b = getBridge();
    if (!b) throw new Error('Bridge unavailable');
    for (var i = 0; i < namedNames.length; i++) {
      var n = namedNames[i];
      if (typeof b[n] === 'function') {
        try { return await b[n](payload); } catch (e) { if (statusOf(e)) throw e; }
      }
    }
    if (typeof b.request === 'function') return await b.request(requestName, payload);
    throw new Error('Bridge unavailable');
  }
  function userLabel(u) {
    if (!u) return '';
    if (typeof u === 'string') return u;
    var name = u.name || u.email || String(u.id != null ? u.id : '');
    var role = u.role || '';
    if (u.name && role) return name + ' (' + role + ')';
    if (u.name) return name;
    if (u.email && role) return u.email + ' (' + role + ')';
    return name;
  }
  function renderCurrentUser() {
    var label = el('current-user-label'); if (!label) return;
    var u = getState('current_user');
    if (!u) { label.textContent = ''; return; }
    if (u.name && u.role) label.textContent = u.name + ' (' + u.role + ')';
    else if (u.name) label.textContent = u.name;
    else if (u.email) label.textContent = u.email;
    else label.textContent = '';
  }
  function renderApiBase() {
    var label = el('api-base-label'); if (!label) return;
    var v = '';
    try { if (typeof runtime.getApiBaseUrl === 'function') v = runtime.getApiBaseUrl() || ''; } catch (e) {}
    if (!v) v = getState('api_base_url') || '';
    label.textContent = v;
  }
  function applyAdminGating() {
    var admin = isAdmin();
    var form = el('create-project-form');
    var note = el('create-project-note');
    if (!admin) { if (form) hide(form); if (note) show(note); } else { if (form) show(form); if (note) hide(note); }
    var mNote = el('membership-note');
    var sel = el('member-user-select');
    var addBtn = el('add-member-btn');
    if (!admin) { if (mNote) show(mNote); if (sel) hide(sel); if (addBtn) hide(addBtn); }
    else { if (mNote) hide(mNote); if (sel) show(sel); if (addBtn) show(addBtn); }
    var list = el('member-list');
    if (list) {
      var btns = list.querySelectorAll('[data-user-id]');
      for (var i = 0; i < btns.length; i++) { if (!admin) hide(btns[i]); else show(btns[i]); }
    }
    return admin;
  }
  function getProjects() { var p = getState('projects'); return Array.isArray(p) ? p : []; }
  function getUsers() { var u = getState('users'); return Array.isArray(u) ? u : []; }
  function selectedProject() {
    var projects = getProjects();
    var sid = getState('selected_project_id');
    if (sid == null) { try { sid = localStorage.getItem('tk_selected_project_id'); } catch (e) {} }
    if (sid != null) {
      for (var i = 0; i < projects.length; i++) { if (String(projects[i].id) === String(sid)) return projects[i]; }
    }
    return projects.length ? projects[0] : null;
  }
  function resolveUser(entry) {
    var users = getUsers();
    var id = null; var obj = null;
    if (entry && typeof entry === 'object') { obj = entry; id = entry.id != null ? entry.id : (entry.user_id != null ? entry.user_id : null); }
    else { id = entry; }
    if (obj && (obj.name || obj.email)) return obj;
    if (id != null) { for (var i = 0; i < users.length; i++) { if (String(users[i].id) === String(id)) return users[i]; } }
    return obj || { id: id };
  }
  function renderMembership() {
    var list = el('member-list'); if (!list) return;
    list.textContent = '';
    var proj = selectedProject();
    if (!proj) { applyAdminGating(); return; }
    var members = proj.members || proj.member_ids || proj.users || proj.user_ids || [];
    if (!Array.isArray(members)) members = [];
    var admin = isAdmin();
    members.forEach(function (entry) {
      var u = resolveUser(entry);
      var li = document.createElement('li');
      var span = document.createElement('span');
      var uid = u.id != null ? u.id : entry;
      span.textContent = userLabel(u) || String(uid);
      if (!u.name && !u.email && uid != null) span.textContent = String(uid);
      li.appendChild(span);
      if (admin) {
        var btn = document.createElement('sh-button');
        btn.setAttribute('data-user-id', String(uid));
        btn.setAttribute('type', 'button');
        btn.textContent = 'Remove';
        li.appendChild(btn);
      }
      list.appendChild(li);
    });
    applyAdminGating();
  }
  function renderProjects() {
    var list = el('project-list'); if (!list) return;
    list.textContent = '';
    var projects = getProjects();
    var sid = getState('selected_project_id');
    projects.forEach(function (p) {
      var card = document.createElement('div');
      card.className = 'panel';
      if (sid != null && String(p.id) === String(sid)) { card.classList.add('selected'); card.setAttribute('aria-current', 'true'); }
      var title = document.createElement('h3'); title.textContent = p.name || String(p.id != null ? p.id : 'Project'); card.appendChild(title);
      var idEl = document.createElement('p'); idEl.textContent = 'ID: ' + (p.id != null ? p.id : ''); card.appendChild(idEl);
      if (p.created_at) { var c = document.createElement('p'); c.textContent = String(p.created_at); card.appendChild(c); }
      var btn = document.createElement('button');
      btn.setAttribute('type', 'button');
      btn.setAttribute('data-project-id', String(p.id));
      btn.textContent = 'Open tasks';
      card.appendChild(btn);
      list.appendChild(card);
    });
    renderMembership();
  }
  function renderUsersSelect() {
    var sel = el('member-user-select'); if (!sel) return;
    sel.textContent = '';
    getUsers().forEach(function (u) {
      var opt = document.createElement('option');
      opt.value = String(u.id);
      opt.textContent = userLabel(u) || String(u.id);
      sel.appendChild(opt);
    });
  }
  async function loadProjects() {
    setState('projects_loading', true); setState('projects_error', null);
    var loading = el('projects-loading'); var errEl = el('projects-error'); var empty = el('projects-empty'); var list = el('project-list');
    if (loading) show(loading); if (errEl) hide(errEl); if (empty) hide(empty);
    try {
      var res = await bridgeCall(['listProjects', 'list_projects'], 'list_projects', { params: {}, body: null });
      var projects = (res && res.projects) || res || [];
      if (!Array.isArray(projects)) projects = [];
      setState('projects', projects); setState('projects_loading', false); setState('projects_error', null);
      if (loading) hide(loading);
      if (!projects.length) { if (empty) show(empty); if (list) list.textContent = ''; }
      else { if (empty) hide(empty); renderProjects(); }
      renderMembership();
    } catch (err) {
      setState('projects_loading', false); setState('projects_error', msgOf(err, 'Could not load projects'));
      if (loading) hide(loading); if (empty) hide(empty);
      if (errEl) { errEl.setAttribute('message', msgOf(err, 'Could not load projects')); show(errEl); }
      if (!handleError(err)) {}
    }
  }
  async function loadUsers() {
    setState('users_loading', true); setState('users_error', null);
    var loading = el('users-loading'); var errEl = el('users-error'); var empty = el('users-empty');
    if (loading) show(loading); if (errEl) hide(errEl); if (empty) hide(empty);
    try {
      var res = await bridgeCall(['listUsers', 'list_users'], 'list_users', { params: {}, body: null });
      var users = (res && res.users) || res || [];
      if (!Array.isArray(users)) users = [];
      setState('users', users); setState('users_loading', false); setState('users_error', null);
      if (loading) hide(loading);
      if (!users.length) { if (empty) show(empty); } else { if (empty) hide(empty); }
      renderUsersSelect(); renderMembership();
    } catch (err) {
      setState('users_loading', false); setState('users_error', msgOf(err, 'Could not load users'));
      if (loading) hide(loading); if (empty) hide(empty);
      if (errEl) { errEl.setAttribute('message', msgOf(err, 'Could not load users')); show(errEl); }
      handleError(err);
    }
  }
  async function ensureCurrentUser() {
    var token = getState('auth_token');
    if (!token) { try { token = localStorage.getItem('tk_auth_token'); } catch (e) {} }
    var user = getState('current_user');
    if (!token && !user) { redirectAuth(); return false; }
    if (token && !user) {
      try {
        var res = await bridgeCall(['getMe', 'get_me'], 'get_me', { params: {}, body: null });
        var u = (res && (res.user || res.current_user)) || res;
        if (u) setState('current_user', u);
      } catch (err) {
        if (statusOf(err) === 401) { clearAuth(); redirectAuth(); return false; }
        handleError(err); return false;
      }
    }
    try { if (typeof runtime.requireAuth === 'function') { var ok = runtime.requireAuth(); if (ok === false) return false; } } catch (e) {}
    return true;
  }
  function initStateDefaults() {
    if (getState('users') === undefined) setState('users', []);
    if (getState('users_loading') === undefined) setState('users_loading', false);
    if (getState('users_error') === undefined) setState('users_error', null);
    if (getState('projects') === undefined) setState('projects', []);
    if (getState('projects_loading') === undefined) setState('projects_loading', false);
    if (getState('projects_error') === undefined) setState('projects_error', null);
    if (getState('selected_project_id') === undefined) {
      var sid = null; try { sid = localStorage.getItem('tk_selected_project_id'); } catch (e) {}
      if (sid != null) setState('selected_project_id', sid);
    }
  }
  function bind() {
    initStateDefaults();
    renderCurrentUser(); renderApiBase(); applyAdminGating();
    var logoutBtn = el('logout-btn');
    if (logoutBtn) logoutBtn.addEventListener('click', function () { try { if (typeof runtime.logout === 'function') runtime.logout(); else { clearAuth(); redirectAuth(); } } catch (e) { clearAuth(); redirectAuth(); } });
    var projErr = el('projects-error');
    if (projErr) { projErr.addEventListener('retry', function () { loadProjects(); }); projErr.addEventListener('click', function () { loadProjects(); }); }
    var usersErr = el('users-error');
    if (usersErr) { usersErr.addEventListener('retry', function () { loadUsers(); }); usersErr.addEventListener('click', function () { loadUsers(); }); }
    var list = el('project-list');
    if (list) list.addEventListener('click', function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest('[data-project-id]') : null;
      if (!btn) return;
      var id = btn.getAttribute('data-project-id');
      setState('selected_project_id', id);
      try { localStorage.setItem('tk_selected_project_id', String(id)); } catch (e) {}
      try { if (typeof runtime.navigate === 'function') runtime.navigate('tasks'); else window.location.href = '../tasks/tasks.html'; } catch (e) { window.location.href = '../tasks/tasks.html'; }
    });
    var form = el('create-project-form');
    if (form) form.addEventListener('submit', async function (ev) {
      ev.preventDefault();
      var input = el('project-name'); var errEl = el('project-name-error');
      var name = input ? input.value.trim() : '';
      if (!name) { if (errEl) { errEl.textContent = 'Project name is required'; show(errEl); } return; }
      if (errEl) { errEl.textContent = ''; hide(errEl); }
      try {
        await bridgeCall(['createProject', 'create_project'], 'create_project', { params: {}, body: { name: name } });
        if (input) input.value = '';
        toast('Project created.', 'success');
        await loadProjects();
      } catch (err) { if (!handleError(err)) toast(msgOf(err, 'Could not create project'), 'error'); }
    });
    var addBtn = el('add-member-btn');
    if (addBtn) addBtn.addEventListener('click', async function () {
      var proj = selectedProject();
      var sel = el('member-user-select');
      var uid = sel ? parseInt(sel.value, 10) : NaN;
      if (!proj || isNaN(uid)) { toast('Select a project and user.', 'error'); return; }
      try {
        await bridgeCall(['addMember', 'add_member'], 'add_member', { params: { id: String(proj.id) }, body: { user_id: uid } });
        toast('Member added.', 'success');
        await loadProjects(); await loadUsers(); renderMembership();
      } catch (err) { if (!handleError(err)) toast(msgOf(err, 'Could not add member'), 'error'); }
    });
    var memberList = el('member-list');
    if (memberList) memberList.addEventListener('click', async function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest('[data-user-id]') : null;
      if (!btn) return;
      var proj = selectedProject(); if (!proj) return;
      var uid = parseInt(btn.getAttribute('data-user-id'), 10);
      if (isNaN(uid)) return;
      try {
        var res = await bridgeCall(['removeMember', 'remove_member'], 'remove_member', { params: { id: String(proj.id) }, body: { user_id: uid } });
        await loadProjects(); await loadUsers(); renderMembership();
        if (res && typeof res.unassigned === 'number') toast('Removed member. ' + res.unassigned + ' task(s) unassigned.', 'success');
        else toast('Removed member.', 'success');
      } catch (err) { if (!handleError(err)) toast(msgOf(err, 'Could not remove member'), 'error'); }
    });
    if (runtime && typeof runtime.onState === 'function') {
      try { runtime.onState('current_user', function () { renderCurrentUser(); applyAdminGating(); }); } catch (e) {}
      try { runtime.onState('api_base_url', function () { renderApiBase(); }); } catch (e) {}
      try { runtime.onState('projects', function () { renderProjects(); }); } catch (e) {}
      try { runtime.onState('users', function () { renderUsersSelect(); renderMembership(); }); } catch (e) {}
      try { runtime.onState('selected_project_id', function () { renderProjects(); }); } catch (e) {}
    }
    (async function () {
      var ok = await ensureCurrentUser();
      renderCurrentUser(); renderApiBase(); applyAdminGating();
      if (!ok && !getState('current_user')) return;
      await loadProjects();
      await loadUsers();
      renderProjects(); renderMembership(); applyAdminGating();
    })();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', bind); else bind();
})();
