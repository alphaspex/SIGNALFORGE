function toast(msg) {
  tk.emit('toast:show', { message: msg, title: 'Analytics', type: 'error', kind: 'error' });
}
function esc(v) {
  return String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function num(v) { var n = Number(v); return isFinite(n) ? n : 0; }
function renderBars(el, dict) {
  if (!el) return;
  var keys = dict && typeof dict === 'object' ? Object.keys(dict) : [];
  if (!keys.length) { el.innerHTML = '<p style="color:var(--sh-muted);margin:0">No data</p>'; return; }
  var max = 0;
  keys.forEach(function (k) { max = Math.max(max, num(dict[k])); });
  if (!max) max = 1;
  el.innerHTML = keys.map(function (k) {
    var v = num(dict[k]);
    var pct = Math.round((v / max) * 100);
    return '<div><div style="display:flex;justify-content:space-between;font-size:13px"><span>' + esc(k) + '</span><span>' + v + '</span></div>' +
      '<div style="height:8px;background:var(--sh-surface-2);border-radius:99px;overflow:hidden;margin-top:4px"><div style="height:100%;width:' + pct + '%;background:var(--sh-accent)"></div></div></div>';
  }).join('');
}
function projectName(p) { return p && (p.name || p.title || p.project_name || p.project || p.id) || 'Project'; }
function projectTotal(p) { return num(p && (p.total != null ? p.total : (p.total_issues != null ? p.total_issues : p.count))); }
function projectDone(p) { return num(p && (p.done != null ? p.done : (p.completed != null ? p.completed : (p.done_count != null ? p.done_count : p.closed)))); }
function renderProjects(list) {
  var body = document.getElementById('projectsBody');
  if (!body) return;
  if (!Array.isArray(list) || !list.length) { body.innerHTML = '<tr><td colspan="4" style="padding:8px;color:var(--sh-muted)">No projects</td></tr>'; return; }
  body.innerHTML = list.map(function (p) {
    var total = projectTotal(p);
    var done = projectDone(p);
    var pct = p && p.progress != null ? num(p.progress) : (total ? Math.round((done / total) * 100) : 0);
    if (pct <= 1 && p && p.progress != null) pct = Math.round(pct * 100);
    pct = Math.max(0, Math.min(100, pct));
    return '<tr><td style="padding:8px;border-bottom:1px solid var(--sh-border)">' + esc(projectName(p)) + '</td>' +
      '<td style="padding:8px;border-bottom:1px solid var(--sh-border)">' + total + '</td>' +
      '<td style="padding:8px;border-bottom:1px solid var(--sh-border)">' + done + '</td>' +
      '<td style="padding:8px;border-bottom:1px solid var(--sh-border)"><div style="display:flex;align-items:center;gap:8px"><div style="flex:1;height:8px;background:var(--sh-surface-2);border-radius:99px;overflow:hidden"><div style="height:100%;width:' + pct + '%;background:var(--sh-success)"></div></div><span>' + pct + '%</span></div></td></tr>';
  }).join('');
}
function renderActivity(list) {
  var el = document.getElementById('activityList');
  if (!el) return;
  if (!Array.isArray(list) || !list.length) { el.innerHTML = '<p style="color:var(--sh-muted);margin:0">No activity</p>'; return; }
  el.innerHTML = list.map(function (a) {
    var text = (a && (a.text || a.message || a.title || a.description || a.action || a.type)) || 'Activity';
    var when = (a && (a.created_at || a.time || a.at || a.date)) || '';
    var actor = (a && (a.actor || a.user || a.user_name || a.username)) || '';
    return '<div style="display:flex;justify-content:space-between;gap:12px;padding:8px 0;border-bottom:1px solid var(--sh-border)"><span>' + esc(text) + (actor ? ' <span style="color:var(--sh-muted)">by ' + esc(actor) + '</span>' : '') + '</span><span style="color:var(--sh-muted);font-size:12px">' + esc(when) + '</span></div>';
  }).join('');
}
async function load() {
  var meRes = await tk.call('me', {});
  if (!meRes || !meRes.ok) { tk.navigate('auth'); return; }
  var res = await tk.call('get_summary', {});
  var errBox = document.getElementById('summaryError');
  if (!res || !res.ok) {
    if (res && (res.status === 401 || res.status === 403)) { tk.navigate('auth'); return; }
    var msg = (res && res.error && (res.error.message || res.error)) || 'Failed to load analytics';
    if (errBox) { errBox.hidden = false; errBox.textContent = String(msg); }
    toast(String(msg));
    return;
  }
  if (errBox) errBox.hidden = true;
  var d = res.data || {};
  var total = num(d.total_issues);
  var byStatus = d.by_status && typeof d.by_status === 'object' ? d.by_status : {};
  var done = num(byStatus.done != null ? byStatus.done : (byStatus.completed != null ? byStatus.completed : (byStatus.resolved != null ? byStatus.resolved : byStatus.closed)));
  var tEl = document.getElementById('totalIssues');
  var cEl = document.getElementById('completionRate');
  if (tEl) tEl.textContent = String(total);
  if (cEl) cEl.textContent = total ? Math.round((done / total) * 100) + '%' : '0%';
  renderBars(document.getElementById('statusBars'), byStatus);
  renderBars(document.getElementById('priorityBars'), d.by_priority && typeof d.by_priority === 'object' ? d.by_priority : {});
  renderProjects(d.projects);
  renderActivity(d.recent_activity);
}
var refreshBtn = document.getElementById('refreshBtn');
if (refreshBtn) refreshBtn.addEventListener('click', load);
var boardBtn = document.getElementById('boardBtn');
if (boardBtn) boardBtn.addEventListener('click', function () { tk.navigate('board'); });
tk.on('activity:refresh', load);
tk.on('issues:refresh', load);
load();
