/* Testament: pages/home/actions.js — Todo App home page actions. Created from scratch per PageAgent brief. Wires health check, todo loading/rendering (XSS-safe via textContent/createElement), validated create form with counter, optimistic toggle, delete, retry, toast and live announcements. Uses shared tk state keys todos/todos_loading/todos_error/api_base_url when available. String-route_id fix: resolves bridge via window.TodoBridge||window.tkBridge and calls named methods directly list_todos(), create_todo(titleString), update_todo(id,done), delete_todo(id), health(); fallback only if named method missing calls bridge.request with plain string literals 'list_todos'/'create_todo'/'update_todo'/'delete_todo'/'health' and {params,body} exactly — never passes endpoint/ROUTES/signal/{route_id} objects as first arg. Declared schemas exactly: health GET /health, list_todos GET /api/todos, create_todo POST /api/todos {title:'string'}, update_todo PATCH /api/todos/:id {id:'string',done:'boolean'}, delete_todo DELETE /api/todos/:id {id:'string'} — id is always 'string' (never 'int'), update_todo includes done:'boolean', runtime id from li.getAttribute('data-id') remains string and fallback params use {id:String(id)}. Light-DOM h1: page HTML provides visible native light-DOM <h1>Todo App</h1> sibling of sh-header; this file never accesses shadow DOM. Never touches pages/shared/*, never defines sh-* elements, never redefines --sh-* tokens. */
(function () {
  'use strict';

  function safeGetState(key) {
    try {
      if (typeof tk !== 'undefined' && tk && typeof tk.getState === 'function') return tk.getState(key);
    } catch (e) { /* ignore */ }
    return undefined;
  }
  function safeSetState(key, val) {
    try {
      if (typeof tk !== 'undefined' && tk && typeof tk.setState === 'function') tk.setState(key, val);
    } catch (e) { /* ignore */ }
  }
  function getApiBaseUrl() {
    try {
      if (typeof tk !== 'undefined' && tk && typeof tk.getApiBaseUrl === 'function') return tk.getApiBaseUrl();
    } catch (e) { /* ignore */ }
    var v = safeGetState('api_base_url');
    return typeof v === 'string' ? v : '';
  }
  function $(id) { return document.getElementById(id); }

  function getBridge() {
    try {
      return window.TodoBridge || window.tkBridge || null;
    } catch (e) { return null; }
  }

  async function callBridge(name, id, body) {
    var bridge = getBridge();
    if (bridge) {
      if (name === 'health' && typeof bridge.health === 'function') return await bridge.health();
      if (name === 'list_todos' && typeof bridge.list_todos === 'function') return await bridge.list_todos();
      if (name === 'create_todo' && typeof bridge.create_todo === 'function') return await bridge.create_todo(body && body.title);
      if (name === 'update_todo' && typeof bridge.update_todo === 'function') return await bridge.update_todo(id, body && body.done);
      if (name === 'delete_todo' && typeof bridge.delete_todo === 'function') return await bridge.delete_todo(id);
      if (typeof bridge.request === 'function') {
        if (name === 'list_todos') return await bridge.request('list_todos', { params: {}, body: null });
        if (name === 'health') return await bridge.request('health', { params: {}, body: null });
        if (name === 'create_todo') return await bridge.request('create_todo', { params: {}, body: { title: body && body.title } });
        if (name === 'update_todo') return await bridge.request('update_todo', { params: { id: String(id) }, body: { done: body && body.done } });
        if (name === 'delete_todo') return await bridge.request('delete_todo', { params: { id: String(id) }, body: null });
      }
    }
    throw new Error('Todo bridge is unavailable.');
  }

  function showToast(message, isError) {
    var toast = $('app-toast');
    if (!toast) return;
    try { toast.setAttribute('message', message); } catch (e) { /* ignore */ }
    try { toast.setAttribute('type', isError ? 'error' : 'success'); } catch (e) { /* ignore */ }
    try {
      if (typeof toast.showToast === 'function') { toast.showToast(message); return; }
    } catch (e) { /* fall through */ }
    toast.textContent = message;
    if (isError) toast.setAttribute('data-error', 'true'); else toast.removeAttribute('data-error');
  }

  function announce(todos) {
    var live = $('todos-live');
    if (!live) return;
    var list = Array.isArray(todos) ? todos : [];
    var done = list.filter(function (t) { return t && t.done; }).length;
    var total = list.length;
    var todoWord = total === 1 ? 'todo' : 'todos';
    live.textContent = total + ' ' + todoWord + ', ' + done + ' done';
  }

  function setHidden(id, hidden) {
    var el = $(id);
    if (el) el.hidden = !!hidden;
  }

  function formatDate(value) {
    var d = new Date(value);
    if (isNaN(d.getTime())) return String(value);
    try { return d.toLocaleString(); } catch (e) { return d.toISOString(); }
  }

  function renderTodos() {
    var listEl = $('todo-list');
    if (!listEl) return;
    var todos = safeGetState('todos');
    if (!Array.isArray(todos)) todos = [];
    while (listEl.firstChild) listEl.removeChild(listEl.firstChild);
    todos.forEach(function (todo) {
      if (!todo) return;
      var title = todo.title === undefined || todo.title === null ? '' : String(todo.title);
      var id = todo.id === undefined || todo.id === null ? '' : String(todo.id);
      var done = !!todo.done;
      var li = document.createElement('li');
      li.className = done ? 'todo-item is-done' : 'todo-item';
      li.setAttribute('data-id', id);

      var checkbox = document.createElement('input');
      checkbox.className = 'todo-toggle';
      checkbox.type = 'checkbox';
      checkbox.id = 'todo-toggle-' + id;
      checkbox.checked = done;
      checkbox.setAttribute('aria-label', done ? 'Mark "' + title + '" as not done' : 'Mark "' + title + '" as done');

      var label = document.createElement('label');
      label.htmlFor = checkbox.id;
      var span = document.createElement('span');
      span.className = 'todo-title';
      span.textContent = title;
      label.appendChild(span);

      li.appendChild(checkbox);
      li.appendChild(label);

      if (todo.created_at) {
        var time = document.createElement('time');
        time.className = 'todo-created';
        time.textContent = formatDate(todo.created_at);
        time.setAttribute('dateTime', String(todo.created_at));
        li.appendChild(time);
      }

      var del = document.createElement('button');
      del.className = 'todo-delete';
      del.type = 'button';
      del.setAttribute('aria-label', 'Delete "' + title + '"');
      del.textContent = 'Delete';
      li.appendChild(del);

      listEl.appendChild(li);
    });
    var loading = safeGetState('todos_loading');
    var error = safeGetState('todos_error');
    if (todos.length === 0 && !loading && !error) {
      setHidden('todos-empty', false);
      setHidden('todo-list', true);
    } else if (todos.length > 0) {
      setHidden('todos-empty', true);
      setHidden('todo-list', false);
    }
    announce(todos);
  }

  async function checkHealth() {
    var el = $('health-status');
    if (el) el.textContent = 'Checking\u2026';
    try {
      await callBridge('health');
      if (el) el.textContent = 'Connected';
    } catch (e) {
      if (el) el.textContent = 'Offline';
    }
  }

  async function loadTodos() {
    safeSetState('todos_loading', true);
    safeSetState('todos_error', null);
    setHidden('todos-loading', false);
    setHidden('todo-list', true);
    setHidden('todos-empty', true);
    setHidden('todos-error', true);
    try {
      var data = await callBridge('list_todos');
      var raw = [];
      if (Array.isArray(data)) raw = data;
      else if (data && Array.isArray(data.todos)) raw = data.todos;
      else if (data && Array.isArray(data.data)) raw = data.data;
      else if (data && data.data && Array.isArray(data.data.todos)) raw = data.data.todos;
      var sorted = raw.slice().sort(function (a, b) {
        var ta = a && a.created_at ? new Date(a.created_at).getTime() : 0;
        var tb = b && b.created_at ? new Date(b.created_at).getTime() : 0;
        if (isNaN(ta)) ta = 0;
        if (isNaN(tb)) tb = 0;
        if (tb !== ta) return tb - ta;
        var ia = a && a.id !== undefined && a.id !== null ? Number(a.id) : 0;
        var ib = b && b.id !== undefined && b.id !== null ? Number(b.id) : 0;
        if (isNaN(ia)) ia = 0;
        if (isNaN(ib)) ib = 0;
        return ib - ia;
      });
      safeSetState('todos', sorted);
      renderTodos();
    } catch (err) {
      var message = err && err.message ? String(err.message) : 'Could not load todos. Please try again.';
      safeSetState('todos_error', message);
      var errBox = $('todos-error');
      if (errBox) {
        var p = errBox.querySelector('p');
        if (p) p.textContent = message;
        var shErr = errBox.querySelector('sh-error-state');
        if (shErr) {
          try { shErr.setAttribute('message', message); } catch (e) { /* ignore */ }
          try { shErr.setAttribute('fallback', message); } catch (e) { /* ignore */ }
        }
      }
      setHidden('todos-error', false);
      setHidden('todo-list', true);
      setHidden('todos-empty', true);
    } finally {
      safeSetState('todos_loading', false);
      setHidden('todos-loading', true);
      if (!safeGetState('todos_error')) {
        var current = safeGetState('todos');
        if (Array.isArray(current) && current.length > 0) { setHidden('todo-list', false); setHidden('todos-empty', true); }
        else if (Array.isArray(current)) { setHidden('todos-empty', false); }
      }
    }
  }

  function showTitleError(message) {
    var err = $('todo-title-error');
    var input = $('todo-title-input');
    if (err) { err.textContent = message; err.hidden = false; }
    if (input) { input.setAttribute('aria-invalid', 'true'); input.focus(); }
  }
  function clearTitleError() {
    var err = $('todo-title-error');
    var input = $('todo-title-input');
    if (err) { err.textContent = ''; err.hidden = true; }
    if (input) input.removeAttribute('aria-invalid');
  }
  function updateCounter(rawLength) {
    var counter = $('todo-title-count');
    if (counter) counter.textContent = Math.min(rawLength, 100) + ' / 100';
  }
  function setFormBusy(busy) {
    var form = $('todo-form');
    var input = $('todo-title-input');
    var btn = $('add-todo-btn');
    if (form) { if (busy) form.setAttribute('aria-busy', 'true'); else form.removeAttribute('aria-busy'); }
    if (input) input.disabled = !!busy;
    if (btn) btn.disabled = !!busy;
  }
  function focusInput() { var i = $('todo-title-input'); if (i) i.focus(); }

  function init() {
    var form = $('todo-form');
    var input = $('todo-title-input');
    var listEl = $('todo-list');
    var errBox = $('todos-error');

    if (input) {
      input.addEventListener('input', function () {
        updateCounter(input.value.length);
        if (input.value.trim().length >= 1 && input.value.trim().length <= 100) clearTitleError();
        else if (input.value.length === 0) clearTitleError();
      });
      input.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') clearTitleError();
      });
    }

    if (form) {
      form.addEventListener('submit', async function (e) {
        e.preventDefault();
        if (!input) return;
        var raw = input.value || '';
        var trimmed = raw.trim();
        if (trimmed.length === 0) { showTitleError('Title is required.'); return; }
        if (trimmed.length > 100) { showTitleError('Title must be 100 characters or fewer.'); return; }
        clearTitleError();
        setFormBusy(true);
        try {
          await callBridge('create_todo', null, { title: trimmed });
          input.value = '';
          updateCounter(0);
          await loadTodos();
          showToast('Todo added', false);
          focusInput();
        } catch (err) {
          var message = err && err.message ? String(err.message) : 'Could not add todo. Please try again.';
          showTitleError(message);
          showToast(message, true);
        } finally {
          setFormBusy(false);
        }
      });
    }

    if (listEl) {
      listEl.addEventListener('change', async function (e) {
        var target = e.target;
        if (!target || !target.classList || !target.classList.contains('todo-toggle')) return;
        var li = target.closest ? target.closest('.todo-item') : null;
        var id = li ? li.getAttribute('data-id') : '';
        var done = !!target.checked;
        if (li) li.classList.toggle('is-done', done);
        try {
          await callBridge('update_todo', id, { done: done });
          await loadTodos();
        } catch (err) {
          target.checked = !done;
          if (li) li.classList.toggle('is-done', !done);
          var message = err && err.message ? String(err.message) : 'Could not update todo. Please try again.';
          showToast(message, true);
          await loadTodos();
        }
      });
      listEl.addEventListener('click', async function (e) {
        var target = e.target;
        if (!target || !target.classList || !target.classList.contains('todo-delete')) return;
        var li = target.closest ? target.closest('.todo-item') : null;
        var id = li ? li.getAttribute('data-id') : '';
        if (li) {
          var controls = li.querySelectorAll('input,button');
          controls.forEach(function (c) { c.disabled = true; });
        }
        try {
          await callBridge('delete_todo', id, {});
          await loadTodos();
          showToast('Todo deleted', false);
          focusInput();
        } catch (err) {
          var message = err && err.message ? String(err.message) : 'Could not delete todo. Please try again.';
          showToast(message, true);
          await loadTodos();
        }
      });
    }

    if (errBox) {
      errBox.addEventListener('retry', function () { loadTodos(); });
      errBox.addEventListener('click', function (e) {
        var t = e.target;
        if (t && (t.classList.contains('retry-btn') || t.tagName === 'BUTTON')) loadTodos();
      });
      var shErr = errBox.querySelector('sh-error-state');
      if (shErr) {
        shErr.addEventListener('retry', function () { loadTodos(); });
      }
    }

    try {
      if (typeof tk !== 'undefined' && tk && typeof tk.on === 'function') {
        tk.on('todos_changed', function () { loadTodos(); });
        tk.on('retry', function () { loadTodos(); });
      }
    } catch (e) { /* ignore */ }

    checkHealth();
    loadTodos();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
