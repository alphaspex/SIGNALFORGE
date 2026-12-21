// >>> wire
function wire(ctx) { return (
(ctx) => { ctx.endpoint('dashboardSummary','/api/dashboard/summary',{actor_role:'string?',query:'string?',status:'string?'},'dashboard-summary',{method:'GET'}); ctx.endpoint('dashboardSearch','/api/dashboard/search',{actor_role:'string?',query:'string?',status:'string?'},'dashboard-search',{method:'GET'}); ctx.route('DASHBOARD_LOAD','dashboardSummary'); ctx.route('DASHBOARD_SEARCH_REQUEST','dashboardSearch'); }
)(ctx); }
// <<< wire
