// >>> wire
function wire(ctx) { return (
(ctx) => { ctx.endpoint('signupApi','/api/auth/signup',{action:'string',email:'string',name:'string',password:'string'},'auth-signup',{method:'POST',defaults:{action:'signup'}}); ctx.endpoint('loginApi','/api/auth/login',{action:'string',email:'string',name:'string',password:'string'},'auth-login',{method:'POST',defaults:{action:'login',name:''}}); ctx.route('AUTH_SIGNUP_REQUEST','signupApi'); ctx.route('AUTH_LOGIN_REQUEST','loginApi'); }
)(ctx); }
// <<< wire
