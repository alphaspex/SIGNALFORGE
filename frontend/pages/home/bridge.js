tk.registerEndpoint('profile-me', '/api/profile/me', {route_id:'profile-me', method:'GET', url:'/api/profile/me'}, 'profile-me', { method: 'GET' });
tk.registerRoute('home-need-profile', 'profile-me');

async function callProfileMe(token) {
  var headers = {};
  if (token) {
    headers.Authorization = 'Bearer ' + token;
  }
  var options = { headers: headers, method: 'GET' };
  if (typeof tk.callEndpoint === 'function') {
    return await tk.callEndpoint('profile-me', {}, options);
  }
  if (typeof tk.call === 'function') {
    return await tk.call('profile-me', {}, options);
  }
  if (typeof tk.request === 'function') {
    return await tk.request('profile-me', {}, options);
  }
  if (typeof tk.invokeEndpoint === 'function') {
    return await tk.invokeEndpoint('profile-me', {}, options);
  }
  if (typeof tk.invoke === 'function') {
    return await tk.invoke('profile-me', {}, options);
  }
  if (typeof tk.fetchEndpoint === 'function') {
    return await tk.fetchEndpoint('profile-me', {}, options);
  }
  throw new Error('No endpoint caller available for profile-me');
}

function deriveProfileCompleted(response) {
  if (!response) return false;
  var body = response.body;
  if (typeof body === 'string') {
    try { body = JSON.parse(body); } catch (e) { return false; }
  }
  if (body && body.profile_completed === true) return true;
  if (body && body.data && body.data.profile_completed === true) return true;
  if (response.profile_completed === true) return true;
  if (response.data && response.data.profile_completed === true) return true;
  return false;
}

tk.listen('home-need-profile', async function (payload) {
  var profile_completed = false;
  try {
    var token = tk.getState('auth_token');
    var response = await callProfileMe(token);
    profile_completed = deriveProfileCompleted(response);
  } catch (e) {
    profile_completed = false;
  }
  tk.emit('home-profile-result', { profile_completed: profile_completed === true });
});
