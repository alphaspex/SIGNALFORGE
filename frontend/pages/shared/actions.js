(function(){
  const state = { current_user:null, selected_project_id:null, toast:null };
  function emit(name, detail){ document.dispatchEvent(new CustomEvent(name,{detail:detail||{},bubbles:true,composed:true})); }
  function showToast(message, kind){ state.toast={message:message,kind:kind||''}; emit('toast:show',{message:message,kind:kind||''}); }
  function setUser(user){ state.current_user=user||null; emit('user:loaded',{user:state.current_user}); emit('auth:changed',{user:state.current_user}); }
  function selectProject(id){ state.selected_project_id=id||null; emit('project:selected',{project_id:state.selected_project_id,id:state.selected_project_id}); }
  function openModal(id,title){ emit('modal:open',{id:id,title:title||''}); }
  function closeModal(id){ emit('modal:close',{id:id||null}); }
  function refreshIssues(){ emit('issues:refresh',{}); }
  function refreshActivity(){ emit('activity:refresh',{}); }
  document.addEventListener('auth:changed',function(e){ if(e.detail&&'user' in e.detail) state.current_user=e.detail.user; if(e.detail&&e.detail.action==='logout'){ state.current_user=null; state.selected_project_id=null; } });
  document.addEventListener('user:loaded',function(e){ if(e.detail) state.current_user=e.detail.user||state.current_user; });
  document.addEventListener('project:selected',function(e){ if(e.detail) state.selected_project_id=e.detail.project_id||e.detail.id||state.selected_project_id; });
  document.addEventListener('toast:show',function(e){ if(e.detail) state.toast=e.detail; });
  const api = { state:state, showToast:showToast, setUser:setUser, selectProject:selectProject, openModal:openModal, closeModal:closeModal, refreshIssues:refreshIssues, refreshActivity:refreshActivity, emit:emit };
  try{ window.TKShared = api; }catch(e){}
  try{ if(typeof tk!=='undefined'&&tk) tk.shared=api; }catch(e){}
})();
