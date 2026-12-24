(function () {
  'use strict';
  function $(id) { return document.getElementById(id); }
  function show(el) { if (!el) return; try { el.hidden = false; } catch (e) {} try { el.removeAttribute('hidden'); } catch (e) {} }
  function hide(el) { if (!el) return; try { el.hidden = true; } catch (e) {} try { el.setAttribute('hidden', ''); } catch (e) {} }
  function setText(id, text) { var el = $(id); if (!el) return; try { el.textContent = text == null ? '' : String(text); } catch (e) {} }
  function setDisabled(id, val) { var el = $(id); if (!el) return; try { el.disabled = !!val; } catch (e) {} try { if (val) el.setAttribute('disabled', ''); else el.removeAttribute('disabled'); } catch (e) {} }
  function dispatch(name, detail) {
    try { document.dispatchEvent(new CustomEvent(name, { detail: detail || {}, bubbles: true, composed: true })); } catch (e) {}
    try { window.dispatchEvent(new CustomEvent(name, { detail: detail || {}, bubbles: true, composed: true })); } catch (e) {}
  }
  function getState(key) {
    try { if (window.tk && typeof window.tk.getState === 'function') return window.tk.getState(key); } catch (e) {}
    try { if (typeof tk !== 'undefined' && tk && typeof tk.getState === 'function') return tk.getState(key); } catch (e) {}
    try { if (window.__tkState && key in window.__tkState) return window.__tkState[key]; } catch (e) {}
    try { if (window.tkState && key in window.tkState) return window.tkState[key]; } catch (e) {}
    return null;
  }
  function setState(key, val) {
    try { if (window.tk && typeof window.tk.setState === 'function') { window.tk.setState(key, val); return; } } catch (e) {}
    try { if (typeof tk !== 'undefined' && tk && typeof tk.setState === 'function') { tk.setState(key, val); return; } } catch (e) {}
    try { window.__tkState = window.__tkState || {}; window.__tkState[key] = val; } catch (e) {}
  }
  function navigate(url) {
    try { if (window.tk && typeof window.tk.navigate === 'function') { window.tk.navigate(url); return; } } catch (e) {}
    try { if (typeof tk !== 'undefined' && tk && typeof tk.navigate === 'function') { tk.navigate(url); return; } } catch (e) {}
    window.location.href = url;
  }
  function getToken() {
    var t = getState('token');
    if (t) return t;
    try { t = localStorage.getItem('token') || localStorage.getItem('tk_token') || sessionStorage.getItem('token'); } catch (e) {}
    return t || null;
  }
  function getCurrentUser() { return getState('currentUser') || null; }
  function isAdmin(user) { return !!(user && user.role === 'admin'); }
  var cachedProjects = [];
  var cachedUsers = [];
  var currentMembersProjectId = null;
  function toast(message, type) {
    if (!message) return;
    var region = $('toast-region') || document.querySelector('sh-toast-region');
    if (region) {
      try { if (typeof region.showToast === 'function') { region.showToast(message); return; } } catch (e) {}
      try { if (typeof region.toast === 'function') { region.toast(message); return; } } catch (e) {}
      try { if (typeof region.addToast === 'function') { region.addToast(message); return; } } catch (e) {}
      try { if (typeof region.push === 'function') { region.push(message); return; } } catch (e) {}
      try { if (typeof region.show === 'function') { region.show(message); return; } } catch (e) {}
      try { dispatch('sh-toast', { message: String(message), type: type || 'info' }); } catch (e) {}
      var div = document.createElement('div');
      div.className = 'toast'; div.setAttribute('role', 'status'); div.textContent = String(message);
      region.appendChild(div);
      setTimeout(function () { if (div.parentNode) div.parentNode.removeChild(div); }, 4000);
      return;
    }
    try { dispatch('sh-toast', { message: String(message), type: type || 'info' }); } catch (e) {}
  }
  function applyUser(user) {
    if (!user) return;
    setState('currentUser', user);
    var nameEl = $('navbar-user-name');
    var roleEl = $('navbar-user-role');
    if (nameEl) nameEl.textContent = user.name || user.email || '';
    if (roleEl) roleEl.textContent = user.role ? ' (' + user.role + ')' : '';
    var nav = document.querySelector('sh-navbar');
    if (nav) {
      if (user.name || user.email) nav.setAttribute('user-name', user.name || user.email);
      if (user.role) nav.setAttribute('user-role', user.role);
    }
    var adminSection = $('admin-create-section');
    if (adminSection) { if (isAdmin(user)) show(adminSection); else hide(adminSection); }
    document.querySelectorAll('.project-members-btn').forEach(function (b) { if (isAdmin(user)) show(b); else hide(b); });
  }
  function memberCount(p) {
    if (Array.isArray(p.members)) return p.members.length;
    if (Array.isArray(p.member_ids)) return p.member_ids.length;
    if (Array.isArray(p.memberIds)) return p.memberIds.length;
    if (Array.isArray(p.user_ids)) return p.user_ids.length;
    if (typeof p.member_count === 'number') return p.member_count;
    if (typeof p.members_count === 'number') return p.members_count;
    return null;
  }
  function memberIdsOf(p) {
    var raw = [];
    if (Array.isArray(p.members)) raw = p.members;
    else if (Array.isArray(p.member_ids)) raw = p.member_ids;
    else if (Array.isArray(p.memberIds)) raw = p.memberIds;
    else if (Array.isArray(p.user_ids)) raw = p.user_ids;
    return raw;
  }
  function setProjectsState(state) {
    var loading = $('projects-loading'), err = $('projects-error'), empty = $('projects-empty'), grid = $('projects-grid');
    if (state === 'loading') { show(loading); hide(err); hide(empty); hide(grid); }
    else if (state === 'error') { hide(loading); show(err); hide(empty); hide(grid); }
    else if (state === 'empty') { hide(loading); hide(err); show(empty); hide(grid); }
    else if (state === 'ready') { hide(loading); hide(err); hide(empty); show(grid); }
  }
  function renderProjects(items) {
    cachedProjects = Array.isArray(items) ? items : [];
    var grid = $('projects-grid');
    var user = getCurrentUser();
    var admin = isAdmin(user);
    setText('projects-count', cachedProjects.length + (cachedProjects.length === 1 ? ' project' : ' projects'));
    try { var badge = document.querySelector('sh-badge'); if (badge) badge.textContent = String(cachedProjects.length); } catch (e) {}
    if (!grid) return;
    while (grid.firstChild) grid.removeChild(grid.firstChild);
    if (!cachedProjects.length) { setProjectsState('empty'); return; }
    setProjectsState('ready');
    var template = $('project-card-template');
    cachedProjects.forEach(function (p) {
      var card;
      if (template && template.content) {
        card = template.content.cloneNode(true).querySelector('.project-card') || template.content.cloneNode(true);
        // cloneNode(true) on fragment returns fragment; handle below if needed
        if (card && card.nodeType === 11) {
          var frag = card;
          card = frag.querySelector('.project-card');
          if (!card) return;
        }
      } else {
        card = document.createElement('article');
        card.className = 'project-card';
        var h = document.createElement('h2'); h.className = 'project-name'; card.appendChild(h);
        var c = document.createElement('p'); c.className = 'project-created'; card.appendChild(c);
        var m = document.createElement('p'); m.className = 'project-member-count'; card.appendChild(m);
        var a = document.createElement('div'); a.className = 'project-actions'; card.appendChild(a);
        var ob = document.createElement('button'); ob.type = 'button'; ob.className = 'project-open-btn'; ob.textContent = 'Open Tasks'; a.appendChild(ob);
        var mb = document.createElement('button'); mb.type = 'button'; mb.className = 'project-members-btn'; mb.textContent = 'Manage Members'; a.appendChild(mb);
      }
      if (!card || !card.setAttribute) return;
      card.setAttribute('data-project-id', String(p.id));
      var nameEl = card.querySelector('.project-name');
      if (nameEl) nameEl.textContent = p.name || '';
      var createdEl = card.querySelector('.project-created');
      if (createdEl) {
        var created = p.created_at || p.createdAt || '';
        createdEl.textContent = created ? String(created) : '';
        if (!created) hide(createdEl); else show(createdEl);
      }
      var countEl = card.querySelector('.project-member-count');
      var cnt = memberCount(p);
      if (countEl) {
        if (cnt !== null) { countEl.textContent = cnt + (cnt === 1 ? ' member' : ' members'); show(countEl); }
        else hide(countEl);
      }
      var openBtn = card.querySelector('.project-open-btn');
      if (openBtn) {
        openBtn.addEventListener('click', function () {
          var id = p.id;
          setState('selectedProjectId', id);
          dispatch('project-selected', { projectId: id, id: id });
          navigate('../project/project.html?id=' + encodeURIComponent(id));
        });
      }
      var membersBtn = card.querySelector('.project-members-btn');
      if (membersBtn) {
        if (admin) show(membersBtn); else hide(membersBtn);
        membersBtn.addEventListener('click', function () { openMembersModal(p); });
      }
      grid.appendChild(card);
    });
  }
  function findProject(id) {
    for (var i = 0; i < cachedProjects.length; i++) { if (String(cachedProjects[i].id) === String(id)) return cachedProjects[i]; }
    return null;
  }
  function renderMembersList(project) {
    var list = $('members-list');
    if (!list) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    var raw = project ? memberIdsOf(project) : [];
    if (!raw.length) {
      var li = document.createElement('li');
      var span = document.createElement('span'); span.textContent = 'No members yet'; li.appendChild(span); list.appendChild(li); return;
    }
    raw.forEach(function (entry) {
      var uid, label;
      if (entry && typeof entry === 'object') {
        uid = entry.id != null ? entry.id : (entry.user_id != null ? entry.user_id : entry.userId);
        label = entry.name || entry.email || String(uid);
        if (entry.email && entry.name) label = entry.name + ' (' + entry.email + ')';
      } else { uid = entry; label = String(entry); }
      // enrich from cachedUsers if available
      for (var i = 0; i < cachedUsers.length; i++) { if (String(cachedUsers[i].id) === String(uid)) { label = cachedUsers[i].name || cachedUsers[i].email || label; if (cachedUsers[i].email && cachedUsers[i].name) label = cachedUsers[i].name + ' (' + cachedUsers[i].email + ')'; break; } }
      var li2 = document.createElement('li');
      var s = document.createElement('span'); s.textContent = label; li2.appendChild(s);
      var btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'member-remove-btn'; btn.textContent = 'Remove';
      btn.setAttribute('data-user-id', String(uid));
      btn.addEventListener('click', function () {
        var pid = parseInt(currentMembersProjectId, 10);
        var userId = parseInt(btn.getAttribute('data-user-id'), 10);
        dispatch('projects:remove-member-requested', { projectId: pid, userId: userId });
      });
      li2.appendChild(btn);
      list.appendChild(li2);
    });
  }
  function openMembersModal(project) {
    currentMembersProjectId = project.id;
    var input = $('members-project-id'); if (input) input.value = String(project.id);
    var modal = $('members-modal');
    if (modal) {
      try { modal.hidden = false; } catch (e) {}
      try { modal.removeAttribute('hidden'); } catch (e) {}
      try { modal.setAttribute('open', ''); } catch (e) {}
      try { if ('open' in modal) modal.open = true; } catch (e) {}
    }
    hide($('members-error')); setText('members-error', '');
    show($('members-loading'));
    renderMembersList(project);
    dispatch('users:load-requested', {});
  }
  function closeMembersModal() { var m = $('members-modal'); if (!m) return; try { hide(m); } catch (e) {} try { m.removeAttribute('open'); } catch (e) {} try { if ('open' in m) m.open = false; } catch (e) {} }
  function reloadProjects() { setProjectsState('loading'); dispatch('auth:me-requested', {}); dispatch('projects:load-requested', {}); }
  function on(name, handler) {
    document.addEventListener(name, function (ev) { handler(ev && ev.detail ? ev.detail : {}, ev); });
    try { if (window.tk && typeof window.tk.on === 'function') window.tk.on(name, handler); } catch (e) {}
    try { if (typeof tk !== 'undefined' && tk && typeof tk.on === 'function' && !(window.tk && window.tk.on)) tk.on(name, handler); } catch (e) {}
  }
  // Auth guard
  function init() {
    try { if (typeof bindDom === 'function') bindDom(); } catch (e) {}
    var user = getCurrentUser();
    if (user) applyUser(user);
    if (!getToken() && !user) { window.location.href = '../auth/auth.html'; return; }
    setProjectsState('loading');
    dispatch('auth:me-requested', {});
    dispatch('projects:load-requested', {});
  }
  on('auth-changed', function (detail) {
    var user = (detail && (detail.user || detail.currentUser)) || getCurrentUser();
    if (user) applyUser(user);
    if (!getToken() && !user) { window.location.href = '../auth/auth.html'; }
  });
  on('sh-logout', function () { setState('token', null); setState('currentUser', null); try { localStorage.removeItem('token'); localStorage.removeItem('tk_token'); } catch (e) {} window.location.href = '../auth/auth.html'; });
  try { if (window.tk && typeof window.tk.onState === 'function') window.tk.onState('currentUser', function (u) { if (u) applyUser(u); }); } catch (e) {}
  on('auth:me-loaded', function (detail) {
    var user = detail && detail.user;
    if (user) { setState('currentUser', user); applyUser(user); }
    dispatch('projects:load-requested', {});
  });
  on('projects:loaded', function (detail) {
    var items = [];
    if (detail) items = detail.items || detail.projects || (Array.isArray(detail) ? detail : []);
    setDisabled('projects-retry', false);
    renderProjects(items);
    if (currentMembersProjectId != null) { var p = findProject(currentMembersProjectId); if (p) renderMembersList(p); }
  });
  function handleProjectsError(detail) {
    var msg = (detail && (detail.message || detail.error)) || 'Failed to load projects';
    setProjectsState('error');
    setText('projects-error-message', msg);
    hide($('projects-loading')); hide($('projects-empty')); hide($('projects-grid')); show($('projects-error'));
    setDisabled('projects-retry', false);
  }
  on('projects:load-error', handleProjectsError);
  on('projects:error', handleProjectsError);
  on('auth:me-error', function (detail) {
    var status = detail && (detail.status || detail.statusCode || detail.code);
    if (status === 401 || status === '401') { setState('token', null); setState('currentUser', null); try { localStorage.removeItem('token'); localStorage.removeItem('tk_token'); } catch (e) {} window.location.href = '../auth/auth.html'; return; }
    handleProjectsError(detail);
  });
  on('users:load-error', function (detail) {
    var msg = (detail && (detail.message || detail.error)) || 'Failed to load users';
    hide($('members-loading'));
    setText('members-error', msg); show($('members-error'));
    setDisabled('add-member-btn', false);
  });
  on('users:loaded', function (detail) {
    hide($('members-loading'));
    var items = (detail && (detail.items || detail.users)) || [];
    cachedUsers = (Array.isArray(items) ? items : []).map(function (u) { return { id: u.id, name: u.name, email: u.email, role: u.role }; });
    var sel = $('member-user-select');
    if (sel) {
      while (sel.firstChild) sel.removeChild(sel.firstChild);
      cachedUsers.forEach(function (u) {
        var opt = document.createElement('option');
        opt.value = String(u.id);
        opt.textContent = (u.name || '') + (u.email ? ' (' + u.email + ')' : '') + (u.role ? ' \u2014 ' + u.role : '');
        if (!u.name && u.email) opt.textContent = u.email + (u.role ? ' \u2014 ' + u.role : '');
        sel.appendChild(opt);
      });
    }
    if (currentMembersProjectId != null) { var p = findProject(currentMembersProjectId); if (p) renderMembersList(p); }
  });
  on('projects:add-member-loaded', function (detail) {
    hide($('members-error')); setText('members-error', '');
    setDisabled('add-member-btn', false);
    toast('Member added');
    dispatch('projects:load-requested', {});
    dispatch('users:load-requested', {});
    if (currentMembersProjectId != null) { var p = findProject(currentMembersProjectId); if (p) renderMembersList(p); }
  });
  on('projects:member-error', function (detail) {
    var msg = (detail && detail.message) || 'Failed to update members';
    setText('members-error', msg); show($('members-error')); toast(msg);
    setDisabled('add-member-btn', false);
  });
  on('projects:remove-member-loaded', function (detail) {
    hide($('members-error')); setText('members-error', '');
    setDisabled('add-member-btn', false);
    toast('Member removed');
    dispatch('projects:load-requested', {});
    dispatch('users:load-requested', {});
    if (currentMembersProjectId != null) { var p = findProject(currentMembersProjectId); if (p) renderMembersList(p); }
  });
  on('projects:create-loaded', function (detail) {
    var input = $('new-project-name'); if (input) input.value = '';
    hide($('create-project-error')); setText('create-project-error', '');
    setDisabled('create-project-submit', false);
    toast('Project created');
    dispatch('projects:load-requested', {});
  });
  on('projects:create-error', function (detail) {
    var msg = (detail && detail.message) || 'Failed to create project';
    setText('create-project-error', msg); show($('create-project-error'));
    setDisabled('create-project-submit', false);
  });
  var lastReloadAt = 0;
  function reloadOnce(ev) { if (ev && ev.preventDefault) { try { ev.preventDefault(); } catch (e) {} } var now = Date.now(); if (now - lastReloadAt < 800) return; lastReloadAt = now; setDisabled('projects-retry', true); reloadProjects(); }
  var domBound = false;
  var lastCreateAt = 0;
  var lastAddAt = 0;
  function doCreate(ev) {
    if (ev && ev.preventDefault) { try { ev.preventDefault(); } catch (e) {} }
    var now = Date.now(); if (now - lastCreateAt < 800) return; lastCreateAt = now;
    var input = $('new-project-name');
    var name = input ? input.value.trim() : '';
    if (!name) { setText('create-project-error', 'Project name is required'); show($('create-project-error')); if (input) { try { input.focus(); } catch (e) {} } return; }
    hide($('create-project-error')); setText('create-project-error', '');
    setDisabled('create-project-submit', true);
    dispatch('projects:create-requested', { name: name });
  }
  function doAddMember(ev) {
    if (ev && ev.preventDefault) { try { ev.preventDefault(); } catch (e) {} }
    var now = Date.now(); if (now - lastAddAt < 800) return; lastAddAt = now;
    var pidRaw = $('members-project-id') ? $('members-project-id').value : currentMembersProjectId;
    var pid = parseInt(pidRaw, 10);
    var sel = $('member-user-select');
    var userId = null, email = null;
    if (sel && sel.value) {
      var parsed = parseInt(sel.value, 10);
      if (!isNaN(parsed)) userId = parsed;
      for (var i = 0; i < cachedUsers.length; i++) { if (String(cachedUsers[i].id) === String(sel.value)) { email = cachedUsers[i].email || null; break; } }
      if (!email && sel.selectedOptions && sel.selectedOptions[0]) email = sel.selectedOptions[0].textContent || null;
    }
    hide($('members-error')); setText('members-error', '');
    setDisabled('add-member-btn', true);
    dispatch('projects:add-member-requested', { projectId: pid, userId: userId, email: email });
  }
  function bindDom() {
    if (domBound) return; domBound = true;
    var retry = $('projects-retry');
    if (retry) {
      retry.addEventListener('click', reloadOnce);
      try { retry.addEventListener('sh-retry', reloadOnce); } catch (e) {}
      try { retry.addEventListener('sh-click', reloadOnce); } catch (e) {}
    }
    var form = $('create-project-form');
    if (form) form.addEventListener('submit', doCreate);
    var createBtn = $('create-project-submit');
    if (createBtn) {
      createBtn.addEventListener('click', doCreate);
      try { createBtn.addEventListener('sh-click', doCreate); } catch (e) {}
    }
    var addBtn = $('add-member-btn');
    if (addBtn) {
      addBtn.addEventListener('click', doAddMember);
      try { addBtn.addEventListener('sh-click', doAddMember); } catch (e) {}
    }
    var modal = $('members-modal');
    if (modal) modal.addEventListener('click', function (ev) { if (ev.target === modal) closeMembersModal(); });
    var closeBtn = $('members-close-btn') || $('close-members-btn') || $('members-modal-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', closeMembersModal);
      try { closeBtn.addEventListener('sh-click', closeMembersModal); } catch (e) {}
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
