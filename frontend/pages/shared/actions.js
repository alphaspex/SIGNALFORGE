(function(){
  var UID_KEY='tk.auth_user_id';
  var DONE_KEY='tk.profile_completed';
  function read(k){ try{ return window.localStorage.getItem(k);}catch(e){return null;} }
  function write(k,v){ try{ if(v===null||v===undefined){window.localStorage.removeItem(k);}else{window.localStorage.setItem(k,String(v));} }catch(e){} }
  function getUserId(){ var v=read(UID_KEY); if(v!==null&&v!==''){ var n=Number(v); return Number.isFinite(n)?n:null; } if(typeof tk!=='undefined'&&tk.state&&tk.state.auth_user_id!=null) return tk.state.auth_user_id; return null; }
  function setUserId(v){ write(UID_KEY,v); try{ if(typeof tk!=='undefined'){ tk.state=tk.state||{}; tk.state.auth_user_id=v; } }catch(e){} }
  function isCompleted(){ var v=read(DONE_KEY); if(v==='1'||v==='true') return true; if(v==='0'||v==='false') return false; if(typeof tk!=='undefined'&&tk.state&&typeof tk.state.profile_completed!=='undefined') return !!tk.state.profile_completed; return false; }
  function setCompleted(v){ write(DONE_KEY,v?'1':'0'); try{ if(typeof tk!=='undefined'){ tk.state=tk.state||{}; tk.state.profile_completed=!!v; } }catch(e){} }
  function go(page){ try{ if(typeof tk!=='undefined'&&typeof tk.navigate==='function'){ tk.navigate(page); return; } }catch(e){} try{ window.location.hash='#/'+page; }catch(e){} }
  function clearAuth(){ setUserId(null); setCompleted(false); }
  try{ if(typeof tk!=='undefined'){ tk.shared=tk.shared||{}; tk.shared.getAuthUserId=getUserId; tk.shared.setAuthUserId=setUserId; tk.shared.isProfileCompleted=isCompleted; tk.shared.setProfileCompleted=setCompleted; tk.shared.go=go; tk.shared.clearAuth=clearAuth; } }catch(e){}
})();
