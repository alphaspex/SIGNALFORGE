// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div', 'provider-profile', { class: 'provider-profile' });

  // Provider header
  const header = ctx.html('div', 'provider-header', { class: 'provider-header' });
  const avatar = ctx.html('div', 'provider-avatar', { class: 'provider-avatar' });
  const info = ctx.html('div', 'provider-info', { class: 'provider-info' });
  const name = ctx.html('h1', 'provider-name', { class: 'provider-name' });
  const specialty = ctx.html('p', 'provider-specialty', { class: 'provider-specialty' });
  const meta = ctx.html('div', 'provider-meta', { class: 'provider-meta' });
  const rating = ctx.html('span', 'provider-rating', { class: 'provider-rating' });
  const location = ctx.html('span', 'provider-location', { class: 'provider-location' });

  meta.appendChild(rating);
  meta.appendChild(location);
  info.appendChild(name);
  info.appendChild(specialty);
  info.appendChild(meta);
  header.appendChild(avatar);
  header.appendChild(info);
  root.appendChild(header);

  // Services grid
  const servicesSection = ctx.html('section', 'services-section', { class: 'services-section' });
  const servicesTitle = ctx.html('h2', 'services-title', { class: 'section-title' });
  servicesTitle.textContent = 'Services';
  const servicesGrid = ctx.html('div', 'services-grid', { class: 'services-grid' });
  servicesSection.appendChild(servicesTitle);
  servicesSection.appendChild(servicesGrid);
  root.appendChild(servicesSection);

  // Reviews list
  const reviewsSection = ctx.html('section', 'reviews-section', { class: 'reviews-section' });
  const reviewsTitle = ctx.html('h2', 'reviews-title', { class: 'section-title' });
  reviewsTitle.textContent = 'Reviews';
  const reviewsList = ctx.html('div', 'reviews-list', { class: 'reviews-list' });
  reviewsSection.appendChild(reviewsTitle);
  reviewsSection.appendChild(reviewsList);
  root.appendChild(reviewsSection);

  // Portfolio image gallery
  const portfolioSection = ctx.html('section', 'portfolio-section', { class: 'portfolio-section' });
  const portfolioTitle = ctx.html('h2', 'portfolio-title', { class: 'section-title' });
  portfolioTitle.textContent = 'Portfolio';
  const portfolioGallery = ctx.html('div', 'portfolio-gallery', { class: 'portfolio-gallery' });
  portfolioSection.appendChild(portfolioTitle);
  portfolioSection.appendChild(portfolioGallery);
  root.appendChild(portfolioSection);

  // Booking button
  const bookingSection = ctx.html('div', 'booking-section', { class: 'booking-section' });
  const bookBtn = ctx.html('button', 'book-button', { class: 'book-button', type: 'button' });
  bookBtn.textContent = 'Book Appointment';
  bookingSection.appendChild(bookBtn);
  root.appendChild(bookingSection);

  ctx.render('main');

  ctx.expose('setProviderData', (data) => {
    if (data.name) name.textContent = data.name;
    if (data.specialty) specialty.textContent = data.specialty;
    if (data.rating) rating.textContent = data.rating;
    if (data.location) location.textContent = data.location;
    if (data.avatar) {
      avatar.style.backgroundImage = `url(${ctx.asset(data.avatar)})`;
    }
  }, 'Inject provider header data (name, specialty, rating, location, avatar)');

  ctx.expose('setServices', (services) => {
    servicesGrid.innerHTML = '';
    (services || []).forEach((svc) => {
      const item = ctx.html('div', `service-${svc.id || Math.random()}`, { class: 'service-item' });
      item.textContent = svc.name || svc;
      servicesGrid.appendChild(item);
    });
  }, 'Populate services grid');

  ctx.expose('setReviews', (reviews) => {
    reviewsList.innerHTML = '';
    (reviews || []).forEach((rev) => {
      const card = ctx.html('div', `review-${rev.id || Math.random()}`, { class: 'review-card' });
      const author = ctx.html('p', null, { class: 'review-author' });
      const text = ctx.html('p', null, { class: 'review-text' });
      author.textContent = rev.author || 'Anonymous';
      text.textContent = rev.text || '';
      card.appendChild(author);
      card.appendChild(text);
      reviewsList.appendChild(card);
    });
  }, 'Populate reviews list');

  ctx.expose('setPortfolioImages', (images) => {
    portfolioGallery.innerHTML = '';
    (images || []).forEach((img, i) => {
      const figure = ctx.html('figure', `portfolio-${i}`, { class: 'portfolio-item' });
      const image = ctx.html('img', `portfolio-img-${i}`, { class: 'portfolio-image', src: ctx.asset(img), alt: `Portfolio image ${i + 1}` });
      figure.appendChild(image);
      portfolioGallery.appendChild(figure);
    });
  }, 'Populate portfolio image gallery');

  ctx.expose('setBookingState', (state) => {
    if (state.loading) {
      bookBtn.disabled = true;
      bookBtn.textContent = 'Booking...';
    } else {
      bookBtn.disabled = false;
      bookBtn.textContent = 'Book Appointment';
    }
    if (state.error) {
      bookBtn.setAttribute('aria-invalid', 'true');
    } else {
      bookBtn.removeAttribute('aria-invalid');
    }
  }, 'Update booking button state (loading, error)');

  ctx.expose('getBookButton', () => bookBtn, 'Return booking button element for external event wiring');
}
)(ctx); }
// <<< draw

// >>> style
function style(ctx) { return (
(ctx) => {
  const style = document.createElement('style');
  style.textContent = `
    .provider-profile {
      max-width: 1000px;
      margin: 0 auto;
      padding: 1.5rem;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      color: #1f2937;
      box-sizing: border-box;
    }
    .provider-header {
      display: flex;
      gap: 1.5rem;
      align-items: flex-start;
      margin-bottom: 2rem;
      padding-bottom: 1.5rem;
      border-bottom: 1px solid #e5e7eb;
    }
    .provider-avatar {
      width: 96px;
      height: 96px;
      border-radius: 50%;
      background-size: cover;
      background-position: center;
      background-color: #e5e7eb;
      flex-shrink: 0;
    }
    .provider-info {
      flex: 1;
    }
    .provider-name {
      margin: 0 0 0.5rem 0;
      font-size: 1.75rem;
      font-weight: 700;
      color: #111827;
    }
    .provider-specialty {
      margin: 0 0 0.75rem 0;
      font-size: 1.125rem;
      color: #4b5563;
    }
    .provider-meta {
      display: flex;
      gap: 1rem;
      align-items: center;
      font-size: 0.9375rem;
      color: #6b7280;
    }
    .provider-rating::before {
      content: '\2605 ';
      color: #f59e0b;
    }
    .section-title {
      font-size: 1.25rem;
      font-weight: 600;
      margin: 0 0 1rem 0;
      color: #111827;
    }
    .services-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
      gap: 1rem;
      margin-bottom: 2rem;
    }
    .service-item {
      padding: 0.75rem 1rem;
      border: 1px solid #e5e7eb;
      border-radius: 0.5rem;
      background: #f9fafb;
      font-size: 0.9375rem;
      text-align: center;
    }
    .reviews-list {
      display: flex;
      flex-direction: column;
      gap: 1rem;
      margin-bottom: 2rem;
    }
    .review-card {
      padding: 1rem;
      border: 1px solid #e5e7eb;
      border-radius: 0.5rem;
      background: #ffffff;
    }
    .review-author {
      margin: 0 0 0.5rem 0;
      font-weight: 600;
      font-size: 0.9375rem;
      color: #111827;
    }
    .review-text {
      margin: 0;
      font-size: 0.9375rem;
      color: #4b5563;
      line-height: 1.5;
    }
    .portfolio-gallery {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
      gap: 1rem;
      margin-bottom: 2rem;
    }
    .portfolio-item {
      margin: 0;
      border-radius: 0.5rem;
      overflow: hidden;
      border: 1px solid #e5e7eb;
      background: #000;
    }
    .portfolio-image {
      width: 100%;
      height: 200px;
      object-fit: cover;
      display: block;
    }
    .booking-section {
      display: flex;
      justify-content: flex-end;
    }
    .book-button {
      padding: 0.875rem 1.75rem;
      font-size: 1rem;
      font-weight: 600;
      color: #ffffff;
      background-color: #2563eb;
      border: none;
      border-radius: 0.5rem;
      cursor: pointer;
    }
    .book-button:hover:not(:disabled) {
      background-color: #1d4ed8;
    }
    .book-button:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }
    @media (max-width: 640px) {
      .provider-profile {
        padding: 1rem;
      }
      .provider-header {
        flex-direction: column;
        align-items: center;
        text-align: center;
      }
      .provider-meta {
        justify-content: center;
      }
      .booking-section {
        justify-content: center;
      }
    }
  `;
  document.head.appendChild(style);
}
)(ctx); }
// <<< style
