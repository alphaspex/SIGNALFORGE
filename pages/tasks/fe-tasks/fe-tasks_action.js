// >>> wireTasks
function wireTasks(ctx) { return (
(ctx) => { ctx.declareSignal('TASKS_LOAD',{search:'string',status:'string',actor_role:'string'},'load tasks'); ctx.declareSignal('TASK_CREATE_REQUEST',{title:'string',description:'string',status:'string',due_date:'string',assignee:'string',actor_role:'string'},'create task'); ctx.declareSignal('TASK_UPDATE_REQUEST',{title:'string',description:'string',status:'string',due_date:'string',assignee:'string',actor_role:'string',task_id:'string'},'update task'); const load=async()=>{ if(ctx.__feTasksInFlight) return; const searchRaw=await ctx.shapeQuery('fe-tasks','getSearch'); const statusRaw=await ctx.shapeQuery('fe-tasks','getStatusFilter'); const search=typeof searchRaw==='string'?searchRaw.trim():(searchRaw&&typeof searchRaw.value==='string'?searchRaw.value.trim():''); const status=typeof statusRaw==='string'?statusRaw.trim():(statusRaw&&typeof statusRaw.value==='string'?statusRaw.value.trim():''); ctx.emit('TASKS_LOAD',{search,status,actor_role:''}); }; const onSignal=(name,fn)=>{ try{ if(typeof ctx.onSignal==='function') ctx.onSignal(name,fn); }catch(e){} }; onSignal('TASKS_LOADED',async(p)=>{ const tasks=(p&&(p.tasks||p.items||p.data))||(Array.isArray(p)?p:[]); await ctx.shapeQuery('fe-tasks','setTasks',tasks); await ctx.shapeQuery('fe-tasks','clearError'); }); onSignal('TASK_LOADED',async(p)=>{ const tasks=(p&&(p.tasks||p.items||p.data))||(Array.isArray(p)?p:[]); await ctx.shapeQuery('fe-tasks','setTasks',tasks); await ctx.shapeQuery('fe-tasks','clearError'); }); onSignal('TASK_SAVED',async()=>{ ctx.__feTasksInFlight=false; await ctx.shapeQuery('fe-tasks','clearForm'); await ctx.shapeQuery('fe-tasks','clearError'); await load(); }); onSignal('TASKS_SAVED',async()=>{ ctx.__feTasksInFlight=false; await ctx.shapeQuery('fe-tasks','clearForm'); await ctx.shapeQuery('fe-tasks','clearError'); await load(); }); onSignal('TASK_ERROR',async(p)=>{ ctx.__feTasksInFlight=false; const m=(p&&(p.message||p.error))||'Task operation failed'; await ctx.shapeQuery('fe-tasks','setError',String(m)); }); onSignal('TASKS_ERROR',async(p)=>{ ctx.__feTasksInFlight=false; const m=(p&&(p.message||p.error))||'Task operation failed'; await ctx.shapeQuery('fe-tasks','setError',String(m)); }); try{ ctx.on('input','task-search',load); }catch(e){} try{ ctx.on('change','task-status-filter',load); }catch(e){} return load(); }
)(ctx); }
// <<< wireTasks

// >>> loadTasks
function loadTasks(ctx) { return (
async (ctx) => { ctx.declareSignal('TASKS_LOAD',{search:'string',status:'string',actor_role:'string'},'load tasks'); const searchRaw=await ctx.shapeQuery('fe-tasks','getSearch'); const statusRaw=await ctx.shapeQuery('fe-tasks','getStatusFilter'); const search=typeof searchRaw==='string'?searchRaw.trim():(searchRaw&&typeof searchRaw.value==='string'?searchRaw.value.trim():''); const status=typeof statusRaw==='string'?statusRaw.trim():(statusRaw&&typeof statusRaw.value==='string'?statusRaw.value.trim():''); ctx.emit('TASKS_LOAD',{search,status,actor_role:''}); }
)(ctx); }
// <<< loadTasks

// >>> submitCreate
function submitCreate(ctx) { return (
async (ctx) => { ctx.declareSignal('TASK_CREATE_REQUEST',{title:'string',description:'string',status:'string',due_date:'string',assignee:'string',actor_role:'string'},'create task'); if(ctx.__feTasksInFlight) return; const raw=await ctx.shapeQuery('fe-tasks','getFormValues'); const v=raw||{}; const t=(x)=>x==null?'':String(x).trim(); const title=t(v.title); const description=t(v.description); const status=t(v.status); const due_date=t(v.due_date); const assignee=t(v.assignee); const actor_role=t(v.actor_role); if(!title){ await ctx.shapeQuery('fe-tasks','setError','Title is required'); return; } const roles=['Administrator','Manager','Staff','Regular user']; if(actor_role&&!roles.includes(actor_role)){ await ctx.shapeQuery('fe-tasks','setError','Invalid role'); return; } ctx.__feTasksInFlight=true; await ctx.shapeQuery('fe-tasks','clearError'); ctx.emit('TASK_CREATE_REQUEST',{title,description,status,due_date,assignee,actor_role}); }
)(ctx); }
// <<< submitCreate

// >>> submitUpdate
function submitUpdate(ctx) { return (
async (ctx) => { ctx.declareSignal('TASK_UPDATE_REQUEST',{title:'string',description:'string',status:'string',due_date:'string',assignee:'string',actor_role:'string',task_id:'string'},'update task'); if(ctx.__feTasksInFlight) return; const raw=await ctx.shapeQuery('fe-tasks','getFormValues'); const v=raw||{}; const t=(x)=>x==null?'':String(x).trim(); const title=t(v.title); const description=t(v.description); const status=t(v.status); const due_date=t(v.due_date); const assignee=t(v.assignee); const actor_role=t(v.actor_role); const task_id=t(v.task_id); if(!title){ await ctx.shapeQuery('fe-tasks','setError','Title is required'); return; } if(!task_id){ await ctx.shapeQuery('fe-tasks','setError','Task ID is required'); return; } const roles=['Administrator','Manager','Staff','Regular user']; if(actor_role&&!roles.includes(actor_role)){ await ctx.shapeQuery('fe-tasks','setError','Invalid role'); return; } ctx.__feTasksInFlight=true; await ctx.shapeQuery('fe-tasks','clearError'); ctx.emit('TASK_UPDATE_REQUEST',{title,description,status,due_date,assignee,actor_role,task_id}); }
)(ctx); }
// <<< submitUpdate

// >>> handleLoaded
function handleLoaded(ctx) { return (
async (ctx,payload) => { const tasks=(payload&&(payload.tasks||payload.items||payload.data))||(Array.isArray(payload)?payload:[]); await ctx.shapeQuery('fe-tasks','setTasks',tasks); await ctx.shapeQuery('fe-tasks','clearError'); }
)(ctx); }
// <<< handleLoaded

// >>> handleSaved
function handleSaved(ctx) { return (
async (ctx) => { ctx.declareSignal('TASKS_LOAD',{search:'string',status:'string',actor_role:'string'},'load tasks'); ctx.__feTasksInFlight=false; await ctx.shapeQuery('fe-tasks','clearForm'); await ctx.shapeQuery('fe-tasks','clearError'); const searchRaw=await ctx.shapeQuery('fe-tasks','getSearch'); const statusRaw=await ctx.shapeQuery('fe-tasks','getStatusFilter'); const search=typeof searchRaw==='string'?searchRaw.trim():(searchRaw&&typeof searchRaw.value==='string'?searchRaw.value.trim():''); const status=typeof statusRaw==='string'?statusRaw.trim():(statusRaw&&typeof statusRaw.value==='string'?statusRaw.value.trim():''); ctx.emit('TASKS_LOAD',{search,status,actor_role:''}); }
)(ctx); }
// <<< handleSaved

// >>> handleError
function handleError(ctx) { return (
async (ctx,payload) => { ctx.__feTasksInFlight=false; const m=(payload&&(payload.message||payload.error))||'Task operation failed'; await ctx.shapeQuery('fe-tasks','setError',String(m)); }
)(ctx); }
// <<< handleError
