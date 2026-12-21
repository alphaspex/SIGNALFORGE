// >>> wire
function wire(ctx) { return (
(ctx) => { const schema = {actor_role:'string?', description:'string?', document_id:'string?', file_name:'string?', status:'string?', title:'string?'}; ctx.endpoint('listDocuments','/api/documents',schema,'documents-list',{method:'GET'}); ctx.endpoint('createDocument','/api/documents',schema,'documents-create',{method:'POST'}); ctx.endpoint('updateDocument','/api/documents/:document_id',schema,'documents-update',{method:'PUT'}); ctx.route('DOCUMENTS_LOAD','listDocuments'); ctx.route('DOCUMENT_CREATE_REQUEST','createDocument'); ctx.route('DOCUMENT_UPDATE_REQUEST','updateDocument'); ctx.validate('title','required'); ctx.validate('document_id','required'); ctx.declareFlow('documents_crud',['DOCUMENTS_LOAD','DOCUMENT_CREATE_REQUEST','DOCUMENT_UPDATE_REQUEST']); }
)(ctx); }
// <<< wire
