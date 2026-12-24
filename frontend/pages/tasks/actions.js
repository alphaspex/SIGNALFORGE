(function(){
'use strict';
var tkR=window.tk||tk;
function $(id){return document.getElementById(id);}
function bridge(){return window.TasksBridge||window.tkBridge||window.TkBridge||null;}
function redirectAuth(){try{window.location.href='../auth/auth.html';}catch(e){}}
function is401(e){return e&&(e.status===401||e.statusCode===401);}
function handle401(e){if(is401(e)){try{if(tkR.clearAuth)tkR.clearAuth();}catch(x){} redirectAuth(); return true;}return false;}
async function req(name,opts){
 opts=opts||{}; var b=bridge();
 try{
  if(b&&typeof b.request==='function')return await b.request(name,opts);
  if(b&&typeof b[name]==='function')return await b[name](opts);
  if(tkR&&typeof tkR.apiFetch==='function'&&opts.path)return await tkR.apiFetch(opts.path,opts);
  var err=new Error('Bridge unavailable for '+name); err.status=0; throw err;
 }catch(e){handle401(e); throw e;}
}
function toast(msg,type){var t=$('app-toast'); if(!t)return; t.setAttribute('message',msg||''); t.setAttribute('type',type||'info');}
function setHidden(id,hidden){var el=$(id); if(el)el.hidden=!!hidden;}
function showError(id,msg){var el=$(id); if(!el)return; if(msg){el.textContent=msg; el.hidden=false;}else{el.textContent=''; el.hidden=true;}}
function userLabel(u){var el=$('current-user-label'); if(!el)return; el.textContent=u?((u.name||'')+(u.name&&u.email?' <':'')+(u.email?u.email+(u.name?'>':''):'')||u.email||''):''; if(u&&u.name&&u.email)el.textContent=u.name+' <'+u.email+'>'; else if(u)el.textContent=u.name||u.email||'';}
function getState(k,d){try{var v=tkR.getState(k); return v===undefined||v===null?d:v;}catch(e){return d;}}
function setState(k,v){try{tkR.setState(k,v);}catch(e){}}
function asArray(r,keys){if(Array.isArray(r))return r; if(r&&typeof r==='object'){for(var i=0;i<keys.length;i++){if(Array.isArray(r[keys[i]]))return r[keys[i]];}}return[];}
function usersList(){return getState('users',[])||[];}
function userName(id){if(id===null||id===undefined||id==='')return'Unassigned'; var us=usersList(); for(var i=0;i<us.length;i++){if(String(us[i].id)===String(id))return us[i].name||us[i].email||String(id);} return String(id);}
function populateProjects(){
 var sel=$('project-select'); if(!sel)return; var projects=getState('projects',[])||[]; var cur=sel.value||getState('selected_project_id',null);
 sel.textContent='';
 projects.forEach(function(p){var o=document.createElement('option'); o.value=String(p.id); o.textContent=p.name||String(p.id); sel.appendChild(o);});
 var exists=projects.some(function(p){return String(p.id)===String(cur);});
 if(exists){sel.value=String(cur);}
 else if(projects.length){sel.value=String(projects[0].id); setState('selected_project_id',projects[0].id);}
 else{setState('selected_project_id',null);}
}
function populateUsers(){
 var a=$('task-assignee'), f=$('assignee-filter'); var av=a?a.value:'', fv=f?f.value:''; var us=usersList();
 if(a){a.textContent=''; var o=document.createElement('option'); o.value=''; o.textContent='Unassigned'; a.appendChild(o); us.forEach(function(u){var op=document.createElement('option'); op.value=String(u.id); op.textContent=u.name||u.email||String(u.id); a.appendChild(op);}); if(av)a.value=av;}
 if(f){f.textContent=''; var o1=document.createElement('option'); o1.value=''; o1.textContent='All'; f.appendChild(o1); us.forEach(function(u){var op=document.createElement('option'); op.value=String(u.id); op.textContent=u.name||u.email||String(u.id); f.appendChild(op);}); var o2=document.createElement('option'); o2.value='unassigned'; o2.textContent='Unassigned'; f.appendChild(o2); if(fv)f.value=fv;}
}
function filteredTasks(){
 var tasks=getState('tasks',[])||[]; var q=($('task-search')?$('task-search').value:'').trim().toLowerCase(); var st=$('status-filter')?$('status-filter').value:''; var as=$('assignee-filter')?$('assignee-filter').value:'';
 return tasks.filter(function(t){
  if(q&&String(t.title||'').toLowerCase().indexOf(q)===-1)return false;
  if(st&&t.status!==st)return false;
  if(as==='unassigned'){if(t.assignee_id!==null&&t.assignee_id!==undefined&&t.assignee_id!=='')return false;}
  else if(as){if(String(t.assignee_id)!==String(as))return false;}
  return true;
 });
}
function updatePagination(){
 var page=parseInt(getState('tasks_page',1),10)||1, limit=parseInt(getState('tasks_limit',20),10)||20, total=parseInt(getState('tasks_total',0),10)||0;
 var pages=Math.max(1,Math.ceil(total/limit)); var info=$('pagination-info'); if(info)info.textContent='Page '+page+' of '+pages+' ('+total+')';
 var prev=$('pagination-prev'), next=$('pagination-next'); if(prev)prev.disabled=page<=1; if(next)next.disabled=page*limit>=total;
}
function renderTasks(){
 var list=$('task-list'); if(!list)return; var tasks=filteredTasks(); list.textContent='';
 tasks.forEach(function(t){
  var card=document.createElement('article'); card.className='pg-task-card';
  var h=document.createElement('h3'); h.textContent=t.title||''; card.appendChild(h);
  var badge=document.createElement('span'); badge.className='pg-badge'; badge.textContent=t.status||''; card.appendChild(badge);
  var desc=document.createElement('p'); desc.className='pg-meta'; desc.textContent=t.description||''; card.appendChild(desc);
  var meta=document.createElement('p'); meta.className='pg-meta'; meta.textContent='Assignee: '+userName(t.assignee_id)+(t.due_date?' | Due: '+t.due_date:'')+(t.version!==undefined?' | v'+t.version:''); card.appendChild(meta);
  var acts=document.createElement('div'); acts.className='pg-actions';
  [['edit','Edit'],['delete','Delete'],['comments','Comments']].forEach(function(pair){
   var b=document.createElement('button'); b.type='button'; b.className='pg-btn'; b.textContent=pair[1]; b.setAttribute('data-action',pair[0]); b.setAttribute('data-task-id',String(t.id)); acts.appendChild(b);
  });
  card.appendChild(acts); list.appendChild(card);
 });
 setHidden('tasks-empty',tasks.length!==0);
 updatePagination();
}
function renderComments(){
 var list=$('comments-list'); if(!list)return; var cs=getState('comments',[])||[]; list.textContent='';
 cs.forEach(function(c){var d=document.createElement('div'); d.className='pg-comment'; var p=document.createElement('p'); p.textContent=c.body||''; d.appendChild(p); var m=document.createElement('p'); m.className='pg-meta'; m.textContent='User '+(c.user_id!==undefined?c.user_id:'')+(c.created_at?' | '+c.created_at:''); d.appendChild(m); list.appendChild(d);});
 setHidden('comments-empty',cs.length!==0);
}
async function loadProjects(){
 try{var r=await req('list_projects',{}); var ps=asArray(r,['projects','items','data']); setState('projects',ps); populateProjects();}catch(e){if(!handle401(e))toast(e.message||'Failed to load projects','error');}
}
async function loadUsers(){
 try{var r=await req('list_users',{}); var us=asArray(r,['users','items','data']); setState('users',us); populateUsers(); renderTasks();}catch(e){if(!handle401(e))toast(e.message||'Failed to load users','error');}
}
async function loadTasks(){
 var pid=getState('selected_project_id',null); if(pid===null||pid===undefined||pid===''){populateProjects(); pid=getState('selected_project_id',null); if(!pid){setState('tasks',[]); setState('tasks_total',0); renderTasks(); return;}}
 var page=parseInt(getState('tasks_page',1),10)||1, limit=parseInt(getState('tasks_limit',20),10)||20;
 var status=$('status-filter')?$('status-filter').value:''; var assignee=$('assignee-filter')?$('assignee-filter').value:''; var search=$('task-search')?$('task-search').value.trim():'';
 var query={page:page,limit:limit}; if(status)query.status=status; if(assignee)query.assignee_id=assignee; if(search)query.search=search;
 setState('tasks_loading',true); setState('tasks_error',null); setHidden('tasks-loading',false); setHidden('tasks-error',true);
 try{
  var r=await req('list_tasks',{params:{id:String(pid)},query:query});
  var tasks=asArray(r,['tasks','items','data']);
  setState('tasks',tasks);
  var total=r&&r.total!==undefined?parseInt(r.total,10):tasks.length; if(isNaN(total))total=tasks.length;
  setState('tasks_total',total); setState('tasks_page',r&&r.page?parseInt(r.page,10):page); setState('tasks_limit',r&&r.limit?parseInt(r.limit,10):limit);
  setState('tasks_loading',false); setHidden('tasks-loading',true); renderTasks();
 }catch(e){setState('tasks_loading',false); setState('tasks_error',e.message||'Failed to load tasks'); setHidden('tasks-loading',true); setHidden('tasks-error',false); var te=$('tasks-error'); if(te)te.setAttribute('message',e.message||'Failed to load tasks'); renderTasks();}
}
async function loadComments(taskId){
 setState('comments_loading',true); setHidden('comments-loading',false); setHidden('comments-error',true);
 try{var r=await req('list_comments',{params:{id:String(taskId)},body:null}); var cs=asArray(r,['comments','items','data']); setState('comments',cs); setState('comments_loading',false); setState('comments_error',null); setHidden('comments-loading',true); renderComments();}
 catch(e){setState('comments_loading',false); setState('comments_error',e.message||'Failed to load comments'); setHidden('comments-loading',true); setHidden('comments-error',false); var ce=$('comments-error'); if(ce)ce.setAttribute('message',e.message||'Failed to load comments');}
}
function resetTaskForm(){
 var f=$('task-form'); if(f)f.reset(); var id=$('task-id'),v=$('task-version'); if(id)id.value=''; if(v)v.value='';
 var s=$('task-status'); if(s)s.value='todo'; showError('task-form-error',''); setHidden('task-cancel-edit-btn',true);
 var btn=$('task-submit-btn'); if(btn)btn.textContent='Create task';
}
function clearDetail(){
 setState('selected_task_id',null); setState('comments',[]); setHidden('task-detail-panel',true);
 var t=$('selected-task-title'),m=$('selected-task-meta'); if(t)t.textContent=''; if(m)m.textContent=''; var l=$('comments-list'); if(l)l.textContent=''; showError('comment-error','');
}
function findTask(id){var ts=getState('tasks',[])||[]; for(var i=0;i<ts.length;i++){if(String(ts[i].id)===String(id))return ts[i];} return null;}
function bind(){
 var ps=$('project-select'); if(ps)ps.addEventListener('change',function(){setState('selected_project_id',ps.value); setState('tasks_page',1); clearDetail(); loadTasks();});
 var search=$('task-search'),timer=null; if(search)search.addEventListener('input',function(){clearTimeout(timer); timer=setTimeout(function(){setState('tasks_page',1); loadTasks();},300);});
 ['status-filter','assignee-filter'].forEach(function(id){var el=$(id); if(el)el.addEventListener('change',function(){setState('tasks_page',1); loadTasks();});});
 var clear=$('clear-filters-btn'); if(clear)clear.addEventListener('click',function(){if(search)search.value=''; var s=$('status-filter'),a=$('assignee-filter'); if(s)s.value=''; if(a)a.value=''; setState('tasks_page',1); loadTasks();});
 var retry=$('tasks-retry'); if(retry)retry.addEventListener('click',loadTasks);
 var te=$('tasks-error'); if(te)te.addEventListener('click',loadTasks);
 var ce=$('comments-error'); if(ce)ce.addEventListener('click',function(){var id=getState('selected_task_id',null); if(id)loadComments(id);});
 var prev=$('pagination-prev'),next=$('pagination-next');
 if(prev)prev.addEventListener('click',function(){var p=parseInt(getState('tasks_page',1),10)||1; if(p>1){setState('tasks_page',p-1); loadTasks();}});
 if(next)next.addEventListener('click',function(){var p=parseInt(getState('tasks_page',1),10)||1,lim=parseInt(getState('tasks_limit',20),10)||20,tot=parseInt(getState('tasks_total',0),10)||0; if(p*lim<tot){setState('tasks_page',p+1); loadTasks();}});
 var cancel=$('task-cancel-edit-btn'); if(cancel)cancel.addEventListener('click',resetTaskForm);
 var form=$('task-form'); if(form)form.addEventListener('submit',async function(ev){
  ev.preventDefault(); showError('task-form-error','');
  var title=$('task-title')?$('task-title').value.trim():''; var status=$('task-status')?$('task-status').value:'';
  if(!title){showError('task-form-error','Title is required.'); return;}
  if(['todo','doing','done'].indexOf(status)===-1){showError('task-form-error','Status must be todo, doing, or done.'); return;}
  var assigneeVal=$('task-assignee')?$('task-assignee').value:''; var due=$('task-due-date')?$('task-due-date').value:'';
  var body={title:title,description:$('task-description')?$('task-description').value:'',status:status,assignee_id:assigneeVal===''?null:parseInt(assigneeVal,10),due_date:due?due:null};
  var taskId=$('task-id')?$('task-id').value:''; var pid=getState('selected_project_id',null);
  try{
   if(!taskId){await req('create_task',{params:{id:String(pid)},body:body}); toast('Task created','success');}
   else{var ver=parseInt($('task-version')?$('task-version').value:NaN,10); var b2={}; Object.keys(body).forEach(function(k){b2[k]=body[k];}); b2.version=ver; await req('update_task',{params:{id:String(taskId)},body:b2}); toast('Task updated','success');}
   resetTaskForm(); await loadTasks();
  }catch(e){
   if(e&&(e.status===409||e.statusCode===409)){
    var msg='This task was changed by someone else (version conflict). Your changes were not saved \u2014 list refreshed, please reopen to edit latest version.';
    showError('task-form-error',msg); toast(msg,'error'); resetTaskForm(); await loadTasks();
   }else if(!handle401(e)){showError('task-form-error',e.message||'Failed to save task'); toast(e.message||'Failed to save task','error');}
  }
 });
 var list=$('task-list'); if(list)list.addEventListener('click',async function(ev){
  var btn=ev.target.closest?ev.target.closest('[data-task-id]'):null; if(!btn)return; var action=btn.getAttribute('data-action'), tid=btn.getAttribute('data-task-id'); var task=findTask(tid);
  if(action==='edit'&&task){
   if($('task-id'))$('task-id').value=String(task.id); if($('task-version'))$('task-version').value=task.version!==undefined?String(task.version):'';
   if($('task-title'))$('task-title').value=task.title||''; if($('task-description'))$('task-description').value=task.description||'';
   if($('task-status'))$('task-status').value=task.status||'todo'; if($('task-assignee'))$('task-assignee').value=task.assignee_id===null||task.assignee_id===undefined?'':String(task.assignee_id);
   if($('task-due-date'))$('task-due-date').value=task.due_date?String(task.due_date).slice(0,10):'';
   showError('task-form-error',''); setHidden('task-cancel-edit-btn',false); var sb=$('task-submit-btn'); if(sb)sb.textContent='Update task';
  }else if(action==='delete'){
   if(!window.confirm('Delete this task?'))return;
   try{await req('delete_task',{params:{id:String(tid)},body:null}); toast('Task deleted','success'); if(String(getState('selected_task_id',null))===String(tid))clearDetail(); await loadTasks();}catch(e){if(!handle401(e))toast(e.message||'Failed to delete task','error');}
  }else if(action==='comments'){
   setState('selected_task_id',tid); setHidden('task-detail-panel',false);
   var tt=$('selected-task-title'),mm=$('selected-task-meta'); if(tt)tt.textContent=task?task.title||'':''; if(mm)mm.textContent=task?((task.status||'')+' | Assignee: '+userName(task.assignee_id)+(task.due_date?' | Due: '+task.due_date:'')):'';
   loadComments(tid);
  }
 });
 var cform=$('comment-form'); if(cform)cform.addEventListener('submit',async function(ev){
  ev.preventDefault(); showError('comment-error',''); var body=$('comment-body')?$('comment-body').value.trim():''; if(!body){showError('comment-error','Comment body is required.'); return;}
  var tid=getState('selected_task_id',null); if(!tid){showError('comment-error','Select a task first.'); return;}
  try{await req('create_comment',{params:{id:String(tid)},body:{body:body}}); if($('comment-body'))$('comment-body').value=''; toast('Comment added','success'); await loadComments(tid);}catch(e){if(!handle401(e)){showError('comment-error',e.message||'Failed to add comment'); toast(e.message||'Failed to add comment','error');}}
 });
 var logout=$('logout-btn'); if(logout)logout.addEventListener('click',function(){
  try{if(tkR.clearAuth)tkR.clearAuth(); else if(tkR.logout)tkR.logout(); else{setState('auth_token',null); setState('current_user',null);}}catch(e){}
  if(tkR.logout&&tkR.clearAuth){/* clearAuth already done; logout would redirect */}
  redirectAuth();
 });
}
async function init(){
 var authed;
 var reqAuth=(window.tk&&window.tk.requireAuth)||tkR.requireAuth;
 if(typeof reqAuth==='function'){try{authed=reqAuth.call(window.tk||tkR);}catch(e){authed=false;}}
 else{authed=!!getState('auth_token',null);}
 if(!authed){redirectAuth(); return;}
 if(getState('tasks_page',null)===null||getState('tasks_page',null)===undefined)setState('tasks_page',1);
 if(!getState('tasks_limit',null))setState('tasks_limit',20);
 if(getState('tasks_total',null)===null||getState('tasks_total',null)===undefined)setState('tasks_total',0);
 ['projects','tasks','users','comments'].forEach(function(k){if(getState(k,null)===null||getState(k,null)===undefined)setState(k,[]);});
 if(getState('tasks_loading',null)===null)setState('tasks_loading',false);
 if(getState('tasks_error',null)===undefined)setState('tasks_error',null);
 if(getState('comments_loading',null)===null)setState('comments_loading',false);
 if(getState('comments_error',null)===undefined)setState('comments_error',null);
 if(getState('selected_task_id',null)===undefined)setState('selected_task_id',null);
 bind();
 if(tkR.onState){
  try{tkR.onState('projects',function(){populateProjects();});}catch(e){}
  try{tkR.onState('users',function(){populateUsers(); renderTasks();});}catch(e){}
  try{tkR.onState('tasks',function(){renderTasks();});}catch(e){}
  try{tkR.onState('current_user',function(u){userLabel(u||getState('current_user',null));});}catch(e){}
 }
 userLabel(getState('current_user',null));
 try{var me=await req('get_me',{}); var user=me&&(me.user||me.current_user||me.data)?(me.user||me.current_user||me.data):me; if(user&&typeof user==='object'){setState('current_user',user); userLabel(user);}}catch(e){if(handle401(e))return;}
 await loadProjects();
 await loadUsers();
 await loadTasks();
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init); else init();
})();
