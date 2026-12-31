const $=id=>document.getElementById(id);
let projects=[],issues=[],currentIssue=null,pendingDelete=null;
const STATUSES=['backlog','in_progress','review','done'];
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function toast(message,type){tk.emit('toast:show',{message:message,type:type||'info'});}
function refresh(){tk.emit('issues:refresh',{});tk.emit('activity:refresh',{});}
function showModal(id,name){$(id).hidden=false;tk.emit('modal:open',{modal:name});}
function hideModal(id,name){$(id).hidden=true;tk.emit('modal:close',{modal:name});}
function err(res,fallback){toast((res&&res.error)||fallback||'Request failed','error');}
async function loadUser(){const res=await tk.call('getCurrentUser',{});if(!res.ok||!res.data||!res.data.user){tk.navigate('auth');return false;}return true;}
async function loadProjects(){const res=await tk.call('listProjects',{});if(!res.ok){err(res,'Failed to load projects');return;}projects=res.data.projects||[];renderProjects();}
function renderProjects(){const sel=$('projectSelect'),ip=$('issueProject'),cur=sel.value;sel.innerHTML=projects.map(p=>'<option value="'+esc(p.id)+'">'+esc(p.name||p.key||p.id)+'</option>').join('');ip.innerHTML=sel.innerHTML;if(cur&&projects.some(p=>String(p.id)===cur))sel.value=cur;ip.value=sel.value;}
function filters(){const f={};const pid=$('projectSelect').value;if(pid)f.project_id=pid;const s=$('filterStatus').value;if(s)f.status=s;const pr=$('filterPriority').value;if(pr)f.priority=pr;const q=$('searchInput').value.trim();if(q)f.search=q;return f;}
async function loadIssues(){$('loadingMsg').hidden=false;const res=await tk.call('listIssues',filters());$('loadingMsg').hidden=true;if(!res.ok){err(res,'Failed to load issues');return;}issues=res.data.issues||[];renderIssues();}
function badge(v){return v?'<sh-badge kind="status" label="'+esc(v)+'"></sh-badge> '+esc(v):'';}
function renderIssues(){STATUSES.forEach(st=>{const list=issues.filter(i=>i.status===st);$('count-'+st).textContent=list.length;$('col-'+st).innerHTML=list.length?list.map(card).join(''):'<p style="color:var(--sh-muted)">No issues</p>';});$('emptyMsg').hidden=issues.length>0;}
function card(i){const opts=STATUSES.map(s=>'<option value="'+s+'"'+(s===i.status?' selected':'')+'>'+s+'</option>').join('');return '<article class="card"><h3>'+esc(i.title)+'</h3><div>'+badge(i.status)+' '+badge(i.priority)+'</div><p>'+esc(i.description||'')+'</p><p>'+esc(i.assignee||'')+'</p><label>Move <select data-status-for="'+esc(i.id)+'">'+opts+'</select></label><div style="display:flex;gap:6px;margin-top:8px;"><button type="button" data-view="'+esc(i.id)+'">View</button><button type="button" data-edit="'+esc(i.id)+'">Edit</button><button type="button" data-del="'+esc(i.id)+'">Delete</button></div></article>';}
function findIssue(id){return issues.find(i=>String(i.id)===String(id));}
function openProject(p){$('projIdHidden').value=p?p.id:'';$('projName').value=p?p.name||'':'';$('projKey').value=p?p.key||'':'';$('projDesc').value=p?p.description||'':'';showModal('projectModalWrap','project');}
function openIssue(i){$('issueIdHidden').value=i?i.id:'';$('issueTitle').value=i?i.title||'':'';$('issueProject').value=i?i.project_id||$('projectSelect').value:($('projectSelect').value||'');$('issueDesc').value=i?i.description||'':'';$('issueStatus').value=i?i.status||'backlog':'backlog';$('issuePriority').value=i?i.priority||'medium':'medium';$('issueAssignee').value=i?i.assignee||'';showModal('issueModalWrap','issue');}
async function openDetail(i){currentIssue=i;$('detailDrawer').hidden=false;$('detailTitle').textContent=i.title||'';$('detailMeta').textContent=(i.status||'')+' · '+(i.priority||'')+' · '+(i.assignee||'');$('detailDesc').textContent=i.description||'';$('detailComments').innerHTML='Loading comments…';const res=await tk.call('listComments',{issue_id:i.id});if(!res.ok){err(res,'Failed to load comments');$('detailComments').innerHTML='';return;}const cs=res.data.comments||[];$('detailComments').innerHTML=cs.length?cs.map(c=>'<p><strong>'+esc(c.author||c.user||'')+'</strong> '+esc(c.body||c.text||'')+'</p>').join(''):'<p>No comments yet.</p>';}
function askConfirm(text,action){pendingDelete=action;$('confirmText').textContent=text;showModal('confirmModalWrap','confirm');}
async function init(){if(!await loadUser())return;await loadProjects();await loadIssues();}
$('projectSelect').addEventListener('change',e=>{tk.emit('project:selected',{project_id:e.target.value});loadIssues();});
$('filterStatus').addEventListener('change',loadIssues);$('filterPriority').addEventListener('change',loadIssues);
let searchTimer=null;$('searchInput').addEventListener('input',()=>{clearTimeout(searchTimer);searchTimer=setTimeout(loadIssues,300);});
$('btnNewProject').addEventListener('click',()=>openProject(null));
$('btnEditProject').addEventListener('click',()=>{const p=projects.find(x=>String(x.id)===$('projectSelect').value);if(p)openProject(p);else toast('Select a project first','error');});
$('btnDeleteProject').addEventListener('click',()=>{const id=$('projectSelect').value;if(!id)return toast('Select a project first','error');askConfirm('Delete this project?',async()=>{const r=await tk.call('deleteProject',{id:id});if(!r.ok)return err(r,'Delete failed');toast('Project deleted','success');await loadProjects();refresh();});});
$('btnCloseProjectModal').addEventListener('click',()=>hideModal('projectModalWrap','project'));
$('projectForm').addEventListener('submit',async e=>{e.preventDefault();const id=$('projIdHidden').value;const payload={name:$('projName').value.trim(),key:$('projKey').value.trim(),description:$('projDesc').value.trim()};const res=id?await tk.call('updateProject',Object.assign({id:id},payload)):await tk.call('createProject',payload);if(!res.ok)return err(res,'Save failed');hideModal('projectModalWrap','project');toast('Project saved','success');await loadProjects();if(res.data&&res.data.project)$('projectSelect').value=res.data.project.id;refresh();loadIssues();});
$('btnNewIssue').addEventListener('click',()=>openIssue(null));
$('btnCloseIssueModal').addEventListener('click',()=>hideModal('issueModalWrap','issue'));
$('issueForm').addEventListener('submit',async e=>{e.preventDefault();const id=$('issueIdHidden').value;const payload={title:$('issueTitle').value.trim(),project_id:$('issueProject').value,description:$('issueDesc').value.trim(),status:$('issueStatus').value,priority:$('issuePriority').value,assignee:$('issueAssignee').value.trim()};if(!payload.project_id)return toast('Select a project','error');const res=id?await tk.call('updateIssue',Object.assign({id:id},payload)):await tk.call('createIssue',payload);if(!res.ok)return err(res,'Save failed');hideModal('issueModalWrap','issue');toast('Issue saved','success');refresh();loadIssues();});
document.addEventListener('change',async e=>{const sel=e.target.closest('[data-status-for]');if(!sel)return;const r=await tk.call('updateIssue',{id:sel.getAttribute('data-status-for'),status:sel.value});if(!r.ok){err(r,'Status update failed');loadIssues();return;}toast('Status updated','success');refresh();loadIssues();});
document.addEventListener('click',e=>{const v=e.target.closest('[data-view]'),ed=e.target.closest('[data-edit]'),d=e.target.closest('[data-del]');if(v)openDetail(findIssue(v.getAttribute('data-view')));if(ed)openIssue(findIssue(ed.getAttribute('data-edit')));if(d){const i=findIssue(d.getAttribute('data-del'));askConfirm('Delete this issue?',async()=>{const r=await tk.call('deleteIssue',{id:i.id});if(!r.ok)return err(r,'Delete failed');toast('Issue deleted','success');$('detailDrawer').hidden=true;refresh();loadIssues();});}});
$('btnCloseDetail').addEventListener('click',()=>{$('detailDrawer').hidden=true;});
$('btnEditIssueDetail').addEventListener('click',()=>{if(currentIssue)openIssue(currentIssue);});
$('btnDeleteIssueDetail').addEventListener('click',()=>{if(!currentIssue)return;const i=currentIssue;askConfirm('Delete this issue?',async()=>{const r=await tk.call('deleteIssue',{id:i.id});if(!r.ok)return err(r,'Delete failed');toast('Issue deleted','success');$('detailDrawer').hidden=true;refresh();loadIssues();});});
$('commentForm').addEventListener('submit',async e=>{e.preventDefault();if(!currentIssue)return;const body=$('commentBody').value.trim();if(!body)return;const r=await tk.call('createComment',{issue_id:currentIssue.id,body:body});if(!r.ok)return err(r,'Comment failed');$('commentBody').value='';toast('Comment added','success');openDetail(currentIssue);refresh();});
$('btnConfirmNo').addEventListener('click',()=>{pendingDelete=null;hideModal('confirmModalWrap','confirm');});
$('btnConfirmYes').addEventListener('click',async()=>{hideModal('confirmModalWrap','confirm');if(pendingDelete){const fn=pendingDelete;pendingDelete=null;await fn();}});
$('btnLogout').addEventListener('click',async()=>{await tk.call('logout',{});tk.navigate('auth');});
const linkA=document.getElementById('linkAnalytics');if(linkA)linkA.addEventListener('click',e=>{e.preventDefault();tk.navigate('analytics');});
tk.on('project:selected',p=>{if(p&&p.project_id){$('projectSelect').value=p.project_id;loadIssues();}});
tk.on('issues:refresh',()=>loadIssues());
tk.on('user:loaded',()=>{});
tk.on('auth:changed',p=>{if(p&&p.user===null)tk.navigate('auth');});
tk.on('toast:show',()=>{});
init();
