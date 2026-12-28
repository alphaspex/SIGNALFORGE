(function () {
  "use strict";

  function qs(payload, keys) {
    var params = new URLSearchParams();
    keys.forEach(function (k) {
      var v = payload ? payload[k] : undefined;
      if (v === undefined || v === null || v === "") return;
      params.set(k, String(v));
    });
    var s = params.toString();
    return s ? "?" + s : "";
  }

  function pick(payload, keys) {
    var body = {};
    keys.forEach(function (k) {
      if (payload && payload[k] !== undefined) body[k] = payload[k];
    });
    return body;
  }

  function emitError(signal, err, statusCode, isList) {
    var payload = {
      error: err && err.message ? String(err.message) : String(err || "Request failed"),
      status_code: typeof statusCode === "number" ? statusCode : 0
    };
    if (isList) payload.items = [];
    document.dispatchEvent(new CustomEvent(signal, { detail: payload, bubbles: true, composed: true }));
  }

  async function request(signal, url, options, isList) {
    try {
      var res = await fetch(url, options || {});
      var data = {};
      try { data = await res.json(); } catch (e) { data = {}; }
      if (!res.ok) {
        var payload = Object.assign({}, data);
        if (!payload.error) payload.error = "Request failed with status " + res.status;
        if (payload.status_code === undefined) payload.status_code = res.status;
        if (isList && !Array.isArray(payload.items)) payload.items = [];
        document.dispatchEvent(new CustomEvent(signal, { detail: payload, bubbles: true, composed: true }));
        return;
      }
      var out = Object.assign({}, data);
      if (out.status_code === undefined) out.status_code = res.status;
      document.dispatchEvent(new CustomEvent(signal, { detail: out, bubbles: true, composed: true }));
    } catch (err) {
      emitError(signal, err, 0, isList);
    }
  }

  function jsonOptions(method, body) {
    return {
      method: method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {})
    };
  }

  // Register endpoints verbatim from routes.json
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("task_list_ops.list_tasks", "/api/tasks", { q: "string?", status: "string?", priority: "string?", tag: "string?", due_state: "string?", sort: "string?", page: "int?" }, "task_list_ops.list_tasks", { method: "GET" });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("task_create_ops.create_task", "/api/tasks", { title: "string", description: "string?", status: "string?", priority: "string?", tags: "list?", due_at: "string?" }, "task_create_ops.create_task", { method: "POST", schema: { title: "string", description: "string?", status: "string?", priority: "string?", tags: "list?", due_at: "string?" }, inputs: { title: "string", description: "string?", status: "string?", priority: "string?", tags: "list?", due_at: "string?" } });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("task_detail_ops.get_task", "/api/tasks/{id}", { id: "int" }, "task_detail_ops.get_task", { method: "GET", schema: { id: "int" }, inputs: { id: "int" } });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("task_detail_ops.update_task", "/api/tasks/{id}", { id: "int", title: "string?", description: "string?", status: "string?", priority: "string?", tags: "list?", due_at: "string?" }, "task_detail_ops.update_task", { method: "PUT", schema: { id: "int", title: "string?", description: "string?", status: "string?", priority: "string?", tags: "list?", due_at: "string?" }, inputs: { id: "int", title: "string?", description: "string?", status: "string?", priority: "string?", tags: "list?", due_at: "string?" } });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("task_delete_ops.delete_task", "/api/tasks/{id}", { id: "int" }, "task_delete_ops.delete_task", { method: "DELETE", schema: { id: "int" }, inputs: { id: "int" } });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("run_event_list_ops.list_run_events", "/api/run-events", { task_id: "int?", type: "string?", severity: "string?", date_from: "string?", date_to: "string?", page: "int?" }, "run_event_list_ops.list_run_events", { method: "GET" });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("run_event_create_ops.create_run_event", "/api/run-events", { task_id: "int", type: "string", content: "string", severity: "string?" }, "run_event_create_ops.create_run_event", { method: "POST", schema: { task_id: "int", type: "string", content: "string", severity: "string?" }, inputs: { task_id: "int", type: "string", content: "string", severity: "string?" } });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("artifact_list_ops.list_artifacts", "/api/artifacts", { q: "string?", media_type: "string?", task_id: "int?", page: "int?" }, "artifact_list_ops.list_artifacts", { method: "GET" });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("artifact_create_ops.create_artifact", "/api/artifacts", { name: "string", text_content: "string", media_type: "string?", task_id: "int?" }, "artifact_create_ops.create_artifact", { method: "POST", schema: { name: "string", text_content: "string", media_type: "string?", task_id: "int?" }, inputs: { name: "string", text_content: "string", media_type: "string?", task_id: "int?" } });
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') tk.registerEndpoint("note_list_ops.list_notes", "/api/notes", { q: "string?", tag: "string?", pinned: "any?", page: "any?" }, "note_list_ops.list_notes", { method: "GET" });

  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("task_list_ops.list_tasks", "task_list_ops.list_tasks");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("task_create_ops.create_task", "task_create_ops.create_task");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("task_detail_ops.get_task", "task_detail_ops.get_task");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("task_detail_ops.update_task", "task_detail_ops.update_task");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("task_delete_ops.delete_task", "task_delete_ops.delete_task");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("run_event_list_ops.list_run_events", "run_event_list_ops.list_run_events");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("run_event_create_ops.create_run_event", "run_event_create_ops.create_run_event");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("artifact_list_ops.list_artifacts", "artifact_list_ops.list_artifacts");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("artifact_create_ops.create_artifact", "artifact_create_ops.create_artifact");
  if (typeof window.tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') tk.registerRoute("note_list_ops.list_notes", "note_list_ops.list_notes");

  document.addEventListener("task_list_ops.list_tasks", function (event) {
    var payload = (event && event.detail) || {};
    var p = payload || {};
    var url = "/api/tasks" + qs(p, ["q", "status", "priority", "tag", "due_state", "sort", "page"]);
    request("task_list_ops.list_tasks", url, { method: "GET" }, true);
  });

  document.addEventListener("task_create_ops.create_task", function (event) {
    var payload = (event && event.detail) || {};
    var body = pick(payload || {}, ["title", "description", "status", "priority", "tags", "due_at"]);
    request("task_create_ops.create_task", "/api/tasks", jsonOptions("POST", body), false);
  });

  document.addEventListener("task_detail_ops.get_task", function (event) {
    var payload = (event && event.detail) || {};
    var p = payload || {};
    var url = "/api/tasks/" + encodeURIComponent(p.id);
    request("task_detail_ops.get_task", url, { method: "GET" }, false);
  });

  document.addEventListener("task_detail_ops.update_task", function (event) {
    var payload = (event && event.detail) || {};
    var p = payload || {};
    var url = "/api/tasks/" + encodeURIComponent(p.id);
    var body = pick(p, ["title", "description", "status", "priority", "tags", "due_at"]);
    request("task_detail_ops.update_task", url, jsonOptions("PUT", body), false);
  });

  document.addEventListener("task_delete_ops.delete_task", function (event) {
    var payload = (event && event.detail) || {};
    var p = payload || {};
    var url = "/api/tasks/" + encodeURIComponent(p.id);
    request("task_delete_ops.delete_task", url, { method: "DELETE" }, false);
  });

  document.addEventListener("run_event_list_ops.list_run_events", function (event) {
    var payload = (event && event.detail) || {};
    var p = payload || {};
    var url = "/api/run-events" + qs(p, ["task_id", "type", "severity", "date_from", "date_to", "page"]);
    request("run_event_list_ops.list_run_events", url, { method: "GET" }, true);
  });

  document.addEventListener("run_event_create_ops.create_run_event", function (event) {
    var payload = (event && event.detail) || {};
    var body = pick(payload || {}, ["task_id", "type", "content", "severity"]);
    request("run_event_create_ops.create_run_event", "/api/run-events", jsonOptions("POST", body), false);
  });

  document.addEventListener("artifact_list_ops.list_artifacts", function (event) {
    var payload = (event && event.detail) || {};
    var p = payload || {};
    var url = "/api/artifacts" + qs(p, ["q", "media_type", "task_id", "page"]);
    request("artifact_list_ops.list_artifacts", url, { method: "GET" }, true);
  });

  document.addEventListener("artifact_create_ops.create_artifact", function (event) {
    var payload = (event && event.detail) || {};
    var body = pick(payload || {}, ["name", "text_content", "media_type", "task_id"]);
    request("artifact_create_ops.create_artifact", "/api/artifacts", jsonOptions("POST", body), false);
  });

  document.addEventListener("note_list_ops.list_notes", function (event) {
    var payload = (event && event.detail) || {};
    var p = payload || {};
    var url = "/api/notes" + qs(p, ["q", "tag", "pinned", "page"]);
    request("note_list_ops.list_notes", url, { method: "GET" }, true);
  });
})();
