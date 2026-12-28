(function () {
  if (typeof tk === 'undefined') return;
  if (window.__runlogBridgeRegistered) return;
  window.__runlogBridgeRegistered = true;

  if (typeof tk.registerEndpoint === 'function') {
    tk.registerEndpoint('run_event_list_ops.list_run_events','/api/run-events',{inputs:{page:'int',task_id:'int?',type:'string?',severity:'string?',date_from:'string?',date_to:'string?'},outputs:{items:'list',page:'int',page_size:'int',pages:'int',total:'int',status_code:'int',error:'string?'}},'run_event_list_ops.list_run_events',{method:'GET'});
  }

  if (typeof tk.registerRoute === 'function') {
    tk.registerRoute('run_event_list_ops.list_run_events', 'runlog:list-result');
  }

  tk.registerValidator(function (payload, signal) {
    if (signal !== 'run_event_list_ops.list_run_events') return { ok: true };
    var p = payload || {};
    if (p.page !== undefined && p.page !== null && p.page !== '') {
      var pageNum = Number(p.page);
      if (!Number.isInteger(pageNum) || pageNum < 1) return { ok: false, error: 'page must be a positive integer' };
    }
    if (p.task_id !== undefined && p.task_id !== null && p.task_id !== '') {
      var taskNum = Number(p.task_id);
      if (!Number.isInteger(taskNum)) return { ok: false, error: 'task_id must be an integer' };
    }
    var stringKeys = ['type', 'severity', 'date_from', 'date_to'];
    for (var i = 0; i < stringKeys.length; i++) {
      var key = stringKeys[i];
      if (p[key] !== undefined && p[key] !== null && typeof p[key] !== 'string') {
        return { ok: false, error: key + ' must be a string' };
      }
    }
    return { ok: true };
  });

  // HTTP handled by tk bus via registerEndpoint/registerRoute; no raw fetch here.
})();
