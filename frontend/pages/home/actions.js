(function () {
  function byId(id) {
    return document.getElementById(id);
  }

  function trimmedValue(id) {
    var el = byId(id);
    if (!el || typeof el.value !== 'string') return '';
    return el.value.trim();
  }

  function setButtonState(btn, isLoading) {
    if (!btn) return;
    if (isLoading) {
      btn.setAttribute('loading', 'true');
      btn.setAttribute('disabled', 'true');
      btn.loading = true;
      btn.disabled = true;
    } else {
      btn.setAttribute('loading', 'false');
      btn.setAttribute('disabled', 'false');
      btn.loading = false;
      btn.disabled = false;
    }
  }

  function setToast(type, message) {
    var toast = byId('home-toast');
    if (!toast) return;
    toast.setAttribute('type', type || 'error');
    toast.setAttribute('message', message || 'Request failed');
  }

  function unwrap(payload) {
    if (payload && payload.detail && typeof payload.detail === 'object' && ('message' in payload.detail || 'source' in payload.detail)) {
      return payload.detail;
    }
    return payload || {};
  }

  var createForm = byId('create-form');
  if (createForm) {
    createForm.addEventListener('submit', async function (event) {
      event.preventDefault();
      var createBtn = byId('create-room-btn');
      setButtonState(createBtn, true);
      var payload = {
        title: trimmedValue('create-title'),
        ttl_seconds: parseInt(trimmedValue('create-ttl-seconds'), 10),
        capacity: parseInt(trimmedValue('create-capacity'), 10),
        point_budget: parseInt(trimmedValue('create-point-budget'), 10),
        min_increment: parseInt(trimmedValue('create-min-increment'), 10),
        display_name: trimmedValue('create-display-name')
      };
      try {
        await tk.emit('home-create-room', payload);
      } catch (err) {
        setButtonState(createBtn, false);
      }
    });
  }

  var joinForm = byId('join-form');
  if (joinForm) {
    joinForm.addEventListener('submit', async function (event) {
      event.preventDefault();
      var joinBtn = byId('join-room-btn');
      setButtonState(joinBtn, true);
      var requestedRole = trimmedValue('join-role');
      var payload = {
        join_code: trimmedValue('join-code'),
        display_name: trimmedValue('join-display-name')
      };
      if (requestedRole) {
        payload.requested_role = requestedRole;
      }
      try {
        await tk.emit('home-join-room', payload);
      } catch (err) {
        setButtonState(joinBtn, false);
      }
    });
  }

  tk.listen('home-room-error', function (payload) {
    var data = unwrap(payload);
    var message = data.message || 'Request failed';
    setToast('error', message);
    if (data.source === 'create') {
      setButtonState(byId('create-room-btn'), false);
    } else {
      setButtonState(byId('join-room-btn'), false);
    }
  });

  tk.listen('home-room-success', function (payload) {
    var data = unwrap(payload);
    if (data.source === 'create') {
      setButtonState(byId('create-room-btn'), false);
    } else if (data.source === 'join') {
      setButtonState(byId('join-room-btn'), false);
    } else {
      setButtonState(byId('create-room-btn'), false);
      setButtonState(byId('join-room-btn'), false);
    }
  });

  tk.listen('sh-toast', function (e) {
    var detail = (e && e.detail) || {};
    setToast(detail.type || 'error', detail.message || 'Request failed');
  });

  tk.listen('sh-copy-join-code', function (e) {
    var detail = (e && e.detail) || {};
    if (detail.join_code) {
      setToast('success', 'Join code copied');
    }
  });
})();
