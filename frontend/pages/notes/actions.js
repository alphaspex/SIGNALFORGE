(function () {
  'use strict';

  var currentPage = 1;
  var totalPages = 1;
  var selectedId = null;
  var loading = false;
  var searchDebounce = null;
  var lastGlobalSearchQuery = null;
  var lastGlobalSearchAt = 0;

  function byId(id) {
    return document.getElementById(id);
  }

  function listen(name, handler) {
    document.addEventListener(name, function (event) { handler((event && event.detail) || {}); });
  }

  function dispatch(name, detail) {
    document.dispatchEvent(new CustomEvent(name, { detail: detail, bubbles: true, composed: true }));
  }

  function toast(message, type) {
    try {
      dispatch('sh-toast', { message: message, type: type });
    } catch (e) {}
  }

  function isErrorPayload(payload) {
    if (!payload) return false;
    if (payload.error) return true;
    if (typeof payload.status_code === 'number' && payload.status_code >= 400) return true;
    return false;
  }

  function errorMessage(payload, fallback) {
    if (payload && payload.error) return String(payload.error);
    if (payload && typeof payload.status_code === 'number' && payload.status_code >= 400) {
      return fallback || 'Request failed';
    }
    return fallback || 'Request failed';
  }

  function unwrapPayload(d) {
    var payload = d || {};
    if (Array.isArray(payload)) return { items: payload };
    if (payload.items === undefined && payload.notes === undefined && payload.records === undefined && payload.note === undefined) {
      if (payload.data !== undefined && payload.data !== null && typeof payload.data === 'object') payload = Array.isArray(payload.data) ? { items: payload.data } : payload.data;
      else if (payload.result !== undefined && payload.result !== null && typeof payload.result === 'object') payload = Array.isArray(payload.result) ? { items: payload.result } : payload.result;
    }
    if (Array.isArray(payload)) return { items: payload };
    if (payload && payload.items === undefined && payload.notes === undefined && payload.records === undefined && payload.data !== undefined && payload.data !== null && typeof payload.data === 'object') payload = Array.isArray(payload.data) ? { items: payload.data } : payload.data;
    if (payload && payload.items === undefined && payload.notes === undefined && payload.records === undefined && payload.result !== undefined && payload.result !== null && typeof payload.result === 'object') payload = Array.isArray(payload.result) ? { items: payload.result } : payload.result;
    return payload;
  }

  function updatePageInfo() {
    var el = byId('note-page-info');
    if (el) el.textContent = 'Page ' + currentPage + ' of ' + totalPages;
  }

  function setLoading(isLoading) {
    loading = !!isLoading;
    var ids = ['note-save-btn', 'note-delete-btn', 'note-prev', 'note-next', 'note-retry'];
    for (var i = 0; i < ids.length; i++) {
      var el = byId(ids[i]);
      if (el) el.disabled = loading;
    }
    var prevEl = byId('note-prev');
    var nextEl = byId('note-next');
    if (prevEl) prevEl.disabled = loading || currentPage <= 1;
    if (nextEl) nextEl.disabled = loading || currentPage >= totalPages;
    if (loading) {
      var list = byId('note-list');
      if (list) {
        list.hidden = false;
        while (list.firstChild) list.removeChild(list.firstChild);
        var p = document.createElement('p');
        p.className = 'notes-muted';
        p.textContent = 'Loading...';
        list.appendChild(p);
      }
      var empty = byId('note-list-empty');
      if (empty) empty.hidden = true;
      var err = byId('note-list-error');
      if (err) err.hidden = true;
    }
    updatePageInfo();
  }

  function showError(message) {
    var err = byId('note-list-error');
    var errText = byId('note-list-error-text');
    var list = byId('note-list');
    var empty = byId('note-list-empty');
    if (errText) errText.textContent = message || 'Failed to load notes';
    if (err) err.hidden = false;
    if (list) list.hidden = true;
    if (empty) empty.hidden = true;
    updatePageInfo();
  }

  function hideError() {
    var err = byId('note-list-error');
    if (err) err.hidden = true;
    var list = byId('note-list');
    if (list) list.hidden = false;
  }

  function clearEditor() {
    selectedId = null;
    var title = byId('note-title-input');
    var body = byId('note-body-input');
    var tags = byId('note-tags-input');
    var pinned = byId('note-pinned-input');
    var confirm = byId('note-delete-confirm');
    if (title) title.value = '';
    if (body) body.value = '';
    if (tags) tags.value = '';
    if (pinned) pinned.checked = false;
    if (confirm) confirm.hidden = true;
  }

  function parseTags(value) {
    if (!value) return [];
    return String(value).split(',').map(function (t) { return t.trim(); }).filter(function (t) { return t.length > 0; });
  }

  function loadList() {
    var payload = {};
    var searchEl = byId('note-search');
    var tagEl = byId('note-tag-filter');
    var pinnedEl = byId('note-pinned-filter');
    var q = searchEl ? String(searchEl.value || '').trim() : '';
    var tag = tagEl ? String(tagEl.value || '').trim() : '';
    if (q) payload.q = q;
    if (tag) payload.tag = tag;
    if (pinnedEl) {
      var pv = pinnedEl.value;
      if (pv !== undefined && pv !== null && pv !== '' && pv !== 'all') {
        if (pv === 'true' || pv === true) payload.pinned = true;
        else if (pv === 'false' || pv === false) payload.pinned = false;
      }
    }
    var parsedPage = parseInt(currentPage, 10);
    payload.page = (!isNaN(parsedPage) && parsedPage >= 1) ? parsedPage : 1;
    setLoading(true);
    try {
      dispatch('note_list_ops.list_notes', payload);
    } catch (e) {}
  }

  function renderList(items) {
    var list = byId('note-list');
    var empty = byId('note-list-empty');
    if (!list) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    var sorted = (items || []).map(function (item, idx) { return { item: item, idx: idx }; }).sort(function (a, b) {
      var ap = a.item && a.item.pinned === true ? 1 : 0;
      var bp = b.item && b.item.pinned === true ? 1 : 0;
      if (bp !== ap) return bp - ap;
      return a.idx - b.idx;
    }).map(function (w) { return w.item; });
    if (!sorted.length) {
      list.hidden = false;
      if (empty) empty.hidden = false;
      updatePageInfo();
      return;
    }
    if (empty) empty.hidden = true;
    list.hidden = false;
    sorted.forEach(function (item) {
      if (!item) return;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'note-item';
      btn.setAttribute('role', 'listitem');
      if (item.id !== undefined && item.id !== null) btn.setAttribute('data-id', String(item.id));
      btn.setAttribute('data-pinned', item.pinned ? 'true' : 'false');
      var titleSpan = document.createElement('span');
      titleSpan.textContent = item.title ? String(item.title) : 'Untitled';
      btn.appendChild(titleSpan);
      if (item.pinned) {
        var badge = document.createElement('span');
        badge.className = 'pinned-badge';
        badge.textContent = 'Pinned';
        btn.appendChild(badge);
      }
      var tagsText = '';
      if (Array.isArray(item.tags)) tagsText = item.tags.join(', ');
      else if (item.tags) tagsText = String(item.tags);
      if (tagsText) {
        var tagsEl = document.createElement('span');
        tagsEl.className = 'notes-muted';
        tagsEl.textContent = ' ' + tagsText;
        btn.appendChild(tagsEl);
      }
      if (item.updated_at) {
        var updatedEl = document.createElement('span');
        updatedEl.className = 'notes-muted';
        updatedEl.textContent = ' ' + String(item.updated_at);
        btn.appendChild(updatedEl);
      }
      btn.addEventListener('click', function () {
        if (item.id === undefined || item.id === null) return;
        selectedId = item.id;
        try {
          dispatch('note_detail_ops.get_note', { id: item.id });
        } catch (e) {}
      });
      list.appendChild(btn);
    });
    updatePageInfo();
  }

  function fillEditor(note) {
    if (!note) return;
    if (note.id !== undefined && note.id !== null) selectedId = note.id;
    var title = byId('note-title-input');
    var body = byId('note-body-input');
    var tags = byId('note-tags-input');
    var pinned = byId('note-pinned-input');
    if (title) title.value = note.title ? String(note.title) : '';
    if (body) body.value = note.body ? String(note.body) : '';
    if (tags) {
      if (Array.isArray(note.tags)) tags.value = note.tags.join(', ');
      else if (note.tags) tags.value = String(note.tags);
      else tags.value = '';
    }
    if (pinned) pinned.checked = !!note.pinned;
  }

  function handleSaveResult(payload) {
    payload = unwrapPayload(payload);
    setLoading(false);
    if (isErrorPayload(payload)) {
      var msg = errorMessage(payload, 'Save failed');
      toast(msg, 'error');
      return;
    }
    toast('Note saved successfully', 'success');
    var savedNote = payload && (payload.note || payload.data || payload);
    if (savedNote && savedNote.id !== undefined && savedNote.id !== null) {
      selectedId = savedNote.id;
    }
    loadList();
  }

  function handleGlobalSearch(payload) {
    var q = '';
    if (typeof payload === 'string') q = payload;
    else if (payload && typeof payload.query === 'string') q = payload.query;
    else if (payload && payload.detail && typeof payload.detail.query === 'string') q = payload.detail.query;
    else if (payload && typeof payload.q === 'string') q = payload.q;
    var now = Date.now();
    if (q === lastGlobalSearchQuery && now - lastGlobalSearchAt < 500) return;
    lastGlobalSearchQuery = q;
    lastGlobalSearchAt = now;
    var searchEl = byId('note-search');
    if (searchEl) searchEl.value = q;
    try { if (tk && typeof tk.setState === 'function') tk.setState('global_search_query', q); } catch (e) {}
    currentPage = 1;
    loadList();
  }

  var alreadyRegistered = false;
  try { alreadyRegistered = !!window.__notesListenersRegistered; } catch (e) {}
  if (!alreadyRegistered) {
    try { window.__notesListenersRegistered = true; } catch (e) {}
    listen('notes:list-result', function (payload) {
      var raw = payload || {};
      var rawIsError = !!(raw && raw.error) || (typeof raw.status_code === 'number' && raw.status_code >= 400);
      payload = unwrapPayload(payload);
      if (rawIsError && !isErrorPayload(payload)) {
        payload = payload || {};
        if (raw.error) payload.error = raw.error;
        if (typeof raw.status_code === 'number') payload.status_code = raw.status_code;
      }
      setLoading(false);
      if (isErrorPayload(payload)) {
        showError(errorMessage(payload, 'Failed to load notes'));
        updatePageInfo();
        return;
      }
      hideError();
      var listEl = byId('note-list');
      if (listEl) { listEl.hidden = false; while (listEl.firstChild) listEl.removeChild(listEl.firstChild); }
      if (payload && typeof payload.pages === 'number' && payload.pages >= 1) totalPages = payload.pages;
      else if (payload && typeof payload.pages === 'string' && parseInt(payload.pages, 10) >= 1) totalPages = parseInt(payload.pages, 10);
      else totalPages = 1;
      var parsedPage = parseInt(payload && payload.page, 10);
      if (!isNaN(parsedPage) && parsedPage >= 1) currentPage = parsedPage;
      if (currentPage < 1) currentPage = 1;
      if (currentPage > totalPages) currentPage = totalPages;
      var items = (payload && (payload.items || payload.notes || payload.records)) || [];
      if (!Array.isArray(items)) items = [];
      renderList(items);
      updatePageInfo();
    });
    listen('notes:detail-result', function (payload) {
      payload = unwrapPayload(payload);
      if (isErrorPayload(payload)) {
        toast(errorMessage(payload, 'Failed to load note'), 'error');
        return;
      }
      var detailNote = payload && (payload.note || payload.data || payload);
      if (detailNote && (detailNote.id !== undefined || detailNote.title !== undefined || detailNote.body !== undefined)) fillEditor(detailNote);
    });
    listen('notes:create-result', function (payload) { handleSaveResult(payload); });
    listen('notes:update-result', function (payload) { handleSaveResult(payload); });
    listen('notes:delete-result', function (payload) {
      payload = unwrapPayload(payload);
      setLoading(false);
      var confirm = byId('note-delete-confirm');
      if (isErrorPayload(payload)) {
        toast(errorMessage(payload, 'Delete failed'), 'error');
        if (confirm) confirm.hidden = true;
        return;
      }
      toast('Note deleted successfully', 'success');
      if (confirm) confirm.hidden = true;
      clearEditor();
      loadList();
    });
    listen('sh-global-search', function (payload) { handleGlobalSearch(payload); });
  }

  function init() {
    var searchEl = byId('note-search');
    var tagEl = byId('note-tag-filter');
    var pinnedEl = byId('note-pinned-filter');
    var retryBtn = byId('note-retry');
    var prevBtn = byId('note-prev');
    var nextBtn = byId('note-next');
    var newBtn = byId('new-note-btn');
    var saveBtn = byId('note-save-btn');
    var deleteBtn = byId('note-delete-btn');
    var confirmBtn = byId('note-delete-confirm-btn');
    var cancelBtn = byId('note-delete-cancel-btn');
    var confirmBox = byId('note-delete-confirm');

    try {
      if (tk && typeof tk.getState === 'function' && searchEl) {
        var existingQuery = tk.getState('global_search_query');
        if (typeof existingQuery === 'string' && existingQuery && !searchEl.value) searchEl.value = existingQuery;
      }
    } catch (e) {}

    if (searchEl) {
      searchEl.addEventListener('input', function () {
        if (searchDebounce) clearTimeout(searchDebounce);
        searchDebounce = setTimeout(function () {
          currentPage = 1;
          loadList();
        }, 300);
      });
    }
    if (tagEl) {
      tagEl.addEventListener('input', function () {
        currentPage = 1;
        loadList();
      });
    }
    if (pinnedEl) {
      pinnedEl.addEventListener('change', function () {
        currentPage = 1;
        loadList();
      });
    }
    if (retryBtn) retryBtn.addEventListener('click', function () { loadList(); });
    if (prevBtn) prevBtn.addEventListener('click', function () {
      if (currentPage > 1) { currentPage -= 1; loadList(); }
    });
    if (nextBtn) nextBtn.addEventListener('click', function () {
      if (currentPage < totalPages) { currentPage += 1; loadList(); }
    });
    if (newBtn) newBtn.addEventListener('click', function () { clearEditor(); });

    if (saveBtn) {
      saveBtn.addEventListener('click', function () {
        var titleEl = byId('note-title-input');
        var bodyEl = byId('note-body-input');
        var tagsEl = byId('note-tags-input');
        var pinnedInput = byId('note-pinned-input');
        var title = titleEl ? String(titleEl.value || '') : '';
        var body = bodyEl ? String(bodyEl.value || '') : '';
        var tags = parseTags(tagsEl ? tagsEl.value : '');
        var pinned = pinnedInput ? !!pinnedInput.checked : false;
        if (!selectedId && !title.trim()) {
          toast('Title is required', 'error');
          return;
        }
        setLoading(true);
        try {
          if (selectedId) {
            dispatch('note_write_ops.update_note', { id: selectedId, title: title, body: body, pinned: pinned, tags: tags });
          } else {
            dispatch('note_write_ops.create_note', { title: title, body: body, pinned: pinned, tags: tags });
          }
        } catch (e) { setLoading(false); }
      });
    }

    if (deleteBtn) {
      deleteBtn.addEventListener('click', function () {
        if (!selectedId) return;
        if (confirmBox) confirmBox.hidden = false;
      });
    }
    if (confirmBtn) {
      confirmBtn.addEventListener('click', function () {
        if (!selectedId) return;
        setLoading(true);
        try {
          dispatch('note_detail_ops.delete_note', { id: selectedId });
        } catch (e) { setLoading(false); }
      });
    }
    if (cancelBtn) {
      cancelBtn.addEventListener('click', function () {
        if (confirmBox) confirmBox.hidden = true;
      });
    }

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && confirmBox && !confirmBox.hidden) {
        confirmBox.hidden = true;
      }
    });


    updatePageInfo();
    loadList();
  }

  init();
})();
