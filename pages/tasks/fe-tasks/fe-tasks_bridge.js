// >>> wire
function wire(ctx) { return (
(ctx) => { const s={actor_role:'string',task_id:'string',title:'string',description:'string',assignee:'string',status:'string',due_date:'string'}; ctx.endpoint('listTasks','/api/tasks',s,'tasks-list',{method:'GET'}); ctx.endpoint('createTask','/api/tasks',s,'tasks-create',{method:'POST'}); ctx.endpoint('updateTask','/api/tasks/:task_id',s,'tasks-update',{method:'PUT'}); ctx.route('TASKS_LOAD','listTasks'); ctx.route('TASK_CREATE_REQUEST','createTask'); ctx.route('TASK_UPDATE_REQUEST','updateTask'); }
)(ctx); }
// <<< wire
