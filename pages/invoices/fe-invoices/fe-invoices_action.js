// >>> wireInvoices
function wireInvoices(ctx) { return (
(ctx) => {
  ctx.declareSignal('INVOICES_LOAD', {actor_role:'string?', status:'string?'}, 'load invoices');
  ctx.declareSignal('INVOICE_CREATE_REQUEST', {actor_role:'string?', amount:'float', customer_id:'string', due_date:'string', status:'string'}, 'create invoice');
  ctx.declareSignal('INVOICE_UPDATE_REQUEST', {actor_role:'string?', amount:'float', customer_id:'string', due_date:'string', invoice_id:'string', status:'string'}, 'update invoice');
  let cachedRows = [];
  let inFlight = false;
  let selectedInvoiceId = null;
  let actorRole = undefined;
  const q = async (m, ...a) => ctx.shapeQuery('fe-invoices', m, ...a);
  const extractRows = (p) => {
    if (!p) return [];
    if (Array.isArray(p)) return p;
    if (Array.isArray(p.rows)) return p.rows;
    if (Array.isArray(p.invoices)) return p.invoices;
    if (Array.isArray(p.items)) return p.items;
    if (Array.isArray(p.data)) return p.data;
    if (p.data && Array.isArray(p.data.rows)) return p.data.rows;
    if (p.data && Array.isArray(p.data.invoices)) return p.data.invoices;
    return [];
  };
  const applySearch = async () => {
    let term = '';
    try { term = String(await q('getSearch') || '').toLowerCase().trim(); } catch(e) {}
    if (!term) { await q('renderRows', cachedRows); return; }
    const filtered = cachedRows.filter(r => JSON.stringify(r).toLowerCase().includes(term));
    await q('renderRows', filtered);
  };
  const emitLoad = async () => {
    let status = undefined;
    try { status = await q('getStatusFilter'); } catch(e) {}
    ctx.emit('INVOICES_LOAD', {actor_role: actorRole, status: status ? String(status) : undefined});
  };
  const onSignal = (name, handler) => {
    if (typeof ctx.onSignal === 'function') ctx.onSignal(name, handler);
    else if (typeof ctx.listenSignal === 'function') ctx.listenSignal(name, handler);
    else if (typeof ctx.listen === 'function') ctx.listen(name, handler);
    else ctx.on(name, '', handler);
  };
  onSignal('INVOICES_LOADED', async (p) => {
    if (p && p.actor_role) actorRole = p.actor_role;
    cachedRows = extractRows(p);
    inFlight = false;
    await q('clearError');
    await applySearch();
    await q('showList');
  });
  onSignal('INVOICE_SAVED', async (p) => {
    inFlight = false;
    selectedInvoiceId = null;
    await q('clearForm');
    await q('clearError');
    await q('showList');
    await emitLoad();
  });
  onSignal('INVOICES_SAVED', async (p) => {
    inFlight = false;
    selectedInvoiceId = null;
    await q('clearForm');
    await q('clearError');
    await q('showList');
    await emitLoad();
  });
  onSignal('INVOICES_ERROR', async (p) => {
    inFlight = false;
    const msg = (p && (p.message || p.error)) || 'Failed to load invoices';
    await q('setError', String(msg));
  });
  onSignal('INVOICE_ERROR', async (p) => {
    inFlight = false;
    const msg = (p && (p.message || p.error)) || 'Failed to save invoice';
    await q('setError', String(msg));
  });
  onSignal('ERROR', async (p) => {
    inFlight = false;
    const msg = (p && (p.message || p.error)) || 'An error occurred';
    await q('setError', String(msg));
  });
  ctx.on('click', 'fe-invoices-create-btn', async () => {
    if (inFlight) return;
    selectedInvoiceId = null;
    await q('clearError');
    await q('clearForm');
    await q('showCreate');
  });
  ctx.on('click', 'fe-invoices-tbody', async (e) => {
    try {
      const t = e && e.target;
      const btn = t && t.closest ? t.closest('[data-invoice-id],[data-id],button') : t;
      const id = btn && btn.dataset ? (btn.dataset.invoiceId || btn.dataset.id) : (btn && btn.getAttribute ? (btn.getAttribute('data-invoice-id') || btn.getAttribute('data-id')) : null);
      if (!id) return;
      const row = cachedRows.find(r => String(r.invoice_id || r.id) === String(id));
      selectedInvoiceId = String(id);
      await q('clearError');
      if (row) await q('setForm', row);
      await q('showEdit', row || {invoice_id: String(id)});
    } catch(err) {}
  });
  ctx.on('click', 'fe-invoices-save-btn', async () => {
    if (inFlight) return;
    let form = {};
    try { form = await q('getForm') || {}; } catch(e) { form = {}; }
    const customer_id = form.customer_id != null ? String(form.customer_id).trim() : '';
    const due_date = form.due_date != null ? String(form.due_date).trim() : '';
    const status = form.status != null ? String(form.status).trim() : '';
    const amount = Number(form.amount);
    const invoice_id_raw = form.invoice_id || form.id || selectedInvoiceId;
    const invoice_id = invoice_id_raw != null ? String(invoice_id_raw).trim() : '';
    if (!customer_id) { await q('setError', 'Customer is required'); return; }
    if (!Number.isFinite(amount)) { await q('setError', 'Amount must be a valid number'); return; }
    if (!due_date) { await q('setError', 'Due date is required'); return; }
    if (!status) { await q('setError', 'Status is required'); return; }
    await q('clearError');
    inFlight = true;
    if (invoice_id) {
      ctx.emit('INVOICE_UPDATE_REQUEST', {actor_role: actorRole, amount: amount, customer_id: customer_id, due_date: due_date, invoice_id: invoice_id, status: status});
    } else {
      ctx.emit('INVOICE_CREATE_REQUEST', {actor_role: actorRole, amount: amount, customer_id: customer_id, due_date: due_date, status: status});
    }
  });
  ctx.on('click', 'fe-invoices-cancel-btn', async () => {
    selectedInvoiceId = null;
    inFlight = false;
    await q('clearError');
    await q('clearForm');
    await q('showList');
  });
  ctx.on('input', 'fe-invoices-search', async () => { await applySearch(); });
  ctx.on('change', 'fe-invoices-status-filter', async () => { await emitLoad(); });
  emitLoad();
}
)(ctx); }
// <<< wireInvoices
