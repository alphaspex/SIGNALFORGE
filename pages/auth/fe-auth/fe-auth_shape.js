// >>> draw
function draw(ctx) { return (
(ctx) => {
  const css = '.fe-auth-root{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:420px;margin:0 auto;padding:24px;color:#111827;background:#ffffff;border:1px solid #e5e7eb;border-radius:16px;box-sizing:border-box}.fe-auth-root *{box-sizing:border-box}.fe-auth-title{font-size:24px;line-height:1.2;margin:0 0 8px;font-weight:700}.fe-auth-sub{font-size:14px;line-height:1.5;color:#6b7280;margin:0 0 20px}.fe-auth-field{margin:0 0 14px}.fe-auth-label{display:block;font-size:13px;font-weight:600;margin:0 0 6px;color:#374151}.fe-auth-input{width:100%;padding:10px 12px;font-size:15px;border:1px solid #d1d5db;border-radius:10px;background:#ffffff;color:#111827}.fe-auth-input:focus{outline:2px solid #2563eb;outline-offset:1px;border-color:#2563eb}.fe-auth-btn{width:100%;padding:11px 14px;font-size:15px;font-weight:600;border:0;border-radius:10px;background:#111827;color:#ffffff;cursor:pointer;margin-top:4px}.fe-auth-btn-secondary{width:100%;padding:10px 14px;font-size:14px;font-weight:600;border:1px solid #d1d5db;border-radius:10px;background:transparent;color:#111827;cursor:pointer;margin-top:10px}.fe-auth-switch{font-size:14px;color:#6b7280;text-align:center;margin:16px 0 0}.fe-auth-error{display:none;padding:10px 12px;margin:0 0 16px;font-size:14px;line-height:1.4;border-radius:10px;background:#fef2f2;color:#991b1b;border:1px solid #fecaca}.fe-auth-badge{display:inline-block;padding:3px 10px;font-size:12px;font-weight:700;letter-spacing:.02em;border-radius:999px;background:#e0e7ff;color:#3730a3;text-transform:capitalize}.fe-auth-avatar{width:56px;height:56px;border-radius:50%;background:#e5e7eb;color:#374151;display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:700;margin:0 0 14px}.fe-auth-profile-name{font-size:18px;font-weight:700;margin:0 0 4px}.fe-auth-profile-email{font-size:14px;color:#6b7280;margin:0 0 12px;word-break:break-word}@media (prefers-color-scheme:dark){.fe-auth-root{background:#111827;color:#f9fafb;border-color:#374151}.fe-auth-sub,.fe-auth-switch,.fe-auth-profile-email{color:#9ca3af}.fe-auth-label{color:#d1d5db}.fe-auth-input{background:#1f2937;color:#f9fafb;border-color:#4b5563}.fe-auth-btn{background:#f9fafb;color:#111827}.fe-auth-btn-secondary{border-color:#4b5563;color:#f9fafb}.fe-auth-error{background:#450a0a;color:#fecaca;border-color:#7f1d1d}.fe-auth-badge{background:#312e81;color:#c7d2fe}.fe-auth-avatar{background:#374151;color:#e5e7eb}}@media (max-width:480px){.fe-auth-root{padding:18px;border-radius:12px}.fe-auth-title{font-size:21px}}';
  const styleEl = ctx.html('style','fe-auth-style',{},css);
  const root = ctx.html('div','fe-auth-root',{class:'fe-auth-root'});
  root.appendChild(styleEl);
  const errorEl = ctx.html('div','fe-auth-error',{class:'fe-auth-error',role:'alert'});
  root.appendChild(errorEl);
  const loginView = ctx.html('section','fe-auth-login-view',{});
  const loginTitle = ctx.html('h2','fe-auth-login-title',{class:'fe-auth-title'},'Sign in');
  const loginSub = ctx.html('p','fe-auth-login-sub',{class:'fe-auth-sub'},'Enter your details to continue.');
  const leLabel = ctx.html('label','fe-auth-login-email-label',{class:'fe-auth-label','for':'fe-auth-login-email'},'Email');
  const leInput = ctx.html('input','fe-auth-login-email',{class:'fe-auth-input',type:'email',name:'email',autocomplete:'email',placeholder:'you@example.com'});
  const lpLabel = ctx.html('label','fe-auth-login-password-label',{class:'fe-auth-label','for':'fe-auth-login-password'},'Password');
  const lpInput = ctx.html('input','fe-auth-login-password',{class:'fe-auth-input',type:'password',name:'password',autocomplete:'current-password',placeholder:'Password'});
  const loginSubmit = ctx.html('button','fe-auth-login-submit',{class:'fe-auth-btn',type:'button'},'Sign in');
  const loginSwitch = ctx.html('p','fe-auth-login-switch',{class:'fe-auth-switch'},'No account yet?');
  const showRegisterBtn = ctx.html('button','fe-auth-show-register',{class:'fe-auth-btn-secondary',type:'button'},'Create account');
  loginView.appendChild(loginTitle); loginView.appendChild(loginSub); loginView.appendChild(leLabel); loginView.appendChild(leInput); loginView.appendChild(lpLabel); loginView.appendChild(lpInput); loginView.appendChild(loginSubmit); loginSwitch.appendChild(showRegisterBtn); loginView.appendChild(loginSwitch);
  const registerView = ctx.html('section','fe-auth-register-view',{});
  registerView.style.display = 'none';
  const regTitle = ctx.html('h2','fe-auth-register-title',{class:'fe-auth-title'},'Create account');
  const regSub = ctx.html('p','fe-auth-register-sub',{class:'fe-auth-sub'},'Register to get started.');
  const rnLabel = ctx.html('label','fe-auth-register-name-label',{class:'fe-auth-label','for':'fe-auth-register-name'},'Name');
  const rnInput = ctx.html('input','fe-auth-register-name',{class:'fe-auth-input',type:'text',name:'name',autocomplete:'name',placeholder:'Your name'});
  const reLabel = ctx.html('label','fe-auth-register-email-label',{class:'fe-auth-label','for':'fe-auth-register-email'},'Email');
  const reInput = ctx.html('input','fe-auth-register-email',{class:'fe-auth-input',type:'email',name:'email',autocomplete:'email',placeholder:'you@example.com'});
  const rpLabel = ctx.html('label','fe-auth-register-password-label',{class:'fe-auth-label','for':'fe-auth-register-password'},'Password');
  const rpInput = ctx.html('input','fe-auth-register-password',{class:'fe-auth-input',type:'password',name:'password',autocomplete:'new-password',placeholder:'Password'});
  const regSubmit = ctx.html('button','fe-auth-register-submit',{class:'fe-auth-btn',type:'button'},'Create account');
  const regSwitch = ctx.html('p','fe-auth-register-switch',{class:'fe-auth-switch'},'Already have an account?');
  const showLoginBtn = ctx.html('button','fe-auth-show-login',{class:'fe-auth-btn-secondary',type:'button'},'Sign in');
  registerView.appendChild(regTitle); registerView.appendChild(regSub); registerView.appendChild(rnLabel); registerView.appendChild(rnInput); registerView.appendChild(reLabel); registerView.appendChild(reInput); registerView.appendChild(rpLabel); registerView.appendChild(rpInput); registerView.appendChild(regSubmit); regSwitch.appendChild(showLoginBtn); registerView.appendChild(regSwitch);
  const profileView = ctx.html('section','fe-auth-profile-view',{});
  profileView.style.display = 'none';
  const profTitle = ctx.html('h2','fe-auth-profile-title',{class:'fe-auth-title'},'Profile');
  const avatar = ctx.html('div','fe-auth-profile-avatar',{class:'fe-auth-avatar','aria-hidden':'true'},'?');
  const profName = ctx.html('p','fe-auth-profile-name',{class:'fe-auth-profile-name'},'');
  const profEmail = ctx.html('p','fe-auth-profile-email',{class:'fe-auth-profile-email'},'');
  const roleBadge = ctx.html('span','fe-auth-role-badge',{class:'fe-auth-badge'},'');
  const logoutBtn = ctx.html('button','fe-auth-logout',{class:'fe-auth-btn-secondary',type:'button'},'Sign out');
  profileView.appendChild(profTitle); profileView.appendChild(avatar); profileView.appendChild(profName); profileView.appendChild(profEmail); profileView.appendChild(roleBadge); profileView.appendChild(logoutBtn);
  root.appendChild(loginView); root.appendChild(registerView); root.appendChild(profileView);
  const showOnly = (view) => { loginView.style.display = view === loginView ? '' : 'none'; registerView.style.display = view === registerView ? '' : 'none'; profileView.style.display = view === profileView ? '' : 'none'; };
  ctx.expose('showLogin', () => { showOnly(loginView); }, 'show login view');
  ctx.expose('showRegister', () => { showOnly(registerView); }, 'show register view');
  ctx.expose('showProfile', () => { showOnly(profileView); }, 'show profile view');
  ctx.expose('setError', (msg) => { errorEl.textContent = msg || ''; errorEl.style.display = msg ? 'block' : 'none'; }, 'set error message');
  ctx.expose('clearError', () => { errorEl.textContent = ''; errorEl.style.display = 'none'; }, 'clear error message');
  ctx.expose('setRole', (role) => { roleBadge.textContent = role || ''; roleBadge.style.display = role ? 'inline-block' : 'none'; }, 'set role badge text');
  ctx.expose('setProfile', (name, email, role) => { profName.textContent = name || ''; profEmail.textContent = email || ''; roleBadge.textContent = role || ''; roleBadge.style.display = role ? 'inline-block' : 'none'; avatar.textContent = name ? name.trim().charAt(0).toUpperCase() : '?'; }, 'set profile name email and role');
  ctx.render('fe-auth-root');
}
)(ctx); }
// <<< draw
