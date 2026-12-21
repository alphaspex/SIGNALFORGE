// >>> wire
function wire(ctx) { return (
(ctx) => { const s={actor_role:'string?',employee_id:'string?',name:'string?',email:'string?',role:'string?',status:'string?'}; ctx.endpoint('listEmployees','/api/employees',s,'employees-list',{method:'GET'}); ctx.endpoint('createEmployee','/api/employees',s,'employees-create',{method:'POST'}); ctx.endpoint('updateEmployee','/api/employees/:employee_id',s,'employees-update',{method:'PUT'}); ctx.route('EMPLOYEES_LOAD','listEmployees'); ctx.route('EMPLOYEE_CREATE_REQUEST','createEmployee'); ctx.route('EMPLOYEE_UPDATE_REQUEST','updateEmployee'); ctx.validate({field:'name',required:true}); ctx.validate({field:'email',required:true}); ctx.validate({field:'employee_id',required:true,endpoint:'updateEmployee'}); ctx.declareFlow('loadEmployees',['listEmployees']); ctx.declareFlow('createEmployeeFlow',['createEmployee']); ctx.declareFlow('updateEmployeeFlow',['updateEmployee']); }
)(ctx); }
// <<< wire
