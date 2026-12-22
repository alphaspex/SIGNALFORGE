// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div', 'dashboard-root', { class: 'dashboard' });

  // Statistics cards row
  const statsSection = ctx.html('section', 'dashboard-statistics', { class: 'dashboard-section statistics', 'aria-label': 'Statistics' });
  const statsTitle = ctx.html('h2', 'dashboard-statistics-title', { class: 'section-title' }, 'Statistics');
  const statsGrid = ctx.html('div', 'dashboard-statistics-grid', { class: 'statistics-grid' });
  statsSection.appendChild(statsTitle);
  statsSection.appendChild(statsGrid);
  root.appendChild(statsSection);

  // Profile section
  const profileSection = ctx.html('section', 'dashboard-profile', { class: 'dashboard-section profile', 'aria-label': 'Profile' });
  const profileTitle = ctx.html('h2', 'dashboard-profile-title', { class: 'section-title' }, 'Profile');
  const profileContent = ctx.html('div', 'dashboard-profile-content', { class: 'profile-content' });
  profileSection.appendChild(profileTitle);
  profileSection.appendChild(profileContent);
  root.appendChild(profileSection);

  // Booking history list
  const bookingsSection = ctx.html('section', 'dashboard-bookings', { class: 'dashboard-section bookings', 'aria-label': 'Booking History' });
  const bookingsTitle = ctx.html('h2', 'dashboard-bookings-title', { class: 'section-title' }, 'Booking History');
  const bookingsList = ctx.html('ul', 'dashboard-bookings-list', { class: 'bookings-list', role: 'list' });
  bookingsSection.appendChild(bookingsTitle);
  bookingsSection.appendChild(bookingsList);
  root.appendChild(bookingsSection);

  // Favorites grid
  const favoritesSection = ctx.html('section', 'dashboard-favorites', { class: 'dashboard-section favorites', 'aria-label': 'Favorites' });
  const favoritesTitle = ctx.html('h2', 'dashboard-favorites-title', { class: 'section-title' }, 'Favorites');
  const favoritesGrid = ctx.html('div', 'dashboard-favorites-grid', { class: 'favorites-grid', role: 'grid' });
  favoritesSection.appendChild(favoritesTitle);
  favoritesSection.appendChild(favoritesGrid);
  root.appendChild(favoritesSection);

  ctx.render('main');

  ctx.expose('getBookingsList', () => bookingsList, 'returns the booking history list element');
  ctx.expose('getFavoritesGrid', () => favoritesGrid, 'returns the favorites grid element');
  ctx.expose('getProfileSection', () => profileSection, 'returns the profile section element');
  ctx.expose('injectBookingCards', (elements) => {
    bookingsList.innerHTML = '';
    elements.forEach((el) => bookingsList.appendChild(el));
  }, 'injects booking card elements into the bookings list');
  ctx.expose('injectFavoriteCards', (elements) => {
    favoritesGrid.innerHTML = '';
    elements.forEach((el) => favoritesGrid.appendChild(el));
  }, 'injects favorite card elements into the favorites grid');
}
)(ctx); }
// <<< draw
