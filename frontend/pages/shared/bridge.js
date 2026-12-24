// pages/shared/bridge.js
// TitanKron V0.9 PageBridge Mini-Agent - Shared Bridge
// Wires shared_events to page-provided handler callbacks and exposes tk globally.

(function (global) {
  'use strict';

  const DEFAULT_API_URL = '/api';

  function init() {
    const appShell = document.querySelector('sh-app-shell');
    const attrUrl = appShell && appShell.getAttribute('data-api-url');
    const apiUrl = attrUrl || DEFAULT_API_URL;

    if (!global.tk) {
      global.tk = {};
    }

    global.tk.apiUrl = apiUrl;

    if (typeof global.tk.request !== 'function') {
      global.tk.request = async function (routeId, payload) {
        const response = await fetch(payload.url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        if (!response.ok) {
          throw new Error(`Request ${routeId} failed: ${response.statusText}`);
        }
        return response.json();
      };
    }

    return apiUrl;
  }

  function connectPage(pageName, handlers) {
    const apiUrl = init();

    const sharedEvents = [
      'todos_loaded',
      'todo_added',
      'todo_toggled',
      'todo_deleted',
      'api_error'
    ];

    sharedEvents.forEach((eventName) => {
      const handler = handlers && handlers[eventName];
      if (typeof handler === 'function') {
        window.addEventListener(eventName, (event) => {
          try {
            handler(event.detail, apiUrl);
          } catch (err) {
            console.error(`[${pageName}] handler error for ${eventName}:`, err);
          }
        });
      }
    });

    return {
      apiUrl,
      tk: global.tk
    };
  }

  global.connectPage = connectPage;
  global.initSharedBridge = init;

})(typeof window !== 'undefined' ? window : global);

// Self-documenting stub for future custom validators/adapters.
// tk.registerValidator((payload, signal) => ({ ok: true }));
// tk.on('signal_name', (payload) => { /* custom adapter */ });
