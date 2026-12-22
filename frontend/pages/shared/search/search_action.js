// >>> wireSearch
function wireSearch(ctx) { return (
(ctx) => {
  ctx.declareSignal('SEARCH_REQUESTED', { location: 'string', category: 'string', maxPrice: 'number' }, 'User submitted search with filters');
  ctx.declareSignal('SEARCH_RESULTS_LOADED', { results: 'array' }, 'Search results returned from bridge');
  ctx.declareSignal('SEARCH_ERROR', { error: 'string' }, 'Search request failed');
  const setGridText = (text) => { const grid = ctx.shapeQuery('search', 'getResultsGrid'); if (grid) grid.textContent = text; };
  ctx.on('click', 'search-button', async () => {
    const button = ctx.shapeQuery('search', 'getSearchButton');
    const locationInput = ctx.shapeQuery('search', 'getLocationInput') || ctx.shapeQuery('search', 'getSearchInput');
    const categoryFilter = ctx.shapeQuery('search', 'getCategoryFilter');
    const priceRange = ctx.shapeQuery('search', 'getPriceRange');
    const resultsGrid = ctx.shapeQuery('search', 'getResultsGrid');
    if (!locationInput || !categoryFilter || !priceRange || !resultsGrid) { console.error('Search: required shape elements not found'); return; }
    const location = String(locationInput.value || '').trim();
    const rawCategory = String(categoryFilter.value || '').trim();
    const category = rawCategory ? rawCategory : 'all';
    const parsedPrice = Number(priceRange.value);
    const maxPrice = Number.isFinite(parsedPrice) ? parsedPrice : 0;
    const priceValueEl = document.getElementById('search-price-value');
    if (priceValueEl) priceValueEl.textContent = String(maxPrice);
    if (!location) { setGridText('Please enter a location.'); await ctx.emit('SEARCH_ERROR', { error: 'Please enter a location.' }); return; }
    if (button) button.disabled = true;
    setGridText('Searching...');
    try {
      const result = await ctx.emit('SEARCH_REQUESTED', { location, category, maxPrice });
      if (!result || result.ok === false) throw new Error((result && result.error) ? String(result.error) : 'Search failed');
      const data = result ? result.data : [];
      const results = Array.isArray(data) ? data : (data && Array.isArray(data.results) ? data.results : []);
      await ctx.emit('SEARCH_RESULTS_LOADED', { results });
      if (results.length > 0) { const inject = ctx.shapeQuery('search', 'injectServiceCards'); if (inject) inject(results); else setGridText('No services found.'); } else { setGridText('No services found.'); }
    } catch (err) {
      const message = err && err.message ? String(err.message) : 'An unexpected error occurred';
      await ctx.emit('SEARCH_ERROR', { error: message });
      setGridText('Error loading results. Please try again.');
    } finally { if (button) button.disabled = false; }
  });
  ctx.on('input', 'search-price-range', () => {
    const priceRange = ctx.shapeQuery('search', 'getPriceRange');
    const priceValueEl = document.getElementById('search-price-value');
    if (priceRange && priceValueEl) { const v = Number(priceRange.value); priceValueEl.textContent = String(Number.isFinite(v) ? v : 0); }
  });
}
)(ctx); }
// <<< wireSearch

// >>> exposeCapabilities
function exposeCapabilities(ctx) { return (
(ctx) => {
  return {
    getSearchButton: () => ctx.shapeQuery('search', 'getSearchButton'),
    getSearchInput: () => ctx.shapeQuery('search', 'getSearchInput') || ctx.shapeQuery('search', 'getLocationInput'),
    getLocationInput: () => ctx.shapeQuery('search', 'getLocationInput'),
    getCategoryFilter: () => ctx.shapeQuery('search', 'getCategoryFilter'),
    getPriceRange: () => ctx.shapeQuery('search', 'getPriceRange'),
    getResultsGrid: () => ctx.shapeQuery('search', 'getResultsGrid'),
    injectServiceCards: (cards) => { const fn = ctx.shapeQuery('search', 'injectServiceCards'); if (fn) return fn(cards); },
    injectSearchResults: (results) => { const fn = ctx.shapeQuery('search', 'injectServiceCards'); if (fn) return fn(results); }
  };
}
)(ctx); }
// <<< exposeCapabilities

// >>> init
function init(ctx) { return (
(ctx) => { wireSearch(ctx); return exposeCapabilities(ctx); }
)(ctx); }
// <<< init
