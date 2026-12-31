let projects=[], issues=[], selectedIssue=null, editingId=null, deletingId=null, view='kanban', editingProjectId=null, deletingProjectId=null, deletingKind='issue';
const $=id=>document.getElementById(id);
const STATUSES=['backlog','in_progress','review','done'];
function toast(msg){ try{ tk.emit('toast-show',{message:msg}); }catch(e){} const t=$('toast'); if(t){ t.textContent=msg; } }
function esc(s){ const d=document.createElement('div'); d.textContent=s||''; return d.innerHTML; }
function badge(txt){ const b=document.createElement('sh-badge'); b.textContent=txt||''; return b; }
async function loadProjects(){
  const res=await tk.call('projects_list',{});
  if(!res.ok){ toast('Failed to load projects'); return; }
  projects=res.data.projects||[];
  const sel=$('projectSelect'), psel=$('issueProject');
  sel.innerHTML=''; psel.innerHTML='';
  projects.forEach(p=>{ const o=document.createElement('option'); o.value=p.id; o.textContent=(p.key||'')+' '+(p.name||p.id); sel.appendChild(o); const o2=o.cloneNode(true); psel.appendChild(o2); });
  const saved=tk.getState('selected_project_id');
  if(saved && projects.some(p=>String(p.id)===String(saved))) sel.value=saved;
  if(sel.value){ tk.setState('selected_project_id',sel.value); }
  psel.value=sel.value||'';
}
async function loadIssues(){
  const payload={};
  const pid=$('projectSelect').value; if(pid) payload.project_id=pid;
  const st=$('statusFilter').value; if(st) payload.status=st;
  const pr=$('priorityFilter').value; if(pr) payload.priority=pr;
  const q=$('searchInput').value.trim(); if(q) payload.search=q;
  const res=await tk.call('issues_list',payload);
  if(!res.ok){ toast('Failed to load issues'); return; }
  issues=res.data.issues||[];
  render();
}
function makeCard(issue){
  const card=document.createElement('div');
  card.style.cssText='background:var(--sh-surface);border:1px solid var(--sh-border);border-radius:var(--sh-radius);padding:12px;display:flex;flex-direction:column;gap:8px;cursor:pointer';
  const top=document.createElement('div'); top.style.display='flex'; top.style.gap='6px'; top.style.flexWrap='wrap';
  top.appendChild(badge(issue.status||'')); top.appendChild(badge(issue.priority||''));
  const title=document.createElement('strong'); title.textContent=issue.title||'';
  const desc=document.createElement('p'); desc.textContent=issue.description||'';
  const sel=document.createElement('select');
  STATUSES.forEach(s=>{ const o=document.createElement('option'); o.value=s; o.textContent=s; sel.appendChild(o); });
  sel.value=issue.status||'backlog';
  sel.addEventListener('change',async e=>{ e.stopPropagation(); await quickStatus(issue.id, e.target.value); });
  card.appendChild(top); card.appendChild(title); card.appendChild(desc); card.appendChild(sel);
  card.addEventListener('click',()=>openDrawer(issue));
  return card;
}
async function quickStatus(id,status){
  const res=await tk.call('issues_update',{id:id,status:status});
  if(!res.ok){ toast('Update failed'); return; }
  tk.emit('issue-changed',{id:id,status:status});
  toast('Issue updated');
  await loadIssues();
}
function render(){
  const k=$('kanban'), l=$('listView');
  k.innerHTML=''; l.innerHTML='';
  if(view==='kanban'){
    k.style.display='grid'; l.style.display='none';
    STATUSES.forEach(st=>{
      const col=document.createElement('div'); col.style.display='flex'; col.style.flexDirection='column'; col.style.gap='8px';
      const h=document.createElement('h4'); h.textContent=st; col.appendChild(h);
      issues.filter(i=>i.status===st).forEach(i=>col.appendChild(makeCard(i)));
      k.appendChild(col);
    });
  } else {
    k.style.display='none'; l.style.display='flex';
    issues.forEach(i=>l.appendChild(makeCard(i)));
  }
}
function openModal(id){ const m=$(id); if(m){ m.style.display='block'; if(m.showModal) m.showModal(); m.setAttribute('open',''); } }
function closeModal(id){ const m=$(id); if(m){ m.style.display='none'; m.removeAttribute('open'); } }
function fillProjectSelects(){ const psel=$('issueProject'); if(psel) psel.value=$('projectSelect').value||psel.value; }
async function openDrawer(issue){
  selectedIssue=issue;
  tk.emit('issue_selected',{id:issue.id});
  $('dTitle').textContent=issue.title||''; $('dDesc').textContent=issue.description||'';
  $('dStatus').textContent=issue.status||''; $('dPriority').textContent=issue.priority||'';
  $('dAssignee').textContent=issue.assignee_id||''; $('dProject').textContent=issue.project_id||'';
  $('drawer').style.display='flex';
  const cRes=await tk.call('comments_list',{issue_id:issue.id});
  const cl=$('commentsList'); cl.innerHTML='';
  if(cRes.ok){ (cRes.data.comments||[]).forEach(c=>{ const d=document.createElement('div'); d.textContent=c.body||''; cl.appendChild(d); }); }
  const aRes=await tk.call('activity_list',{issue_id:issue.id,limit:20,offset:0});
  const al=$('activityList'); al.innerHTML='';
  if(aRes.ok){ (aRes.data.activities||[]).forEach(a=>{ const d=document.createElement('div'); d.textContent=a.description||a.action||a.type||JSON.stringify(a); al.appendChild(d); }); }
}
function openIssueModal(issue){
  editingId=issue?issue.id:null;
  $('issueTitle').value=issue?issue.title||'':'';
  $('issueDesc').value=issue?issue.description||'':'';
  $('issueStatus').value=issue?issue.status||'backlog':'backlog';
  $('issuePriority').value=issue?issue.priority||'medium':'medium';
  $('issueAssignee').value=issue?issue.assignee_id||'':'';
  $('issueProject').value=issue?issue.project_id||$('projectSelect').value:$('projectSelect').value;
  openModal('issueModal');
}
async function init(){
  const me=await tk.call('auth_me',{});
  if(!me.ok){ tk.navigate('auth'); return; }
  tk.emit('auth-changed', me.data.current_user||{});
  await loadProjects();
  await loadIssues();
}
$('mainNav').addEventListener('logout',async()=>{
  await tk.call('auth_logout',{});
  tk.emit('auth-changed',null);
  tk.emit('logout_done',{});
  tk.navigate('auth');
});
$('mainNav').addEventListener('navigate',e=>{ const to=e.detail&&e.detail.to; if(to) tk.navigate(to); });
$('projectSelect').addEventListener('change',async e=>{
  tk.setState('selected_project_id',e.target.value);
  tk.emit('project-changed',{id:e.target.value});
  tk.emit('project_selected',{id:e.target.value});
  await loadIssues();
});
$('btnNewProject').addEventListener('click',()=>{ editingProjectId=null; $('projKey').value=''; $('projName').value=''; $('projDesc').value=''; tk.emit('open_create_project',{}); openModal('projectModal'); });
const btnEditProj=document.createElement('button'); btnEditProj.textContent='Edit Project'; btnEditProj.addEventListener('click',()=>{ const p=projects.find(x=>String(x.id)===String($('projectSelect').value)); if(!p) return; editingProjectId=p.id; $('projKey').value=p.key||''; $('projName').value=p.name||''; $('projDesc').value=p.description||''; openModal('projectModal'); }); $('btnNewProject').after(btnEditProj);
const btnDelProj=document.createElement('button'); btnDelProj.textContent='Delete Project'; btnDelProj.addEventListener('click',()=>{ const id=$('projectSelect').value; if(!id) return; deletingKind='project'; deletingId=null; deletingProjectId=id; openModal('deleteModal'); }); btnEditProj.after(btnDelProj);
$('btnCloseProject').addEventListener('click',()=>closeModal('projectModal'));
$('btnSaveProject').addEventListener('click',async()=>{
  const payload={key:$('projKey').value.trim(),name:$('projName').value.trim(),description:$('projDesc').value.trim()};
  let res;
  if(editingProjectId){ payload.id=editingProjectId; res=await tk.call('projects_update',payload); }
  else { res=await tk.call('projects_create',payload); }
  if(!res.ok){ toast('Save project failed'); return; }
  closeModal('projectModal'); toast(editingProjectId?'Project updated':'Project created');
  const savedId=editingProjectId;
  editingProjectId=null;
  await loadProjects();
  const p=res.data.project; const pid=(p&&p.id)||savedId;
  if(pid){ $('projectSelect').value=pid; tk.setState('selected_project_id',pid); tk.emit('project-changed',{id:pid}); }
  await loadIssues();
});
['searchInput','statusFilter','priorityFilter'].forEach(id=>{
  $(id).addEventListener('input',async()=>{ tk.emit('filter_changed',{}); await loadIssues(); });
  $(id).addEventListener('change',async()=>{ tk.emit('filter_changed',{}); await loadIssues(); });
});
$('btnKanban').addEventListener('click',()=>{ view='kanban'; render(); });
$('btnList').addEventListener('click',()=>{ view='list'; render(); });
$('btnNewIssue').addEventListener('click',()=>{ tk.emit('open_create_issue',{}); fillProjectSelects(); openIssueModal(null); });
$('btnCloseIssue').addEventListener('click',()=>closeModal('issueModal'));
$('btnSaveIssue').addEventListener('click',async()=>{
  const payload={title:$('issueTitle').value.trim(),description:$('issueDesc').value.trim(),status:$('issueStatus').value,priority:$('issuePriority').value,assignee_id:$('issueAssignee').value.trim()||undefined,project_id:$('issueProject').value};
  let res;
  if(editingId){ payload.id=editingId; res=await tk.call('issues_update',payload); }
  else { res=await tk.call('issues_create',payload); }
  if(!res.ok){ toast('Save issue failed'); return; }
  closeModal('issueModal'); tk.emit('issue-changed',{}); toast('Issue saved'); await loadIssues();
});
$('btnCloseDrawer').addEventListener('click',()=>{ $('drawer').style.display='none'; tk.emit('close_drawer',{}); });
$('btnEditIssue').addEventListener('click',()=>{ if(selectedIssue){ tk.emit('open_edit_issue',{id:selectedIssue.id}); openIssueModal(selectedIssue); } });
$('btnDeleteIssue').addEventListener('click',()=>{ if(selectedIssue){ deletingKind='issue'; deletingProjectId=null; deletingId=selectedIssue.id; openModal('deleteModal'); } });
$('btnCancelDelete').addEventListener('click',()=>closeModal('deleteModal'));
$('btnConfirmDelete').addEventListener('click',async()=>{
  if(deletingKind==='project'){
    if(!deletingProjectId) return;
    const res=await tk.call('projects_delete',{id:deletingProjectId});
    if(!res.ok){ toast('Delete project failed'); return; }
    closeModal('deleteModal'); const pid=deletingProjectId; deletingProjectId=null; deletingKind='issue'; toast('Project deleted'); tk.emit('project-changed',{id:pid}); await loadProjects(); await loadIssues(); return;
  }
  if(!deletingId) return;
  const res=await tk.call('issues_delete',{id:deletingId});
  if(!res.ok){ toast('Delete failed'); return; }
  closeModal('deleteModal'); $('drawer').style.display='none'; tk.emit('issue-changed',{id:deletingId}); toast('Issue deleted'); deletingId=null; await loadIssues();
});
$('btnAddComment').addEventListener('click',async()=>{
  if(!selectedIssue) return;
  const body=$('commentBody').value.trim(); if(!body) return;
  const res=await tk.call('comments_create',{issue_id:selectedIssue.id,body:body});
  if(!res.ok){ toast('Comment failed'); return; }
  $('commentBody').value=''; toast('Comment added'); await openDrawer(selectedIssue);
});
tk.on('project-changed',async()=>{ await loadIssues(); });
tk.on('issue-changed',async()=>{ await loadIssues(); });
tk.on('auth-changed',u=>{ if(!u) tk.navigate('auth'); });
tk.on('navigate',e=>{ const to=e&&e.to; if(to) tk.navigate(to); });
tk.on('toast-show',e=>{ const t=$('toast'); if(t&&e) t.textContent=e.message||e.text||''; });
init();
