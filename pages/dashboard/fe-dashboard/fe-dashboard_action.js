// >>> initAuthGuard
function initAuthGuard(ctx) { return (
(ctx) => { ctx.declareSignal('TASKS_LIST_REQUEST',{token:'string'},'request task list'); const token = localStorage.getItem('flowboard_token'); const user = localStorage.getItem('flowboard_user'); if (!token) { ctx.navigate('?page=auth&mode=login'); return; } if (user) { ctx.query('fe-dashboard','setUser',{label:user}); } ctx.query('fe-dashboard','clearError',{}); ctx.emit('TASKS_LIST_REQUEST',{token}); }
)(ctx); }
// <<< initAuthGuard

// >>> handleTaskList
function handleTaskList(ctx) { return (
(ctx) => { ctx.declareSignal('TASKS_LIST_REQUEST',{token:'string'},'request task list'); ctx.declareSignal('TASKS_LIST_SUCCESS',{tasks:'object'},'list success'); ctx.declareSignal('TASKS_LIST_FAILED',{error:'string'},'list failed'); ctx.onSignal('TASKS_LIST_SUCCESS',(p)=>{ ctx.query('fe-dashboard','clearError',{}); ctx.query('fe-dashboard','renderTasks',{tasks:p.tasks}); }); ctx.onSignal('TASKS_LIST_FAILED',(p)=>{ ctx.query('fe-dashboard','showError',{message:p.error}); }); }
)(ctx); }
// <<< handleTaskList

// >>> handleTaskCreate
function handleTaskCreate(ctx) { return (
(ctx) => { ctx.declareSignal('TASK_CREATE_REQUEST',{token:'string',title:'string',description:'string',project:'string',priority:'string'},'create task'); ctx.declareSignal('TASKS_LIST_REQUEST',{token:'string'},'refresh list'); ctx.declareSignal('TASK_CREATE_SUCCESS',{task:'object'},'create success'); ctx.declareSignal('TASK_CREATE_FAILED',{error:'string'},'create failed'); ctx.on('submit','create-form',(e)=>{ if(e&&e.preventDefault) e.preventDefault(); ctx.query('fe-dashboard','clearError',{}); const ok = ctx.query('fe-dashboard','validateForm',{}); if(!ok) return; const vals = ctx.query('fe-dashboard','getFormValues',{}); const token = localStorage.getItem('flowboard_token'); if(!token){ ctx.navigate('auth?mode=login'); return; } if(!vals||!vals.title) return; ctx.emit('TASK_CREATE_REQUEST',{token:token,title:vals.title,description:vals.description,project:vals.project,priority:vals.priority}); }); ctx.onSignal('TASK_CREATE_SUCCESS',(p)=>{ const token = localStorage.getItem('flowboard_token'); if(token) ctx.emit('TASKS_LIST_REQUEST',{token:token}); }); ctx.onSignal('TASK_CREATE_FAILED',(p)=>{ ctx.query('fe-dashboard','showError',{message:p.error}); }); }
)(ctx); }
// <<< handleTaskCreate

// >>> handleTaskUpdate
function handleTaskUpdate(ctx) { return (
(ctx) => { ctx.declareSignal('TASK_UPDATE_REQUEST',{token:'string',task_id:'string',status:'string',title:'string'},'update task'); ctx.declareSignal('TASKS_LIST_REQUEST',{token:'string'},'refresh list'); ctx.declareSignal('TASK_UPDATE_SUCCESS',{task:'object'},'update success'); ctx.declareSignal('TASK_UPDATE_FAILED',{error:'string'},'update failed'); ctx.on('change','task-board',(e)=>{ const id = e&&e.target?e.target.dataset.taskId:null; const status = e&&e.target?e.target.value:null; if(!id||!status) return; const token = localStorage.getItem('flowboard_token'); if(!token){ ctx.navigate('auth?mode=login'); return; } ctx.query('fe-dashboard','clearError',{}); ctx.emit('TASK_UPDATE_REQUEST',{token:token,task_id:id,status:status,title:''}); }); ctx.onSignal('TASK_UPDATE_SUCCESS',(p)=>{ const token = localStorage.getItem('flowboard_token'); if(token) ctx.emit('TASKS_LIST_REQUEST',{token:token}); }); ctx.onSignal('TASK_UPDATE_FAILED',(p)=>{ ctx.query('fe-dashboard','showError',{message:p.error}); }); }
)(ctx); }
// <<< handleTaskUpdate

// >>> handleLogoutAndFilter
function handleLogoutAndFilter(ctx) { return (
(ctx) => { ctx.declareSignal('USER_LOGOUT',{},'user logout'); ctx.on('click','logout-btn',()=>{ ctx.emit('USER_LOGOUT',{}); localStorage.removeItem('flowboard_token'); localStorage.removeItem('flowboard_user'); ctx.navigate('?page=auth&mode=login'); }); ctx.on('click','filter-all',()=>{ ctx.query('fe-dashboard','setFilter',{filter:'all'}); ctx.query('fe-dashboard','renderTasks',{filter:'all'}); }); ctx.on('click','filter-todo',()=>{ ctx.query('fe-dashboard','setFilter',{filter:'todo'}); ctx.query('fe-dashboard','renderTasks',{filter:'todo'}); }); ctx.on('click','filter-done',()=>{ ctx.query('fe-dashboard','setFilter',{filter:'done'}); ctx.query('fe-dashboard','renderTasks',{filter:'done'}); }); }
)(ctx); }
// <<< handleLogoutAndFilter
