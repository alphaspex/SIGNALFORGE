(function () {
  'use strict';

  function $(id) { return document.getElementById(id); }

  var settingsError = $('settings-error');
  var settingsRetry = $('settings-retry');
  var profileNameInput = $('profile-name-input');
  var profileDescriptionInput = $('profile-description-input');
  var profileSaveBtn = $('profile-save-btn');
  var themeSelect = $('theme-select');
  var densitySelect = $('density-select');
  var settingsSaveBtn = $('settings-save-btn');
  var exportBtn = $('export-btn');
  var importFileInput = $('import-file-input');
  var importPreviewBtn = $('import-preview-btn');
  var importPreviewResult = $('import-preview-result');
  var importConfirmBtn = $('import-confirm-btn');
  var importCancelBtn = $('import-cancel-btn');
  var resetConfirmationInput = $('reset-confirmation-input');
  var resetBtn = $('reset-btn');
  var resetConfirmDialog = $('reset-confirm-dialog');
  var resetDialogConfirmBtn = $('reset-dialog-confirm-btn');
  var resetDialogCancelBtn = $('reset-dialog-cancel-btn');

  var pendingImportDocument = null;
  var previewValid = false;

  function toast(message, type) {
    try { tk.emit('sh-toast', { message: String(message || ''), type: String(type || 'info') }); } catch (e) {}
  }

  function showError(msg) {
    if (!settingsError) return;
    var text = String(msg || 'Something went wrong. Please try again.');
    var span = settingsError.querySelector ? settingsError.querySelector('span') : null;
    if (span) { span.textContent = text; } else { settingsError.textContent = text; }
    settingsError.hidden = false;
  }

  function hideError() {
    if (!settingsError) return;
    settingsError.hidden = true;
  }

  function errorMessage(payload, fallback) {
    if (!payload) return fallback || 'Something went wrong. Please try again.';
    if (typeof payload.error === 'string' && payload.error) return payload.error;
    if (payload.error && typeof payload.error.message === 'string') return payload.error.message;
    if (typeof payload.message === 'string' && payload.message && (payload.status_code >= 400 || payload.error)) return payload.message;
    return fallback || 'Something went wrong. Please try again.';
  }

  function isErrorResult(payload) {
    if (!payload || typeof payload !== 'object') return false;
    if (payload.error) return true;
    if (typeof payload.status_code === 'number' && payload.status_code >= 400) return true;
    if (typeof payload.status === 'number' && payload.status >= 400) return true;
    return false;
  }

  function handleErrorResult(payload) {
    var msg = errorMessage(payload);
    showError(msg);
    toast(msg, 'error');
  }

  function setDisabled(el, disabled) { if (el) el.disabled = !!disabled; }

  function applyThemeDensity(theme, density) {
    var shell = document.querySelector('sh-app-shell');
    var topbar = document.querySelector('sh-topbar');
    if (theme) {
      try { tk.setState('theme', theme); } catch (e) {}
      if (shell) shell.setAttribute('theme', theme);
      if (topbar) topbar.setAttribute('theme', theme);
    }
    if (density) {
      try { tk.setState('density', density); } catch (e) {}
      if (shell) shell.setAttribute('density', density);
    }
  }

  function applySettings(theme, density) {
    if (theme && themeSelect) themeSelect.value = theme;
    if (density && densitySelect) densitySelect.value = density;
    applyThemeDensity(theme || (themeSelect ? themeSelect.value : ''), density || (densitySelect ? densitySelect.value : ''));
  }

  function unwrap(payload, keys) {
    if (!payload || typeof payload !== 'object') return payload;
    for (var i = 0; i < keys.length; i++) {
      if (payload[keys[i]] && typeof payload[keys[i]] === 'object') return payload[keys[i]];
    }
    if (payload.data && typeof payload.data === 'object') return payload.data;
    if (payload.result && typeof payload.result === 'object') return payload.result;
    return payload;
  }

  function loadInitial() {
    hideError();
    try { tk.emit('profile_ops.get_profile', {}); } catch (e) {}
    try { tk.emit('settings_ops.get_settings', {}); } catch (e) {}
  }

  function emitUpdateSettings() {
    var theme = themeSelect ? themeSelect.value : '';
    var density = densitySelect ? densitySelect.value : '';
    applyThemeDensity(theme, density);
    setDisabled(settingsSaveBtn, true);
    try { tk.emit('settings_ops.update_settings', { theme: theme, density: density }); } catch (e) { setDisabled(settingsSaveBtn, false); }
  }

  function formatCountsErrors(obj) {
    var lines = [];
    if (!obj || typeof obj !== 'object') return '';
    if (obj.counts && typeof obj.counts === 'object') {
      Object.keys(obj.counts).forEach(function (k) { lines.push(k + ': ' + String(obj.counts[k])); });
    }
    if (Array.isArray(obj.errors) && obj.errors.length) {
      lines.push('Errors:');
      obj.errors.forEach(function (err) { lines.push(typeof err === 'string' ? err : JSON.stringify(err)); });
    } else if (typeof obj.errors === 'string' && obj.errors) {
      lines.push('Errors: ' + obj.errors);
    }
    if (typeof obj.valid !== 'undefined') lines.push('Valid: ' + String(obj.valid));
    if (typeof obj.message === 'string' && obj.message) lines.push(obj.message);
    return lines.join('\n');
  }

  // Initial state from shared state
  try {
    var initTheme = tk.getState('theme');
    var initDensity = tk.getState('density');
    var initProfile = tk.getState('agent_profile');
    if (initTheme && themeSelect) themeSelect.value = initTheme;
    if (initDensity && densitySelect) densitySelect.value = initDensity;
    if (initProfile && typeof initProfile === 'object') {
      if (profileNameInput && typeof initProfile.name === 'string') profileNameInput.value = initProfile.name;
      if (profileDescriptionInput && typeof initProfile.description === 'string') profileDescriptionInput.value = initProfile.description;
    }
    if (initTheme || initDensity) applyThemeDensity(initTheme, initDensity);
  } catch (e) {}

  if (importConfirmBtn) importConfirmBtn.disabled = true;

  // Listens
  tk.listen('profile_ops.get_profile:result', function (payload) {
    if (isErrorResult(payload)) { handleErrorResult(payload); return; }
    hideError();
    var profile = unwrap(payload, ['profile', 'agent_profile']);
    if (profile && typeof profile === 'object') {
      if (profileNameInput && typeof profile.name === 'string') profileNameInput.value = profile.name;
      if (profileDescriptionInput && typeof profile.description === 'string') profileDescriptionInput.value = profile.description;
      try { tk.setState('agent_profile', profile); } catch (e) {}
    }
  });

  tk.listen('profile_ops.update_profile:result', function (payload) {
    setDisabled(profileSaveBtn, false);
    if (isErrorResult(payload)) { handleErrorResult(payload); return; }
    hideError();
    var profile = unwrap(payload, ['profile', 'agent_profile']);
    if (profile && typeof profile === 'object' && (typeof profile.name === 'string' || typeof profile.description === 'string')) {
      if (profileNameInput && typeof profile.name === 'string') profileNameInput.value = profile.name;
      if (profileDescriptionInput && typeof profile.description === 'string') profileDescriptionInput.value = profile.description;
      try { tk.setState('agent_profile', profile); } catch (e) {}
    } else if (profileNameInput && profileDescriptionInput) {
      try { tk.setState('agent_profile', { name: profileNameInput.value.trim(), description: profileDescriptionInput.value.trim() }); } catch (e) {}
    }
    toast('Profile saved.', 'success');
  });

  tk.listen('settings_ops.get_settings:result', function (payload) {
    if (isErrorResult(payload)) { handleErrorResult(payload); return; }
    hideError();
    var settings = unwrap(payload, ['settings']);
    if (settings && typeof settings === 'object') applySettings(settings.theme, settings.density);
  });

  tk.listen('settings_ops.update_settings:result', function (payload) {
    setDisabled(settingsSaveBtn, false);
    if (isErrorResult(payload)) { handleErrorResult(payload); return; }
    hideError();
    var settings = unwrap(payload, ['settings']);
    if (settings && typeof settings === 'object' && (settings.theme || settings.density)) {
      applySettings(settings.theme, settings.density);
    } else {
      applyThemeDensity(themeSelect ? themeSelect.value : '', densitySelect ? densitySelect.value : '');
    }
    toast('Settings saved.', 'success');
  });

  tk.listen('export_ops.export_all:result', function (payload) {
    setDisabled(exportBtn, false);
    if (isErrorResult(payload)) { handleErrorResult(payload); return; }
    hideError();
    var doc = null;
    if (payload && typeof payload === 'object') {
      if (payload.document) doc = payload.document;
      else if (payload.data) doc = payload.data;
      else if (payload.export) doc = payload.export;
      else if (payload.export_data) doc = payload.export_data;
      else if (payload.result) doc = payload.result;
      else doc = payload;
    }
    try {
      var text = JSON.stringify(doc, null, 2);
      var blob = new Blob([text], { type: 'application/json' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = 'export.json';
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast('Export complete.', 'success');
    } catch (e) {
      showError('Export failed.');
      toast('Export failed.', 'error');
    }
  });

  tk.listen('import_ops.preview_import:result', function (payload) {
    setDisabled(importPreviewBtn, false);
    if (isErrorResult(payload)) {
      handleErrorResult(payload);
      previewValid = false;
      if (importConfirmBtn) importConfirmBtn.disabled = true;
      if (importPreviewResult) importPreviewResult.textContent = errorMessage(payload);
      return;
    }
    hideError();
    var result = unwrap(payload, ['preview', 'result']);
    // valid may be on payload directly
    var valid = false;
    if (payload && typeof payload.valid !== 'undefined') valid = payload.valid === true;
    else if (result && typeof result.valid !== 'undefined') valid = result.valid === true;
    previewValid = valid;
    var text = formatCountsErrors(payload && typeof payload.valid !== 'undefined' ? payload : result);
    if (!text && result && result !== payload) text = formatCountsErrors(result);
    if (!text) text = valid ? 'Import preview valid.' : 'Import preview complete.';
    if (importPreviewResult) importPreviewResult.textContent = text;
    if (importConfirmBtn) importConfirmBtn.disabled = !(valid === true && pendingImportDocument);
  });

  tk.listen('import_ops.import_document:result', function (payload) {
    setDisabled(importCancelBtn, false);
    if (isErrorResult(payload)) {
      handleErrorResult(payload);
      if (importPreviewResult) importPreviewResult.textContent = errorMessage(payload);
      if (importConfirmBtn) importConfirmBtn.disabled = !(pendingImportDocument && previewValid);
      return;
    }
    setDisabled(importConfirmBtn, true);
    hideError();
    var text = formatCountsErrors(payload);
    if (!text) text = 'Import complete.';
    if (importPreviewResult) importPreviewResult.textContent = text;
    pendingImportDocument = null;
    previewValid = false;
    if (importFileInput) importFileInput.value = '';
    if (importConfirmBtn) importConfirmBtn.disabled = true;
    toast('Import complete.', 'success');
  });

  tk.listen('reset_ops.reset_all:result', function (payload) {
    setDisabled(resetBtn, false);
    setDisabled(resetDialogConfirmBtn, false);
    if (isErrorResult(payload)) { handleErrorResult(payload); return; }
    hideError();
    if (resetConfirmationInput) resetConfirmationInput.value = '';
    toast('Reset complete.', 'success');
  });

  tk.listen('sh-refresh-data', function () { loadInitial(); });

  tk.listen('sh-theme-change', function (payload) {
    var theme = '';
    if (payload && typeof payload === 'object') {
      theme = payload.theme || payload.value || (payload.detail && payload.detail.theme) || '';
    } else if (typeof payload === 'string') theme = payload;
    if (!theme) return;
    if (themeSelect) themeSelect.value = theme;
    applyThemeDensity(theme, densitySelect ? densitySelect.value : '');
  });

  // DOM bindings
  if (settingsRetry) settingsRetry.addEventListener('click', function () { hideError(); loadInitial(); });

  if (profileSaveBtn) profileSaveBtn.addEventListener('click', function () {
    var name = profileNameInput ? profileNameInput.value.trim() : '';
    var description = profileDescriptionInput ? profileDescriptionInput.value.trim() : '';
    setDisabled(profileSaveBtn, true);
    try { tk.emit('profile_ops.update_profile', { name: name, description: description }); } catch (e) { setDisabled(profileSaveBtn, false); }
  });

  if (themeSelect) themeSelect.addEventListener('change', function () { emitUpdateSettings(); });
  if (densitySelect) densitySelect.addEventListener('change', function () { emitUpdateSettings(); });
  if (settingsSaveBtn) settingsSaveBtn.addEventListener('click', function () { emitUpdateSettings(); });

  if (exportBtn) exportBtn.addEventListener('click', function () {
    setDisabled(exportBtn, true);
    try { tk.emit('export_ops.export_all', {}); } catch (e) { setDisabled(exportBtn, false); }
  });

  if (importPreviewBtn) importPreviewBtn.addEventListener('click', function () {
    var file = importFileInput && importFileInput.files && importFileInput.files[0] ? importFileInput.files[0] : null;
    if (!file) {
      var msg = 'Please choose a file to import.';
      if (importPreviewResult) importPreviewResult.textContent = msg;
      toast(msg, 'error');
      return;
    }
    setDisabled(importPreviewBtn, true);
    var reader = new FileReader();
    reader.onload = function () {
      var text = '';
      try { text = typeof reader.result === 'string' ? reader.result : String(reader.result || ''); } catch (e) {}
      var parsed;
      try { parsed = JSON.parse(text); } catch (e) {
        setDisabled(importPreviewBtn, false);
        pendingImportDocument = null;
        previewValid = false;
        if (importConfirmBtn) importConfirmBtn.disabled = true;
        var parseMsg = 'Invalid JSON: ' + e.message;
        if (importPreviewResult) importPreviewResult.textContent = parseMsg;
        toast(parseMsg, 'error');
        return;
      }
      pendingImportDocument = parsed;
      previewValid = false;
      if (importConfirmBtn) importConfirmBtn.disabled = true;
      try { tk.emit('import_ops.preview_import', { document: parsed }); } catch (e) { setDisabled(importPreviewBtn, false); }
    };
    reader.onerror = function () {
      setDisabled(importPreviewBtn, false);
      var msg = 'Could not read import file.';
      if (importPreviewResult) importPreviewResult.textContent = msg;
      toast(msg, 'error');
    };
    // Prefer text() when available, fall back to FileReader
    if (typeof file.text === 'function') {
      file.text().then(function (text) {
        var parsed;
        try { parsed = JSON.parse(text); } catch (e) {
          setDisabled(importPreviewBtn, false);
          pendingImportDocument = null;
          previewValid = false;
          if (importConfirmBtn) importConfirmBtn.disabled = true;
          var parseMsg = 'Invalid JSON: ' + e.message;
          if (importPreviewResult) importPreviewResult.textContent = parseMsg;
          toast(parseMsg, 'error');
          return;
        }
        pendingImportDocument = parsed;
        previewValid = false;
        if (importConfirmBtn) importConfirmBtn.disabled = true;
        try { tk.emit('import_ops.preview_import', { document: parsed }); } catch (e) { setDisabled(importPreviewBtn, false); }
      }).catch(function () { reader.readAsText(file); });
    } else {
      reader.readAsText(file);
    }
  });

  if (importConfirmBtn) importConfirmBtn.addEventListener('click', function () {
    if (!pendingImportDocument || !previewValid) {
      toast('Preview a valid import before confirming.', 'error');
      return;
    }
    setDisabled(importConfirmBtn, true);
    try { tk.emit('import_ops.import_document', { document: pendingImportDocument }); } catch (e) { setDisabled(importConfirmBtn, false); }
  });

  if (importCancelBtn) importCancelBtn.addEventListener('click', function () {
    pendingImportDocument = null;
    previewValid = false;
    if (importFileInput) importFileInput.value = '';
    if (importPreviewResult) importPreviewResult.textContent = '';
    if (importConfirmBtn) importConfirmBtn.disabled = true;
  });

  function closeDialog() {
    if (!resetConfirmDialog) return;
    try { if (typeof resetConfirmDialog.close === 'function') resetConfirmDialog.close(); } catch (e) {}
    try { resetConfirmDialog.removeAttribute('open'); } catch (e) {}
  }

  if (resetBtn) resetBtn.addEventListener('click', function () {
    var val = resetConfirmationInput ? resetConfirmationInput.value.trim() : '';
    if (val !== 'RESET') {
      toast('Type RESET to confirm reset.', 'error');
      return;
    }
    if (!resetConfirmDialog) {
      setDisabled(resetBtn, true);
      try { tk.emit('reset_ops.reset_all', { confirmation: val }); } catch (e) { setDisabled(resetBtn, false); }
      return;
    }
    try {
      if (typeof resetConfirmDialog.showModal === 'function') resetConfirmDialog.showModal();
      else resetConfirmDialog.setAttribute('open', '');
    } catch (e) {
      try { resetConfirmDialog.setAttribute('open', ''); } catch (e2) {}
    }
  });

  if (resetDialogConfirmBtn) resetDialogConfirmBtn.addEventListener('click', function () {
    var val = resetConfirmationInput ? resetConfirmationInput.value.trim() : '';
    if (val !== 'RESET') {
      toast('Type RESET to confirm reset.', 'error');
      return;
    }
    setDisabled(resetDialogConfirmBtn, true);
    setDisabled(resetBtn, true);
    closeDialog();
    try { tk.emit('reset_ops.reset_all', { confirmation: val }); } catch (e) { setDisabled(resetDialogConfirmBtn, false); setDisabled(resetBtn, false); }
  });

  if (resetDialogCancelBtn) resetDialogCancelBtn.addEventListener('click', function () { closeDialog(); });

  if (resetConfirmDialog) resetConfirmDialog.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape') closeDialog();
  });
  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape' && resetConfirmDialog && resetConfirmDialog.hasAttribute && resetConfirmDialog.hasAttribute('open')) closeDialog();
  });

  loadInitial();
})();
