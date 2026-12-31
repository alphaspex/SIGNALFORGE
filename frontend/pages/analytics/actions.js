function esc(v){return String(v==null?'':v).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function num(v){var n=Number(v);return isFinite(n)?n:0;}
function pct(v){var n=num(v);if(n<=1&&n>=0&&String(v).indexOf('.')>=0)n=n*100;return Math.max(0,Math.min(100,Math.round(n)));}
function setMsg(t){var e=document.getElementById('statusMsg');if(e)e.textContent=t;}
function barRow(label,val,max,color){
  var p=max>0?Math.round(num(val)/max*100):0;
  return '<div><div style="display:flex;justify-content:space-between;gap:8px"><span>'+esc(label)+'</span><sh-badge>'+esc(val)+'</sh-badge></div><div style="height:8px;background:var(--sh-surface-2);border-radius:8px;overflow:hidden;margin-top:4px"><div style="height:100%;width:'+p+'%;background:'+color+'"></div></div></div>';
}
function renderBars(id,obj,color){
  var el=document.getElementById(id);if(!el)return;
  obj=obj&&typeof obj==='object'?obj:{};
  var keys=Object.keys(obj);var max=0;keys.forEach(function(k){max=Math.max(max,num(obj[k]));});
  el.innerHTML=keys.length?keys.map(function(k){return barRow(k,obj[k],max,color);}).join(''):'<p style="color:var(--sh-muted);margin:0">No data</p>';
}
function renderProjects(list){
  var tb=document.getElementById('projectRows');if(!tb)return;
  if(!Array.isArray(list)||!list.length){tb.innerHTML='<tr><td colspan="4" style="padding:8px;color:var(--sh-muted)">No projects</td></tr>';return;}
  tb.innerHTML=list.map(function(p){
    p=p||{};var name=p.project_name||p.name||p.project||p.project_id||'Project';
    var total=p.total!=null?p.total:(p.total_issues!=null?p.total_issues:0);
    var done=p.done!=null?p.done:(p.completed!=null?p.completed:(p.done_issues!=null?p.done_issues:0));
    var pc=p.percentage!=null?p.percentage:(p.completion!=null?p.completion:(p.completion_percentage!=null?p.completion_percentage:(total?done/total*100:0)));
    pc=pct(pc);
    return '<tr><td style="padding:8px;border-bottom:1px solid var(--sh-border)">'+esc(name)+'</td><td style="padding:8px;border-bottom:1px solid var(--sh-border)">'+esc(total)+'</td><td style="padding:8px;border-bottom:1px solid var(--sh-border)">'+esc(done)+'</td><td style="padding:8px;border-bottom:1px solid var(--sh-border)"><div style="display:flex;align-items:center;gap:8px"><div style="flex:1;height:8px;background:var(--sh-surface-2);border-radius:8px;overflow:hidden"><div style="height:100%;width:'+pc+'%;background:var(--sh-accent)"></div></div><sh-badge>'+pc+'%</sh-badge></div></td></tr>';
  }).join('');
}
function renderActivity(list){
  var el=document.getElementById('activityList');if(!el)return;
  if(!Array.isArray(list)||!list.length){el.innerHTML='<p style="color:var(--sh-muted);margin:0">No recent activity</p>';return;}
  el.innerHTML=list.map(function(a){
    a=a||{};var actor=a.actor_name||a.actor||a.user_name||a.user||a.created_by||'';
    var action=a.action||a.event||a.type||a.description||'Activity';
    var val=a.new_value||a.value||a.values||a.details||a.summary||'';
    if(val&&typeof val==='object')val=JSON.stringify(val);
    var ts=a.timestamp||a.created_at||a.time||'';
    return '<div style="border-left:3px solid var(--sh-accent);padding:6px 10px;background:var(--sh-surface-2);border-radius:var(--sh-radius-sm)"><div><strong>'+esc(actor?actor+' · ':'')+esc(action)+'</strong></div>'+(val?'<div style="color:var(--sh-muted)">'+esc(val)+'</div>':'')+(ts?'<div style="color:var(--sh-muted);font-size:12px">'+esc(ts)+'</div>':'')+'</div>';
  }).join('');
}
async function loadAll(){
  setMsg('Loading…');
  var me=await tk.call('auth_me',{});
  if(!me||!me.ok){tk.navigate('auth');return;}
  var dash=await tk.call('dashboard_summary',{});
  var act=await tk.call('activity_list',{limit:20,offset:0});
  if(!dash||!dash.ok){setMsg('Failed to load dashboard');return;}
  var d=dash.data||{};
  document.getElementById('kpiIssues').textContent=d.total_issues!=null?d.total_issues:'—';
  document.getElementById('kpiProjects').textContent=d.total_projects!=null?d.total_projects:'—';
  var overall=d.completion_percentage!=null?d.completion_percentage:(d.overall_completion!=null?d.overall_completion:(d.completion!=null?d.completion:(d.overall_completion_percentage!=null?d.overall_completion_percentage:null)));
  var oc=document.getElementById('kpiCompletion');var ob=document.getElementById('overallBar');
  if(overall!=null){var p=pct(overall);oc.textContent=p+'%';if(ob)ob.style.width=p+'%';}else{oc.textContent='—';if(ob)ob.style.width='0%';}
  renderBars('statusBars',d.totals_by_status,'var(--sh-accent)');
  renderBars('priorityBars',d.counts_by_priority,'var(--sh-warning)');
  renderProjects(d.completion_percentage_per_project);
  var acts=(act&&act.ok&&act.data&&Array.isArray(act.data.activities)&&act.data.activities.length)?act.data.activities:d.recent_activity;
  renderActivity(acts);
  setMsg('Updated');
  tk.emit('analytics_loaded',{});
}
document.getElementById('refreshBtn').addEventListener('click',function(){tk.emit('refresh_analytics',{});loadAll();});
var nav=document.getElementById('mainNav');
if(nav){
  nav.addEventListener('logout',async function(){await tk.call('auth_logout',{});tk.navigate('auth');});
  nav.addEventListener('navigate',function(e){var s=e&&e.detail&&(e.detail.page||e.detail.to||e.detail.slug||e.detail.route);if(s)tk.navigate(s);});
}
tk.on('auth-changed',function(){loadAll();});
tk.on('issue-changed',function(){loadAll();});
tk.on('project-changed',function(){loadAll();});
tk.on('navigate',function(e){var s=e&&e.detail&&(e.detail.page||e.detail.to||e.detail.slug||e.detail.route);if(s&&s!=='analytics')tk.navigate(s);});
tk.on('toast-show',function(e){var m=e&&e.detail&&(e.detail.message||e.detail.text||e.detail.msg);if(m)setMsg(String(m));});
loadAll();
