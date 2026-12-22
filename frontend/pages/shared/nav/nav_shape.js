// >>> draw
function draw(ctx) { return (
(ctx) => { const root = ctx.html('div', 'nav-root', { 'class': 'tk-nav-root' }, ''); root.innerHTML = `<style>
.tk-nav-root{width:100%;box-sizing:border-box;font-family:system-ui,-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;background:#ffffff;border-bottom:1px solid #e5e7eb;color:#111827}
.tk-nav-root *{box-sizing:border-box}
.tk-nav-bar{max-width:1200px;margin:0 auto;display:flex;align-items:center;gap:20px;padding:12px 20px;flex-wrap:wrap}
.tk-nav-brand{font-weight:800;font-size:18px;letter-spacing:-.02em;color:#111827;text-decoration:none;white-space:nowrap;display:inline-flex;align-items:center;gap:8px}
.tk-nav-brand-mark{width:28px;height:28px;border-radius:8px;background:#2563eb;color:#fff;display:inline-flex;align-items:center;justify-content:center;font-size:15px;flex:0 0 auto}
.tk-nav-brand:focus-visible,.tk-nav-link:focus-visible{outline:2px solid #2563eb;outline-offset:3px;border-radius:6px}
.tk-nav-links{display:flex;align-items:center;gap:4px;flex-wrap:wrap;margin-left:auto}
.tk-nav-link{color:#374151;text-decoration:none;font-size:14px;font-weight:500;padding:8px 11px;border-radius:8px;white-space:nowrap}
.tk-nav-link:hover{background:#f3f4f6;color:#111827}
.tk-nav-link.tk-nav-active{background:#eff6ff;color:#1d4ed8}
.tk-nav-link.tk-nav-cta{background:#111827;color:#fff}
.tk-nav-link.tk-nav-cta:hover{background:#1f2937;color:#fff}
@media (max-width:720px){.tk-nav-bar{padding:10px 14px;gap:10px}.tk-nav-links{margin-left:0;width:100%;overflow-x:auto;flex-wrap:nowrap;padding-bottom:2px;scrollbar-width:none}.tk-nav-links::-webkit-scrollbar{display:none}.tk-nav-link{font-size:13px;padding:7px 9px;flex:0 0 auto}.tk-nav-brand{font-size:16px}}
</style><header class="tk-nav-bar" aria-label="Primary"><a class="tk-nav-brand" href="#landing" data-page="landing" aria-label="Home"><span class="tk-nav-brand-mark" aria-hidden="true">T</span><span>TitanKron</span></a><nav class="tk-nav-links" aria-label="Pages"><a class="tk-nav-link" href="#landing" data-page="landing">Home</a><a class="tk-nav-link" href="#search" data-page="search">Search</a><a class="tk-nav-link" href="#dashboard" data-page="dashboard">Dashboard</a><a class="tk-nav-link" href="#provider_profile" data-page="provider_profile">Provider Profile</a><a class="tk-nav-link" href="#booking" data-page="booking">Booking</a><a class="tk-nav-link tk-nav-cta" href="#admin_dashboard" data-page="admin_dashboard">Admin</a></nav></header>`; ctx.expose('getNavRoot', () => root, 'return the nav root element'); ctx.expose('setActiveLink', (page) => { const links = root.querySelectorAll('[data-page]'); links.forEach((a) => { const active = a.getAttribute('data-page') === page; a.classList.toggle('tk-nav-active', active); if (active) { a.setAttribute('aria-current', 'page'); } else { a.removeAttribute('aria-current'); } }); }, 'mark the link for the given page as active'); ctx.render('nav-root'); }
)(ctx); }
// <<< draw
