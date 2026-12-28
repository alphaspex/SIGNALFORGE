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
  var limitsDisplay = $('limits-display');
  var exportBtn = $('export-btn');
  var importFileInput = $('import-file-input');
  var importPreviewBtn = $('import-preview-btn');
  var importPreviewResult = $('import-preview-result');
  var importConfirmBtn = $('import-confirm-btn');
  var importCancelBtn = $('import-cancel-btn');
  var resetSection = $('reset-section');
  var resetConfirmationInput = $('reset-confirmation-input');
  var resetBtn = $('reset-btn');
  var resetConfirmDialog = $('reset-confirm-dialog');
  var resetDialogConfirmBtn = $('reset-dialog-confirm-btn');
  var resetDialogCancelBtn = $('reset-dialog-cancel-btn');
  void limitsDisplay; void resetSection;

  var pendingImportDocument = null;
  var previewValid = false;
  var lastProfileSubmit = { name: '', description: '' };

  function emit(name, payload) {
    if (typeof tk !== 'undefined' && tk && typeof tk.emit === 'function') {
      try {
        var r = tk.emit(name, payload || {});
        if (r && typeof r.catch === 'function') r.catch(function () {});
        return;
      } catch (e) {}
    }
    document.dispatchEvent(new CustomEvent(name, { detail: payload || {}, bubbles: true, composed: true }));
  }

  function listen(name, handler) {
    function wrapped(arg) {
      var payload = {};
      if (arg && typeof arg === 'object' && typeof arg.type === 'string' && 'detail' in arg) {
        payload = arg.detail || {};
      } else if (arg && typeof arg === 'object') {
        payload = arg;
      }
      handler(payload || {});
    }
    if (typeof tk !== 'undefined' && tk && typeof tk.on === 'function') {
      try { tk.on(name, wrapped); return; } catch (e) {}
    }
    document.addEventListener(name, wrapped);
  }

  function toast(message, type) {
    emit('sh-toast', { message: String(message || ''), type: String(type || 'info') });
  }

  function showError(msg) {
    if (!settingsError) return;
    var text = String(msg || 'Something went wrong. Please try again.');
    var span = settingsError.querySelector ? settingsError.querySelector('span') : null;
    if (span) { span.textContent = text; } else { settingsError.textContent = text; }
    settingsError.hidden = false;
    if (settingsRetry) settingsRetry.hidden = false;
  }

  function hideError() {
    if (settingsError) {
      var span = settingsError.querySelector ? settingsError.querySelector('span') : null;
      if (span) { span.textContent = ''; } else { settingsError.textContent = ''; }
      settingsError.hidden = true;
    }
    if (settingsRetry) settingsRetry.hidden = true;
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

  function loadInitial() {
    hideError();
    emit('settings_ops.get_settings', {});
    emit('profile_ops.get_profile', {});
  }

  function formatCountsErrors(obj) {
    var lines = [];
    if (!obj || typeof obj !== 'object') return '';
    if (typeof obj.valid !== 'undefined') lines.push('Valid: ' + String(obj.valid));
    if (obj.counts && typeof obj.counts === 'object') {
      Object.keys(obj.counts).forEach(function (k) { lines.push(k + ': ' + String(obj.counts[k])); });
    }
    if (Array.isArray(obj.errors) && obj.errors.length) {
      lines.push('Errors:');
      obj.errors.forEach(function (err) { lines.push(typeof err === 'string' ? err : JSON.stringify(err)); });
    } else if (typeof obj.errors === 'string' && obj.errors) {
      lines.push('Errors: ' + obj.errors);
    }
    if (typeof obj.message === 'string' && obj.message) lines.push(obj.message);
    if (typeof obj.error === 'string' && obj.error) lines.push('Error: ' + obj.error);
    return lines.join('\n');
  }

  function closeDialog() {
    if (!resetConfirmDialog) return;
    try { if (typeof resetConfirmDialog.close === 'function') resetConfirmDialog.close(); } catch (e) {}
    try { resetConfirmDialog.removeAttribute('open'); } catch (e) {}
  }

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
  } catch (e) {}

  if (importConfirmBtn) importConfirmBtn.disabled = true;

  listen('settings_ops.get_settings:result', function (payload) {
    if (isErrorResult(payload)) { showError(errorMessage(payload)); return; }
    hideError();
    var settings = (payload && payload.settings && typeof payload.settings === 'object') ? payload.settings : payload;
    if (settings && typeof settings === 'object') {
      if (settings.theme) {
        if (themeSelect) themeSelect.value = settings.theme;
        try { tk.setState('theme', settings.theme); } catch (e) {}
      }
      if (settings.density) {
        if (densitySelect) densitySelect.value = settings.density;
        try { tk.setState('density', settings.density); } catch (e) {}
      }
      if (settings.theme || settings.density) applyThemeDensity(settings.theme || '', settings.density || '');
    }
  });

  listen('profile_ops.get_profile:result', function (payload) {
    if (isErrorResult(payload)) { showError(errorMessage(payload)); return; }
    hideError();
    var profile = (payload && payload.profile && typeof payload.profile === 'object') ? payload.profile : payload;
    if (profile && typeof profile === 'object') {
      if (profileNameInput && typeof profile.name === 'string') profileNameInput.value = profile.name;
      if (profileDescriptionInput && typeof profile.description === 'string') profileDescriptionInput.value = profile.description;
      try { tk.setState('agent_profile', profile); } catch (e) {}
    }
  });

  listen('profile_ops.update_profile:result', function (payload) {
    setDisabled(profileSaveBtn, false);
    if (isErrorResult(payload)) {
      var msg = errorMessage(payload);
      showError(msg);
      toast(msg, 'error');
      return;
    }
    hideError();
    var profile = (payload && payload.profile && typeof payload.profile === 'object') ? payload.profile : payload;
    var toStore;
    if (profile && typeof profile === 'object' && (typeof profile.name === 'string' || typeof profile.description === 'string')) {
      toStore = profile;
      if (profileNameInput && typeof profile.name === 'string') profileNameInput.value = profile.name;
      if (profileDescriptionInput && typeof profile.description === 'string') profileDescriptionInput.value = profile.description;
    } else {
      toStore = { name: lastProfileSubmit.name, description: lastProfileSubmit.description };
    }
    try { tk.setState('agent_profile', toStore); } catch (e) {}
    toast('Profile saved.', 'success');
  });

  listen('settings_ops.update_settings:result', function (payload) {
    setDisabled(settingsSaveBtn, false);
    if (isErrorResult(payload)) {
      var msg = errorMessage(payload);
      showError(msg);
      toast(msg, 'error');
      return;
    }
    hideError();
    var settings = (payload && payload.settings && typeof payload.settings === 'object') ? payload.settings : payload;
    var theme = (settings && settings.theme) || (payload && payload.theme) || (themeSelect ? themeSelect.value : '');
    var density = (settings && settings.density) || (payload && payload.density) || (densitySelect ? densitySelect.value : '');
    if (theme && themeSelect) themeSelect.value = theme;
    if (density && densitySelect) densitySelect.value = density;
    if (theme) { try { tk.setState('theme', theme); } catch (e) {} }
    if (density) { try { tk.setState('density', density); } catch (e) {} }
    applyThemeDensity(theme, density);
    toast('Settings saved.', 'success');
    if (theme) emit('sh-theme-change', { theme: theme });
  });

  listen('export_ops.export_all:result', function (payload) {
    setDisabled(exportBtn, false);
    if (isErrorResult(payload)) { toast(errorMessage(payload, 'Export failed.'), 'error'); return; }
    try {
      var doc = (payload && payload.document) || (payload && payload.data) || payload;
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
      toast('Export failed.', 'error');
    }
  });

  listen('import_ops.preview_import:result', function (payload) {
    setDisabled(importPreviewBtn, false);
    if (isErrorResult(payload)) {
      previewValid = false;
      if (importConfirmBtn) importConfirmBtn.disabled = true;
      if (importPreviewResult) importPreviewResult.textContent = formatCountsErrors(payload) || errorMessage(payload);
      toast(errorMessage(payload), 'error');
      return;
    }
    var result = (payload && payload.preview && typeof payload.preview === 'object') ? payload.preview : ((payload && payload.result && typeof payload.result === 'object') ? payload.result : payload);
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

  listen('import_ops.import_document:result', function (payload) {
    if (isErrorResult(payload)) {
      setDisabled(importConfirmBtn, false);
      if (importConfirmBtn) importConfirmBtn.disabled = !(pendingImportDocument && previewValid);
      if (importPreviewResult) importPreviewResult.textContent = formatCountsErrors(payload) || errorMessage(payload);
      toast(errorMessage(payload), 'error');
      return;
    }
    hideError();
    var text = formatCountsErrors(payload);
    if (!text) text = 'Import complete.';
    if (importPreviewResult) importPreviewResult.textContent = text;
    pendingImportDocument = null;
    previewValid = false;
    if (importFileInput) importFileInput.value = '';
    if (importConfirmBtn) importConfirmBtn.disabled = true;
    toast('Import complete.', 'success');
    emit('settings_ops.get_settings', {});
    emit('profile_ops.get_profile', {});
  });

  listen('reset_ops.reset_all:result', function (payload) {
    setDisabled(resetDialogConfirmBtn, false);
    setDisabled(resetBtn, false);
    if (isErrorResult(payload)) { toast(errorMessage(payload, 'Reset failed.'), 'error'); return; }
    hideError();
    closeDialog();
    if (resetConfirmationInput) resetConfirmationInput.value = '';
    toast('Reset complete.', 'success');
    emit('settings_ops.get_settings', {});
    emit('profile_ops.get_profile', {});
  });

  listen('sh-refresh-data', function () { loadInitial(); });

  listen('sh-theme-change', function (payload) {
    var theme = '';
    if (payload && typeof payload === 'object') theme = payload.theme || payload.value || '';
    else if (typeof payload === 'string') theme = payload;
    if (!theme) return;
    if (themeSelect) themeSelect.value = theme;
    try { tk.setState('theme', theme); } catch (e) {}
  });

  if (settingsRetry) settingsRetry.addEventListener('click', function () { hideError(); loadInitial(); });

  if (profileSaveBtn) profileSaveBtn.addEventListener('click', function () {
    var name = profileNameInput ? profileNameInput.value : '';
    var description = profileDescriptionInput ? profileDescriptionInput.value : '';
    lastProfileSubmit = { name: name, description: description };
    setDisabled(profileSaveBtn, true);
    emit('profile_ops.update_profile', { name: name, description: description });
  });

  if (themeSelect) themeSelect.addEventListener('change', function () {
    var theme = themeSelect.value;
    try { tk.setState('theme', theme); } catch (e) {}
    var shell = document.querySelector('sh-app-shell');
    var topbar = document.querySelector('sh-topbar');
    if (shell) shell.setAttribute('theme', theme);
    if (topbar) topbar.setAttribute('theme', theme);
  });
  if (densitySelect) densitySelect.addEventListener('change', function () {
    var density = densitySelect.value;
    try { tk.setState('density', density); } catch (e) {}
    var shell = document.querySelector('sh-app-shell');
    if (shell) shell.setAttribute('density', density);
  });

  if (settingsSaveBtn) settingsSaveBtn.addEventListener('click', function () {
    var theme = themeSelect ? themeSelect.value : '';
    var density = densitySelect ? densitySelect.value : '';
    setDisabled(settingsSaveBtn, true);
    emit('settings_ops.update_settings', { theme: theme, density: density });
  });

  if (exportBtn) exportBtn.addEventListener('click', function () {
    setDisabled(exportBtn, true);
    emit('export_ops.export_all', {});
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
    function handleText(text) {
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
      emit('import_ops.preview_import', { document: parsed });
    }
    if (typeof file.text === 'function') {
      file.text().then(handleText).catch(function () {
        setDisabled(importPreviewBtn, false);
        var m = 'Could not read import file.';
        if (importPreviewResult) importPreviewResult.textContent = m;
        toast(m, 'error');
      });
    } else {
      var reader = new FileReader();
      reader.onload = function () { handleText(typeof reader.result === 'string' ? reader.result : String(reader.result || '')); };
      reader.onerror = function () {
        setDisabled(importPreviewBtn, false);
        var m2 = 'Could not read import file.';
        if (importPreviewResult) importPreviewResult.textContent = m2;
        toast(m2, 'error');
      };
      reader.readAsText(file);
    }
  });

  if (importConfirmBtn) importConfirmBtn.addEventListener('click', function () {
    if (!pendingImportDocument) { toast('Preview a valid import before confirming.', 'error'); return; }
    setDisabled(importConfirmBtn, true);
    emit('import_ops.import_document', { document: pendingImportDocument });
  });

  if (importCancelBtn) importCancelBtn.addEventListener('click', function () {
    pendingImportDocument = null;
    previewValid = false;
    if (importFileInput) importFileInput.value = '';
    if (importPreviewResult) importPreviewResult.textContent = '';
    if (importConfirmBtn) importConfirmBtn.disabled = true;
  });

  if (resetBtn) resetBtn.addEventListener('click', function () {
    var val = resetConfirmationInput ? resetConfirmationInput.value.trim() : '';
    if (!val) { toast('Type RESET to confirm reset.', 'error'); return; }
    if (!resetConfirmDialog) return;
    try {
      if (typeof resetConfirmDialog.showModal === 'function') resetConfirmDialog.showModal();
      else resetConfirmDialog.setAttribute('open', '');
    } catch (e) {
      try { resetConfirmDialog.setAttribute('open', ''); } catch (e2) {}
    }
  });

  if (resetDialogConfirmBtn) resetDialogConfirmBtn.addEventListener('click', function () {
    var val = resetConfirmationInput ? resetConfirmationInput.value : '';
    setDisabled(resetDialogConfirmBtn, true);
    setDisabled(resetBtn, true);
    emit('reset_ops.reset_all', { confirmation: val });
  });

  if (resetDialogCancelBtn) resetDialogCancelBtn.addEventListener('click', function () {
  setTimeout(function () { loadInitial(); }, 0);
    if (resetConfirmationInput) resetConfirmationInput.value = '';
  });

  if (window.__settingsBridgeReady === true) { loadInitial(); } else { window.addEventListener('tk-settings-bridge-ready', function handler(){ window.removeEventListener('tk-settings-bridge-ready', handler); loadInitial(); }, { once: true }); }
})();
