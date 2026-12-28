(function () {
  'use strict';

  function hasTk() {
    return typeof tk !== 'undefined' && tk;
  }

  try {
    if (hasTk() && typeof tk.registerEndpoint === 'function') {
      tk.registerEndpoint('artifact_list_ops.list_artifacts', '/api/artifacts', { q: 'string?', media_type: 'string?', task_id: 'int?', page: 'int?' }, 'artifact_list_ops.list_artifacts', { method: 'GET', schema: { q: 'string?', media_type: 'string?', task_id: 'int?', page: 'int?' }, inputs: { q: 'string?', media_type: 'string?', task_id: 'int?', page: 'int?' } });
      tk.registerEndpoint('artifact_create_ops.create_artifact', '/api/artifacts', { name: 'string', text_content: 'string', media_type: 'string?', task_id: 'int?' }, 'artifact_create_ops.create_artifact', { method: 'POST', schema: { name: 'string', text_content: 'string', media_type: 'string?', task_id: 'int?' }, inputs: { name: 'string', text_content: 'string', media_type: 'string?', task_id: 'int?' } });
      tk.registerEndpoint('artifact_detail_ops.get_artifact', '/api/artifacts/{id}', { id: 'int' }, 'artifact_detail_ops.get_artifact', { method: 'GET', schema: { id: 'int' }, inputs: { id: 'int' } });
      tk.registerEndpoint('artifact_detail_ops.delete_artifact', '/api/artifacts/{id}', { id: 'int' }, 'artifact_detail_ops.delete_artifact', { method: 'DELETE', schema: { id: 'int' }, inputs: { id: 'int' } });
    }
    if (hasTk() && typeof tk.registerRoute === 'function') {
      tk.registerRoute('artifact_list_ops.list_artifacts', 'artifact_list_ops.list_artifacts_result');
      tk.registerRoute('artifact_create_ops.create_artifact', 'artifact_create_ops.create_artifact_result');
      tk.registerRoute('artifact_detail_ops.get_artifact', 'artifact_detail_ops.get_artifact_result');
      tk.registerRoute('artifact_detail_ops.delete_artifact', 'artifact_detail_ops.delete_artifact_result');
    }
  } catch (e) {}

  async function parseJsonSafe(response) {
    try {
      var body = await response.json();
      return body && typeof body === 'object' ? body : {};
    } catch (e) {
      return {};
    }
  }

  function deriveStatus(body, response) {
    if (body && typeof body.status_code !== 'undefined' && body.status_code !== null) return body.status_code;
    if (response && typeof response.status !== 'undefined') return response.status;
    return 500;
  }

  function errorMessage(err, body, response) {
    if (body && body.error) return String(body.error);
    if (err && err.message) return String(err.message);
    if (response && response.statusText) return String(response.statusText);
    return 'Request failed';
  }

  function isPresent(value) {
    return value !== undefined && value !== null && value !== '';
  }

  var guard = window.__artifactsBridgeRegistered = window.__artifactsBridgeRegistered || {};

  if (!guard['artifact_list_ops.list_artifacts']) {
    guard['artifact_list_ops.list_artifacts'] = true;
    document.addEventListener('artifact_list_ops.list_artifacts', async function (event) {
      var p = (event && event.detail) || {};
      try {
        var params = new URLSearchParams();
        if (isPresent(p.q)) params.set('q', String(p.q));
        if (isPresent(p.media_type)) params.set('media_type', String(p.media_type));
        if (isPresent(p.task_id)) params.set('task_id', String(p.task_id));
        if (isPresent(p.page)) params.set('page', String(p.page));
        var qs = params.toString();
        var url = '/api/artifacts' + (qs ? '?' + qs : '');
        var response = await fetch(url, { method: 'GET', credentials: 'same-origin' });
        var body = await parseJsonSafe(response);
        var statusCode = deriveStatus(body, response);
        if (!response.ok && !Array.isArray(body.items)) {
          document.dispatchEvent(new CustomEvent('artifact_list_ops.list_artifacts_result', { detail: {
            items: [],
            page: p.page || 1,
            page_size: 0,
            pages: 0,
            total: 0,
            status_code: statusCode || 500,
            error: errorMessage(null, body, response)
          }, bubbles: true, composed: true }));
          return;
        }
        var result = Object.assign({}, body, { status_code: statusCode });
        document.dispatchEvent(new CustomEvent('artifact_list_ops.list_artifacts_result', { detail: result, bubbles: true, composed: true }));
      } catch (err) {
        document.dispatchEvent(new CustomEvent('artifact_list_ops.list_artifacts_result', { detail: {
          items: [],
          page: p.page || 1,
          page_size: 0,
          pages: 0,
          total: 0,
          status_code: 500,
          error: errorMessage(err, null, null)
        }, bubbles: true, composed: true }));
      }
    });
  }

  if (!guard['artifact_create_ops.create_artifact']) {
    guard['artifact_create_ops.create_artifact'] = true;
    document.addEventListener('artifact_create_ops.create_artifact', async function (event) {
      var p = (event && event.detail) || {};
      try {
        var requestBody = { name: p.name, text_content: p.text_content };
        if (typeof p.media_type !== 'undefined') requestBody.media_type = p.media_type;
        if (typeof p.task_id !== 'undefined') requestBody.task_id = p.task_id;
        var response = await fetch('/api/artifacts', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'same-origin',
          body: JSON.stringify(requestBody)
        });
        var body = await parseJsonSafe(response);
        var statusCode = deriveStatus(body, response);
        var result = Object.assign({}, body, { status_code: statusCode });
        if (!response.ok && !result.error) result.error = errorMessage(null, body, response);
        document.dispatchEvent(new CustomEvent('artifact_create_ops.create_artifact_result', { detail: result, bubbles: true, composed: true }));
      } catch (err) {
        document.dispatchEvent(new CustomEvent('artifact_create_ops.create_artifact_result', { detail: {
          status_code: 500,
          error: errorMessage(err, null, null)
        }, bubbles: true, composed: true }));
      }
    });
  }

  if (!guard['artifact_detail_ops.get_artifact']) {
    guard['artifact_detail_ops.get_artifact'] = true;
    document.addEventListener('artifact_detail_ops.get_artifact', async function (event) {
      var p = (event && event.detail) || {};
      try {
        var url = '/api/artifacts/' + encodeURIComponent(p.id);
        var response = await fetch(url, { method: 'GET', credentials: 'same-origin' });
        var body = await parseJsonSafe(response);
        var statusCode = deriveStatus(body, response);
        var result = Object.assign({}, body, { status_code: statusCode });
        if (!response.ok && !result.error) result.error = errorMessage(null, body, response);
        document.dispatchEvent(new CustomEvent('artifact_detail_ops.get_artifact_result', { detail: result, bubbles: true, composed: true }));
      } catch (err) {
        document.dispatchEvent(new CustomEvent('artifact_detail_ops.get_artifact_result', { detail: {
          status_code: 500,
          error: errorMessage(err, null, null)
        }, bubbles: true, composed: true }));
      }
    });
  }

  if (!guard['artifact_detail_ops.delete_artifact']) {
    guard['artifact_detail_ops.delete_artifact'] = true;
    document.addEventListener('artifact_detail_ops.delete_artifact', async function (event) {
      var p = (event && event.detail) || {};
      try {
        var url = '/api/artifacts/' + encodeURIComponent(p.id);
        var response = await fetch(url, { method: 'DELETE', credentials: 'same-origin' });
        var body = await parseJsonSafe(response);
        var statusCode = deriveStatus(body, response);
        var result = Object.assign({}, body, { status_code: statusCode });
        if (!response.ok && !result.error) result.error = errorMessage(null, body, response);
        document.dispatchEvent(new CustomEvent('artifact_detail_ops.delete_artifact_result', { detail: result, bubbles: true, composed: true }));
      } catch (err) {
        document.dispatchEvent(new CustomEvent('artifact_detail_ops.delete_artifact_result', { detail: {
          status_code: 500,
          error: errorMessage(err, null, null)
        }, bubbles: true, composed: true }));
      }
    });
  }
})();
