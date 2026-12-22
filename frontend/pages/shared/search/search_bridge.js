// >>> wire
function wire(ctx) { return (
(ctx) => { ctx.validate([{field:'location',type:'string',trim:true,maxLength:100,allowEmpty:true},{field:'category',type:'string',trim:true,maxLength:100,allowEmpty:true},{field:'maxPrice',type:'number',min:0,max:1000000,coerce:true,allowEmpty:true}]); ctx.endpoint('listServices','/services',{category:'string',location:'string',maxPrice:'number'},'list_services',{method:'GET'}); ctx.route('SEARCH_REQUESTED','listServices'); ctx.declareFlow({name:'searchServices',steps:['SEARCH_REQUESTED','listServices','SEARCH_RESULTS_LOADED','SEARCH_ERROR'],comment:'Sanitize SEARCH_REQUESTED (trim location/category strings, coerce/validate maxPrice as number >=0, omit empty/all category and empty location, never send string maxPrice or undefined/null fields), GET /services via list_services, normalize success to SEARCH_RESULTS_LOADED {results:array default []}, errors to SEARCH_ERROR {error:string}'}); }
)(ctx); }
// <<< wire
