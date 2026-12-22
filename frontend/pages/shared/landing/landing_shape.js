// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('section', 'landing-hero', {
    class: 'landing-hero',
    style: 'width:100%; max-width:1200px; margin:0 auto; padding:2rem 1rem; box-sizing:border-box;'
  });

  const hero = ctx.html('div', 'hero-banner', {
    class: 'hero-banner',
    style: 'display:flex; flex-direction:column; gap:1.5rem;'
  });

  const searchBar = ctx.html('div', 'search-bar', {
    class: 'search-bar',
    style: 'display:flex; gap:0.5rem; padding:1rem; background:#f5f5f5; border-radius:8px;'
  });
  const searchInput = ctx.html('input', 'search-input', {
    type: 'text',
    placeholder: 'Search services...',
    style: 'flex:1; padding:0.75rem 1rem; border:1px solid #ddd; border-radius:4px; font-size:1rem;'
  });
  const searchBtn = ctx.html('button', 'search-btn', {
    type: 'button',
    style: 'padding:0.75rem 1.5rem; background:#2563eb; color:#fff; border:none; border-radius:4px; cursor:pointer; font-size:1rem;'
  }, 'Search');
  searchBar.appendChild(searchInput);
  searchBar.appendChild(searchBtn);

  const categoriesGrid = ctx.html('div', 'categories-grid', {
    class: 'categories-grid',
    style: 'display:grid; grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:1rem;'
  });
  const categoriesTitle = ctx.html('h3', 'categories-title', {}, 'Service Categories');
  categoriesGrid.appendChild(categoriesTitle);
  const categoriesContainer = ctx.html('div', 'categories-container', {
    style: 'display:contents;'
  });
  categoriesGrid.appendChild(categoriesContainer);

  const carouselSection = ctx.html('div', 'carousel-section', {
    class: 'carousel-section',
    style: 'display:flex; flex-direction:column; gap:1rem;'
  });
  const carouselTitle = ctx.html('h3', 'carousel-title', {}, 'Featured Providers');
  carouselSection.appendChild(carouselTitle);
  const carouselTrack = ctx.html('div', 'carousel-track', {
    class: 'carousel-track',
    style: 'display:flex; gap:1rem; overflow-x:auto; padding-bottom:1rem; scrollbar-width:none;'
  });
  carouselSection.appendChild(carouselTrack);

  hero.appendChild(searchBar);
  hero.appendChild(categoriesGrid);
  hero.appendChild(carouselSection);
  root.appendChild(hero);

  ctx.render('main');

  ctx.expose('injectServiceCards', (cards) => {
    categoriesContainer.innerHTML = '';
    cards.forEach((card) => {
      const el = ctx.html('div', `service-card-${card.id || Date.now()}`, {
        class: 'service-card',
        style: 'padding:1rem; background:#fff; border:1px solid #e5e7e5; border-radius:8px; text-align:center;'
      });
      if (card.label) el.textContent = card.label;
      categoriesContainer.appendChild(el);
    });
  }, 'inject service category cards into the grid');

  ctx.expose('injectProviderCards', (cards) => {
    carouselTrack.innerHTML = '';
    cards.forEach((card) => {
      const el = ctx.html('div', `provider-card-${card.id || Date.now()}`, {
        class: 'provider-card',
        style: 'min-width:220px; padding:1rem; background:#fff; border:1px solid #e5e7e5; border-radius:8px; flex-shrink:0;'
      });
      if (card.label) el.textContent = card.label;
      carouselTrack.appendChild(el);
    });
  }, 'inject provider cards into the carousel');

  ctx.expose('injectSearchResults', (results) => {
    const existing = document.getElementById('search-results');
    if (existing) existing.remove();
    const resultsEl = ctx.html('div', 'search-results', {
      class: 'search-results',
      style: 'margin-top:1rem;'
    });
    results.forEach((r) => {
      const item = ctx.html('div', `search-result-${r.id || Date.now()}`, {
        class: 'search-result',
        style: 'padding:0.75rem; border-bottom:1px solid #e5e7e5;'
      });
      if (r.label) item.textContent = r.label;
      resultsEl.appendChild(item);
    });
    root.appendChild(resultsEl);
  }, 'inject search results below the hero');

  ctx.expose('getSearchInput', () => searchInput, 'get the search input element');
  ctx.expose('getSearchButton', () => searchBtn, 'get the search button element');
}
)(ctx); }
// <<< draw
