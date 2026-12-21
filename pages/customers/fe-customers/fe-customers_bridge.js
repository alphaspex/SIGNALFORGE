// >>> wire
function wire(ctx) { return (
(ctx) => { const schema = {actor_role:'string', customer_id:'string', email:'string', name:'string', phone:'string', status:'string'}; ctx.endpoint('listCustomers','/api/customers',schema,'customers-list',{method:'GET'}); ctx.endpoint('createCustomer','/api/customers',schema,'customers-create',{method:'POST'}); ctx.endpoint('updateCustomer','/api/customers/:customer_id',schema,'customers-update',{method:'PUT'}); ctx.route('CUSTOMERS_LOAD','listCustomers'); ctx.route('CUSTOMER_CREATE_REQUEST','createCustomer'); ctx.route('CUSTOMER_UPDATE_REQUEST','updateCustomer'); ctx.declareFlow('loadCustomers',['listCustomers']); ctx.declareFlow('createCustomerFlow',['createCustomer']); ctx.declareFlow('updateCustomerFlow',['updateCustomer']); }
)(ctx); }
// <<< wire
