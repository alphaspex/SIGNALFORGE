const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const STATUSES=['backlog','in_progress','review','done'];
let projects=[],issues=[],currentIssue=null,view='kanban';
function toast(m){try{tk.emit('toast:show',{message:m});}catch(e){} $('msg').textContent=m;}
function setStatus(t){$('statusText').textContent=t;}
function filters(){return{project_id:$('projectSelect').value?Number($('projectSelect').value):undefined,status:$('statusFilter').value||undefined,priority:$('priorityFilter').value||undefined,search:$('searchInput').value.trim()||undefined};}
function persist(){try{tk.setState('filters',filters());tk.setState('selected_project_id',$('projectSelect').value?Number($('projectSelect').value):null);}catch(e){}}
function arr(d,k){if(Array.isArray(d))return d;if(d&&Array.isArray(d[k]))return d[k];if(d&&Array.isArray(d.items))return d.items;return[];}
function issueCard(it){
  const opts=STATUSES.map(s=>`<option value="${s}" ${s===it.status?'selected':''}>${s}</option>`).join('');
  return `<article data-id="${esc(it.id)}"><h4>${esc(it.title||'Untitled')}</h4><sh-status-badge status="${esc(it.status||'backlog')}"></sh-status-badge> <sh-priority-badge priority="${esc(it.priority||'medium')}"></sh-priority-badge><p>${esc(it.description||'')}</p><p>Assignee: ${esc(it.assignee||it.assignee_name||'Unassigned')}</p><label>Status <select class="qs" data-id="${esc(it.id)}">${opts}</select></label> <button type="button" class="open" data-id="${esc(it.id)}">Open</button> <button type="button" class="edit" data-id="${esc(it.id)}">Edit</button> <button type="button" class="del" data-id="${esc(it.id)}">Delete</button></article>`;
}
function render(){
  const f=issues;
  $('kanbanBoard').innerHTML=STATUSES.map(s=>`<section><h3>${esc(s)}</h3>${f.filter(i=>(i.status||'backlog')===s).map(issueCard).join('')||'<p>Empty</p>'}</section>`).join('');
  $('listTableBody').innerHTML=f.map(i=>`<tr data-id="${esc(i.id)}"><td>${esc(i.title||'')}</td><td><sh-status-badge status="${esc(i.status||'backlog')}"></sh-status-badge></td><td><sh-priority-badge priority="${esc(i.priority||'medium')}"></sh-priority-badge></td><td>${esc(i.assignee||i.assignee_name||'')}</td><td>${esc(i.description||'')}</td></tr>`).join('')||'<tr><td colspan="5">No issues</td></tr>';
  document.querySelectorAll('.qs').forEach(el=>el.addEventListener('change',async()=>{const r=await tk.call('update_issue',{id:Number(el.dataset.id),status:el.value});if(r.ok){toast('Issue updated');tk.emit('issue:changed',{});}else toast(r.error||'Update failed');}));
  document.querySelectorAll('.open').forEach(b=>b.addEventListener('click',()=>openDrawer(b.dataset.id)));
  document.querySelectorAll('.edit').forEach(b=>b.addEventListener('click',()=>openIssue(b.dataset.id)));
  document.querySelectorAll('.del').forEach(b=>b.addEventListener('click',()=>delIssue(b.dataset.id)));
}
async function loadProjects(){
  const r=await tk.call('list_projects',{}); if(!r.ok){setStatus('Failed to load projects');return;}
  projects=arr(r.data,'projects');
  const cur=$('projectSelect').value;
  $('projectSelect').innerHTML='<option value="">All Projects</option>'+projects.map(p=>`<option value="${esc(p.id)}">${esc(p.name||p.key||p.id)}</option>`).join('');
  $('projectSelect').value=cur;
  $('issueProject').innerHTML='<option value="">No project</option>'+projects.map(p=>`<option value="${esc(p.id)}">${esc(p.name||p.key||p.id)}</option>`).join('');
}
async function loadIssues(){
  setStatus('Loading issues…');
  const r=await tk.call('list_issues',filters());
  if(!r.ok){setStatus('Failed to load issues');toast(r.error||'Load failed');return;}
  issues=arr(r.data,'issues'); render(); setStatus(issues.length+' issue(s)');
}
async function reload(){await loadProjects();await loadIssues();}
function openIssue(id){
  const it=issues.find(i=>String(i.id)===String(id));
  $('issueForm').reset(); $('issueId').value=it?it.id:''; $('issueModalTitle').textContent=it?'Edit Issue':'Create Issue';
  if(it){$('issueTitle').value=it.title||'';$('issueDescription').value=it.description||'';$('issueStatus').value=it.status||'backlog';$('issuePriority').value=it.priority||'medium';$('issueAssignee').value=it.assignee||it.assignee_name||'';$('issueProject').value=it.project_id||'';}
  $('issueModal').hidden=false;
}
async function delIssue(id){
  if(!confirm('Delete this issue?'))return;
  const r=await tk.call('delete_issue',{id:Number(id)});
  if(r.ok){toast('Issue deleted');tk.emit('issue:changed',{});$('drawer').hidden=true;await loadIssues();}else toast(r.error||'Delete failed');
}
async function openDrawer(id){
  const it=issues.find(i=>String(i.id)===String(id)); if(!it)return; currentIssue=it;
  $('drawerTitle').textContent=it.title||'Issue';
  $('drawerBody').innerHTML=`<p>${esc(it.description||'')}</p><p>Status: <sh-status-badge status="${esc(it.status||'backlog')}"></sh-status-badge></p><p>Priority: <sh-priority-badge priority="${esc(it.priority||'medium')}"></sh-priority-badge></p><p>Assignee: ${esc(it.assignee||it.assignee_name||'')}</p>`;
  $('drawer').hidden=false;
  const r=await tk.call('list_comments',{issue_id:Number(id)});
  const cs=r.ok?arr(r.data,'comments'):[];
  $('commentsList').innerHTML=cs.map(c=>`<li>${esc(c.body||c.text||'')}</li>`).join('')||'<li>No comments</li>';
}
async function init(){
  try{const sp=tk.getState('selected_project_id');if(sp)$('projectSelect').value=sp;const saved=tk.getState('filters');if(saved){if(saved.project_id)$('projectSelect').value=saved.project_id;if(saved.status)$('statusFilter').value=saved.status;if(saved.priority)$('priorityFilter').value=saved.priority;if(saved.search)$('searchInput').value=saved.search;}}catch(e){}
  const me=await tk.call('get_me',{});
  if(!me.ok||!(me.data&&me.data.user)){tk.navigate('auth');return;}
  await reload();
}
$('analyticsBtn').addEventListener('click',()=>tk.navigate('analytics'));
$('createProjectBtn').addEventListener('click',()=>{$('projectForm').reset();$('projectId').value='';$('projectModalTitle').textContent='Create Project';$('projectModal').hidden=false;});
$('closeProjectModal').addEventListener('click',()=>$('projectModal').hidden=true);
$('editProjectBtn').addEventListener('click',()=>{const p=projects.find(x=>String(x.id)===$('projectSelect').value);if(!p){toast('Select a project');return;}$('projectId').value=p.id;$('projectName').value=p.name||'';$('projectKey').value=p.key||'';$('projectDescription').value=p.description||'';$('projectModalTitle').textContent='Edit Project';$('projectModal').hidden=false;});
$('deleteProjectBtn').addEventListener('click',async()=>{const id=$('projectSelect').value;if(!id){toast('Select a project');return;}if(!confirm('Delete project?'))return;const r=await tk.call('delete_project',{id:Number(id),mode:'delete'});if(r.ok){toast('Project deleted');tk.emit('project:changed',{});await reload();}else toast(r.error||'Delete failed');});
$('projectForm').addEventListener('submit',async e=>{e.preventDefault();const id=$('projectId').value;const payload={name:$('projectName').value.trim(),key:$('projectKey').value.trim(),description:$('projectDescription').value.trim()};const r=id?await tk.call('update_project',{id:Number(id),...payload}):await tk.call('create_project',payload);if(r.ok){$('projectModal').hidden=true;toast('Project saved');tk.emit('project:changed',{});await reload();}else toast(r.error||'Save failed');});
$('createIssueBtn').addEventListener('click',()=>openIssue(null));
$('closeIssueModal').addEventListener('click',()=>$('issueModal').hidden=true);
$('issueForm').addEventListener('submit',async e=>{e.preventDefault();const id=$('issueId').value;const payload={title:$('issueTitle').value.trim(),description:$('issueDescription').value.trim(),status:$('issueStatus').value,priority:$('issuePriority').value,assignee:$('issueAssignee').value.trim(),project_id:$('issueProject').value?Number($('issueProject').value):undefined};if(!payload.title){toast('Title required');return;}const r=id?await tk.call('update_issue',{id:Number(id),...payload}):await tk.call('create_issue',payload);if(r.ok){$('issueModal').hidden=true;toast('Issue saved');tk.emit('issue:changed',{});await loadIssues();}else toast(r.error||'Save failed');});
$('closeDrawer').addEventListener('click',()=>$('drawer').hidden=true);
$('drawerEdit').addEventListener('click',()=>{if(currentIssue)openIssue(currentIssue.id);});
$('drawerDelete').addEventListener('click',()=>{if(currentIssue)delIssue(currentIssue.id);});
$('commentForm').addEventListener('submit',async e=>{e.preventDefault();if(!currentIssue)return;const r=await tk.call('create_comment',{issue_id:Number(currentIssue.id),body:$('commentBody').value.trim()});if(r.ok){$('commentBody').value='';toast('Comment added');tk.emit('comment:changed',{});openDrawer(currentIssue.id);}else toast(r.error||'Comment failed');});
['projectSelect','statusFilter','priorityFilter'].forEach(id=>$(id).addEventListener('change',()=>{persist();loadIssues();}));
$('searchInput').addEventListener('input',()=>{persist();loadIssues();});
$('kanbanBtn').addEventListener('click',()=>{view='kanban';$('boardView').hidden=false;$('listView').hidden=true;});
$('listBtn').addEventListener('click',()=>{view='list';$('boardView').hidden=true;$('listView').hidden=false;});
tk.on('auth:changed',async()=>{const r=await tk.call('logout',{});tk.navigate('auth');});
tk.on('project:changed',()=>reload());
tk.on('issue:changed',()=>loadIssues());
tk.on('comment:changed',()=>{if(currentIssue)openDrawer(currentIssue.id);});
init();
