(function(){
'use strict';
var tk=window.tk||{};window.tk=tk;
var ROUTES={
'list_tasks':{method:'GET',path:'/api/projects/:id/tasks'},
'create_task':{method:'POST',path:'/api/projects/:id/tasks'},
'update_task':{method:'PATCH',path:'/api/tasks/:id'},
'delete_task':{method:'DELETE',path:'/api/tasks/:id'},
'list_comments':{method:'GET',path:'/api/tasks/:id/comments'},
'create_comment':{method:'POST',path:'/api/tasks/:id/comments'},
'list_projects':{method:'GET',path:'/api/projects'},
'list_users':{method:'GET',path:'/api/users'},
'get_me':{method:'GET',path:'/api/me'},
'health':{method:'GET',path:'/health'}
};
function token(){try{if(typeof tk.getState==='function'){var t=tk.getState('auth_token');if(t)return t;}}catch(e){}try{return localStorage.getItem('tk_auth_token')||'';}catch(e){return '';}}
function base(){try{if(typeof tk.getApiBaseUrl==='function')return tk.getApiBaseUrl()||'';}catch(e){}try{if(typeof tk.getState==='function')return tk.getState('api_base_url')||'';}catch(e){}return '';}
async function request(routeId,opts){
 opts=opts||{};var r=ROUTES[routeId];if(!r)throw new Error('Unknown route: '+routeId);
 var path=r.path.replace(':id',encodeURIComponent(opts.params&&opts.params.id!=null?opts.params.id:''));
 if(opts.query){var q=new URLSearchParams();Object.keys(opts.query).forEach(function(k){var v=opts.query[k];if(v!==undefined&&v!==null&&v!=='')q.append(k,v);});var s=q.toString();if(s)path+='?'+s;}
 var options={method:r.method,headers:{}};var hasBody=opts.body!==null&&opts.body!==undefined&&['POST','PATCH','DELETE'].indexOf(r.method)>-1;
 if(hasBody){options.headers['Content-Type']='application/json';options.body=JSON.stringify(opts.body);}
 var t=token();if(t)options.headers.Authorization='Bearer '+t;
 if(opts.headers)Object.assign(options.headers,opts.headers);
 if(typeof tk.apiFetch==='function')return tk.apiFetch(path,options);
 var res=await fetch(base().replace(/\/$/,'')+path,options);
 if(res.status===204)return null;
 var text=await res.text();var data=null;if(text){try{data=JSON.parse(text);}catch(e){data=text;}}
 if(!res.ok){var msg=(data&&data.error)||(data&&data.message)||res.statusText||('HTTP '+res.status);var err=new Error(msg);err.status=res.status;err.statusCode=res.status;err.data=data;err.message=msg;throw err;}
 return data;
}
var api={request:request,
list_tasks:function(opts){return request('list_tasks',opts);},
create_task:function(opts){return request('create_task',opts);},
update_task:function(opts){return request('update_task',opts);},
delete_task:function(opts){return request('delete_task',opts);},
list_comments:function(opts){return request('list_comments',opts);},
create_comment:function(opts){return request('create_comment',opts);},
list_projects:function(opts){return request('list_projects',opts);},
list_users:function(opts){return request('list_users',opts);},
get_me:function(opts){return request('get_me',opts);},
health:function(opts){return request('health',opts);}
};
window.TasksBridge=api;window.tkBridge=window.tkBridge||api;tk.TasksBridge=api;
function reg(name,method,path,schema){try{if(typeof tk.registerEndpoint==='function')tk.registerEndpoint(name,{method:method,path:path,route_id:name,schema:schema});}catch(e){}try{if(typeof tk.registerRoute==='function')tk.registerRoute(name,name);}catch(e){}}
reg('list_tasks','GET','/api/projects/:id/tasks',{authorization:"string?",id:"string?",project_id:"string?",query:"dict?",body:"dict?"});
reg('create_task','POST','/api/projects/:id/tasks',{authorization:"string?",id:"string?",project_id:"string?",query:"dict?",body:"dict?"});
reg('update_task','PATCH','/api/tasks/:id',{authorization:"string?",id:"string?",task_id:"string?",body:"dict?"});
reg('delete_task','DELETE','/api/tasks/:id',{authorization:"string?",id:"string?",task_id:"string?",body:"dict?"});
reg('list_comments','GET','/api/tasks/:id/comments',{authorization:"string?",id:"string",body:"string?"});
reg('create_comment','POST','/api/tasks/:id/comments',{authorization:"string?",id:"string",body:"string?"});
reg('list_projects','GET','/api/projects',{authorization:"string?"});
reg('list_users','GET','/api/users',{authorization:"string?",token:"string?"});
reg('get_me','GET','/api/me',{authorization:"string?",token:"string?"});
reg('health','GET','/health',{});
})();
