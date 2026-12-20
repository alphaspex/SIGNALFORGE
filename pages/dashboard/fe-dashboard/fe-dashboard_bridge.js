// >>> wire
function wire(ctx) { return (
(ctx) => { ctx.endpoint('listApi','/api/tasks/list',{action:'string',assignee:'string',description:'string',priority:'string',project:'string',status:'string',task_id:'string',title:'string',token:'string'},'tasks-list',{method:'POST'}); ctx.endpoint('createApi','/api/tasks/create',{action:'string',assignee:'string',description:'string',priority:'string',project:'string',status:'string',task_id:'string',title:'string',token:'string'},'tasks-create',{method:'POST'}); ctx.endpoint('updateApi','/api/tasks/update',{action:'string',assignee:'string',description:'string',priority:'string',project:'string',status:'string',task_id:'string',title:'string',token:'string'},'tasks-update',{method:'POST'}); ctx.route('TASKS_LIST_REQUEST','listApi'); ctx.route('TASK_CREATE_REQUEST','createApi'); ctx.route('TASK_UPDATE_REQUEST','updateApi'); }
)(ctx); }
// <<< wire
