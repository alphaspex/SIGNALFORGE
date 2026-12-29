let mode='login';
let pending=false;
const form=document.getElementById('loginForm');
const emailEl=document.getElementById('email');
const passwordEl=document.getElementById('password');
const submitBtn=document.getElementById('submitBtn');
const toggleBtn=document.getElementById('toggleBtn');
const errorMsg=document.getElementById('errorMsg');
const modeTitle=document.getElementById('modeTitle');
const toggleText=document.getElementById('toggleText');
function setShared(k,v){try{if(tk.setState){tk.setState(k,v);}else if(tk.setSharedState){tk.setSharedState(k,v);}else if(tk.store&&tk.store.set){tk.store.set(k,v);}else if(tk.shared){tk.shared[k]=v;}}catch(e){}}
function showError(m){errorMsg.textContent=m;errorMsg.hidden=false;}
function clearError(){errorMsg.textContent='';errorMsg.hidden=true;}
function applyMode(){modeTitle.textContent=mode==='login'?'Login':'Register';submitBtn.textContent=mode==='login'?'Login':'Register';toggleBtn.textContent=mode==='login'?'Register':'Login';toggleText.textContent=mode==='login'?'Need an account?':'Already have an account?';passwordEl.setAttribute('autocomplete',mode==='login'?'current-password':'new-password');}
toggleBtn.addEventListener('click',function(){mode=mode==='login'?'register':'login';clearError();applyMode();tk.emit('toggle_mode',{});});
form.addEventListener('submit',async function(ev){ev.preventDefault();if(pending)return;clearError();const email=emailEl.value.trim();const password=passwordEl.value;if(!email||!password){showError('Email and password are required.');return;}if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)){showError('Please enter a valid email address.');return;}pending=true;submitBtn.disabled=true;try{const signal=mode==='login'?'auth_login':'auth_register';const res=await tk.call(signal,{email:email,password:password});if(!res||!res.ok){const msg=(res&&res.error&&(res.error.message||res.error))||'Authentication failed. Please try again.';showError(String(msg));return;}let data=res.data||{};if(data.data&&data.data.token){data=data.data;}setShared('auth_token',data.token);setShared('user_email',data.email);setShared('profile_completed',data.profile_completed);setShared('user_id',data.id);tk.emit('auth:changed',{token:data.token,email:data.email,profile_completed:data.profile_completed});if(mode==='register'){await tk.call('go_set_profile',{});}else if(data.profile_completed){await tk.call('go_home',{});}else{await tk.call('go_set_profile',{});}}catch(e){showError('Authentication failed. Please try again.');}finally{pending=false;submitBtn.disabled=false;}});
applyMode();
