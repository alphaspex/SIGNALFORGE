// >>> initLanding
function initLanding(ctx) { return (
(ctx) => {
  ctx.declareSignal('FETCH_SERVICES', {}, 'Fetch services via bridge fetchServices');
  ctx.declareSignal('FETCH_PROVIDERS', {}, 'Fetch providers via bridge fetchProviders');
  ctx.declareSignal('SEARCH_SUBMITTED', { query: 'string' }, 'User submitted a search query');
  ctx.declareSignal('SEARCH_ERROR', { error: 'string' }, 'Search validation or load failed');
  ctx.declareSignal('SERVICE_SELECTED', { serviceId: 'string' }, 'User selected a service category');
  ctx.declareSignal('PROVIDER_SELECTED', { providerId: 'string' }, 'User selected a provider');
  ctx.declareSignal('PROVIDER_CARDS_LOADED', { count: 'number' }, 'Provider cards injected into carousel');
  ctx.declareSignal('SEARCH_RESULTS_INJECTED', { count: 'number' }, 'Search results injected below hero');
  const extractArray = (res, key) => {
    if (Array.isArray(res)) return res;
    if (Array.isArray(res && res.data)) return res.data;
    if (res && res.data && Array.isArray(res.data[key])) return res.data[key];
    if (res && Array.isArray(res[key])) return res[key];
    return [];
  };
  const loadServices = async () => {
    try {
      const res = await ctx.emit('FETCH_SERVICES', {});
      if (res && res.ok === false) { ctx.emit('SEARCH_ERROR', { error: String(res.error || 'Failed to load services') }); return; }
      const services = extractArray(res, 'services');
      const inject = ctx.shapeQuery('landing', 'injectServiceCards');
      if (inject && services.length) inject(services);
    } catch (e) { ctx.emit('SEARCH_ERROR', { error: String((e && e.message) || e || 'Failed to load services') }); }
  };
  const loadProviders = async () => {
    try {
      const res = await ctx.emit('FETCH_PROVIDERS', {});
      if (res && res.ok === false) { ctx.emit('SEARCH_ERROR', { error: String(res.error || 'Failed to load providers') }); return; }
      const providers = extractArray(res, 'providers');
      const inject = ctx.shapeQuery('landing', 'injectProviderCards');
      if (inject && providers.length) { inject(providers); ctx.emit('PROVIDER_CARDS_LOADED', { count: providers.length }); }
    } catch (e) { ctx.emit('SEARCH_ERROR', { error: String((e && e.message) || e || 'Failed to load providers') }); }
  };
  const submitSearch = () => {
    const inputEl = ctx.shapeQuery('landing', 'getSearchInput');
    const query = inputEl && inputEl.value ? inputEl.value.trim() : '';
    if (!query) { ctx.emit('SEARCH_ERROR', { error: 'Please enter a search query' }); return; }
    ctx.emit('SEARCH_SUBMITTED', { query });
  };
  ctx.on('click', 'search-btn', () => submitSearch());
  ctx.on('submit', 'search-bar', (e) => { if (e && e.preventDefault) e.preventDefault(); submitSearch(); });
  ctx.on('click', 'categories-container', (e) => {
    const card = e && e.target && e.target.closest ? e.target.closest('[data-service-id]') : null;
    if (!card) return;
    const serviceId = card.getAttribute('data-service-id');
    if (serviceId) ctx.emit('SERVICE_SELECTED', { serviceId });
  });
  ctx.on('click', 'carousel-track', (e) => {
    const card = e && e.target && e.target.closest ? e.target.closest('[data-provider-id]') : null;
    if (!card) return;
    const providerId = card.getAttribute('data-provider-id');
    if (providerId) ctx.emit('PROVIDER_SELECTED', { providerId });
  });
  loadServices();
  loadProviders();
}
)(ctx); }
// <<< initLanding

// >>> loadServiceCategories
function loadServiceCategories(ctx) { return (
(ctx, payload) => {
  const categories = payload && Array.isArray(payload.categories) ? payload.categories : (Array.isArray(payload) ? payload : []);
  if (!categories.length) { ctx.emit('SEARCH_ERROR', { error: 'No service categories provided' }); return; }
  const inject = ctx.shapeQuery('landing', 'injectServiceCards');
  if (!inject) { ctx.emit('SEARCH_ERROR', { error: 'injectServiceCards capability not available' }); return; }
  inject(categories);
}
)(ctx); }
// <<< loadServiceCategories

// >>> loadProviderCards
function loadProviderCards(ctx) { return (
(ctx, payload) => {
  const providers = payload && Array.isArray(payload.providers) ? payload.providers : (Array.isArray(payload) ? payload : []);
  if (!providers.length) { ctx.emit('PROVIDER_CARDS_LOADED', { count: 0 }); return; }
  const inject = ctx.shapeQuery('landing', 'injectProviderCards');
  if (!inject) { ctx.emit('SEARCH_ERROR', { error: 'injectProviderCards capability not available' }); return; }
  inject(providers);
  ctx.emit('PROVIDER_CARDS_LOADED', { count: providers.length });
}
)(ctx); }
// <<< loadProviderCards

// >>> handleSearchResults
function handleSearchResults(ctx) { return (
(ctx, payload) => {
  const results = payload && Array.isArray(payload.results) ? payload.results : (Array.isArray(payload) ? payload : null);
  if (!results) { ctx.emit('SEARCH_ERROR', { error: 'Invalid search results format' }); return; }
  const inject = ctx.shapeQuery('landing', 'injectSearchResults');
  if (!inject) { ctx.emit('SEARCH_ERROR', { error: 'injectSearchResults capability not available' }); return; }
  inject(results);
  ctx.emit('SEARCH_RESULTS_INJECTED', { count: results.length });
}
)(ctx); }
// <<< handleSearchResults

// >>> navigateToProvider
function navigateToProvider(ctx) { return (
(ctx, payload) => {
  const providerId = payload && payload.providerId ? String(payload.providerId) : '';
  if (!providerId) { ctx.emit('SEARCH_ERROR', { error: 'No provider ID provided' }); return; }
  ctx.emit('PROVIDER_SELECTED', { providerId });
}
)(ctx); }
// <<< navigateToProvider
