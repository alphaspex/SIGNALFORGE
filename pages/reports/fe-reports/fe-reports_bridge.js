// >>> wire
function wire(ctx) { return (
(ctx) => { const s={actor_role:'string?',report_id:'string?',title:'string?',module_id:'string?',config_value:'string?',status:'string?'}; ctx.endpoint('listReports','/api/reports',s,'reports-list',{method:'GET'}); ctx.endpoint('createReport','/api/reports',s,'reports-create',{method:'POST'}); ctx.endpoint('generateReport','/api/reports/generate',s,'reports-generate',{method:'POST'}); ctx.route('REPORTS_LOAD','listReports'); ctx.route('REPORT_CREATE_REQUEST','createReport'); ctx.route('REPORT_GENERATE_REQUEST','generateReport'); ctx.declareFlow('loadReports',['listReports']); ctx.declareFlow('createReportFlow',['createReport']); ctx.declareFlow('generateReportFlow',['generateReport']); }
)(ctx); }
// <<< wire
