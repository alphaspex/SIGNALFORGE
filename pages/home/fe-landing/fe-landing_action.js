// >>> wireLandingNav
function wireLandingNav(ctx) { return (
(ctx) => { ctx.declareSignal('LOGIN_INTENT',{source:'string'},'landing login intent for shell router, anchor fallback preserves navigation'); ctx.declareSignal('SIGNUP_INTENT',{source:'string'},'landing signup intent for shell router, anchor fallback preserves navigation'); ctx.on('click','nav-login',()=>ctx.emit('LOGIN_INTENT',{source:'nav-login'})); ctx.on('click','hero-login',()=>ctx.emit('LOGIN_INTENT',{source:'hero-login'})); ctx.on('click','nav-get-started',()=>ctx.emit('SIGNUP_INTENT',{source:'nav-get-started'})); ctx.on('click','hero-start-free',()=>ctx.emit('SIGNUP_INTENT',{source:'hero-start-free'})); }
)(ctx); }
// <<< wireLandingNav
