// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div', 'dashboard-root', { class: 'dashboard', style: 'box-sizing:border-box;width:100%;max-width:1120px;margin:0 auto;padding:28px 20px 40px;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#172033;background:#f6f7fb;' });
  const statsSection = ctx.html('section', 'dashboard-statistics', { class: 'dashboard-section statistics', 'aria-label': 'Statistics', style: 'margin-bottom:28px;' });
  const statsTitle = ctx.html('h2', 'dashboard-statistics-title', { class: 'section-title', style: 'margin:0 0 14px;font-size:22px;line-height:1.2;font-weight:700;letter-spacing:-.02em;' }, 'Statistics');
  const statsGrid = ctx.html('div', 'dashboard-statistics-grid', { class: 'statistics-grid', style: 'display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;' }, 'Your summary will appear here.');
  statsSection.appendChild(statsTitle);
  statsSection.appendChild(statsGrid);
  root.appendChild(statsSection);
  const profileSection = ctx.html('section', 'dashboard-profile', { class: 'dashboard-section profile', 'aria-label': 'Profile', style: 'margin-bottom:28px;background:#fff;border:1px solid #e3e7ef;border-radius:16px;padding:20px;' });
  const profileTitle = ctx.html('h2', 'dashboard-profile-title', { class: 'section-title', style: 'margin:0 0 12px;font-size:22px;line-height:1.2;font-weight:700;letter-spacing:-.02em;' }, 'Profile');
  const profileContent = ctx.html('div', 'dashboard-profile-content', { class: 'profile-content', style: 'font-size:15px;line-height:1.6;color:#4b5568;' }, 'Your profile details will appear here.');
  profileSection.appendChild(profileTitle);
  profileSection.appendChild(profileContent);
  root.appendChild(profileSection);
  const bookingsSection = ctx.html('section', 'dashboard-bookings', { class: 'dashboard-section bookings', 'aria-label': 'Booking History', style: 'margin-bottom:28px;' });
  const bookingsTitle = ctx.html('h2', 'dashboard-bookings-title', { class: 'section-title', style: 'margin:0 0 14px;font-size:22px;line-height:1.2;font-weight:700;letter-spacing:-.02em;' }, 'Booking History');
  const bookingsList = ctx.html('ul', 'dashboard-bookings-list', { class: 'bookings-list', role: 'list', style: 'list-style:none;margin:0;padding:0;display:grid;gap:12px;' }, 'No bookings yet.');
  bookingsSection.appendChild(bookingsTitle);
  bookingsSection.appendChild(bookingsList);
  root.appendChild(bookingsSection);
  const favoritesSection = ctx.html('section', 'dashboard-favorites', { class: 'dashboard-section favorites', 'aria-label': 'Favorites' });
  const favoritesTitle = ctx.html('h2', 'dashboard-favorites-title', { class: 'section-title', style: 'margin:0 0 14px;font-size:22px;line-height:1.2;font-weight:700;letter-spacing:-.02em;' }, 'Favorites');
  const favoritesGrid = ctx.html('div', 'dashboard-favorites-grid', { class: 'favorites-grid', role: 'grid', style: 'display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px;' }, 'No favorites yet.');
  favoritesSection.appendChild(favoritesTitle);
  favoritesSection.appendChild(favoritesGrid);
  root.appendChild(favoritesSection);
  ctx.render('main');
  ctx.expose('getBookingsList', () => bookingsList, 'returns the booking history list element');
  ctx.expose('getFavoritesGrid', () => favoritesGrid, 'returns the favorites grid element');
  ctx.expose('getProfileSection', () => profileSection, 'returns the profile section element');
  ctx.expose('injectBookingCards', (elements) => { bookingsList.innerHTML = ''; (elements || []).forEach((el) => bookingsList.appendChild(el)); }, 'injects booking card elements into the bookings list');
  ctx.expose('injectFavoriteCards', (elements) => { favoritesGrid.innerHTML = ''; (elements || []).forEach((el) => favoritesGrid.appendChild(el)); }, 'injects favorite card elements into the favorites grid');
}
)(ctx); }
// <<< draw
