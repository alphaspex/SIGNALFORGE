// >>> wire
function wire(ctx) { return (
(ctx) => { ctx.endpoint('listInvoices','/api/invoices',{actor_role:'string?',amount:'float?',customer_id:'string?',due_date:'string?',invoice_id:'string?',status:'string?'},'invoices-list',{method:'GET'}); ctx.endpoint('createInvoice','/api/invoices',{actor_role:'string?',amount:'float?',customer_id:'string?',due_date:'string?',invoice_id:'string?',status:'string?'},'invoices-create',{method:'POST'}); ctx.endpoint('updateInvoice','/api/invoices/:invoice_id',{actor_role:'string?',amount:'float?',customer_id:'string?',due_date:'string?',invoice_id:'string?',status:'string?'},'invoices-update',{method:'PUT'}); ctx.route('INVOICES_LOAD','listInvoices'); ctx.route('INVOICE_CREATE_REQUEST','createInvoice'); ctx.route('INVOICE_UPDATE_REQUEST','updateInvoice'); ctx.declareFlow('loadInvoices',['listInvoices']); ctx.declareFlow('createInvoiceFlow',['createInvoice']); ctx.declareFlow('updateInvoiceFlow',['updateInvoice']); }
)(ctx); }
// <<< wire
