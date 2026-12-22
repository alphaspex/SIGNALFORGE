// >>> wire
function wire(ctx) { return (
(ctx) => {
  ctx.endpoint('getProviderApi', '/providers/:id', { providerId: 'string' }, 'get_provider', { method: 'GET' });
  ctx.endpoint('getReviewsApi', '/reviews', { serviceId: 'string' }, 'get_reviews', { method: 'GET' });
  ctx.endpoint('listProvidersApi', '/providers', {}, 'list_providers', { method: 'GET' });
  ctx.endpoint('getProviderBookingsApi', '/providers/:id/bookings', { providerId: 'string' }, 'get_provider_bookings', { method: 'GET' });
  ctx.endpoint('getProviderEarningsApi', '/providers/:id/earnings', { providerId: 'string' }, 'get_provider_earnings', { method: 'GET' });
  ctx.endpoint('getServiceApi', '/services/:id', { serviceId: 'string' }, 'get_service', { method: 'GET' });
  ctx.endpoint('createServiceApi', '/services', {}, 'create_service', { method: 'POST' });
  ctx.endpoint('updateServiceApi', '/services/:id', { serviceId: 'string' }, 'update_service', { method: 'PUT' });
  ctx.endpoint('deleteServiceApi', '/services/:id', { serviceId: 'string' }, 'delete_service', { method: 'DELETE' });
  ctx.route('FETCH_PROVIDER', 'getProviderApi');
  ctx.route('FETCH_REVIEWS', 'getReviewsApi');
  ctx.route('SERVICE_FILTERED', 'getServiceApi');
  ctx.validate('FETCH_PROVIDER', { providerId: 'string' });
  ctx.validate('FETCH_REVIEWS', { serviceId: 'string' });
  ctx.validate('SERVICE_FILTERED', { serviceId: 'string' });
}
)(ctx); }
// <<< wire

// >>> mapProviderRequest
function mapProviderRequest(ctx) { return (
(payload) => {
  const out = { operation: 'get_provider', action: 'get_provider' };
  if (payload && typeof payload.providerId === 'string' && payload.providerId.trim()) out.provider_id = payload.providerId.trim();
  else if (payload && typeof payload.provider_id === 'string' && payload.provider_id.trim()) out.provider_id = payload.provider_id.trim();
  return out;
}
)(ctx); }
// <<< mapProviderRequest

// >>> mapReviewsRequest
function mapReviewsRequest(ctx) { return (
(payload) => {
  const out = { operation: 'get_reviews', action: 'get_reviews' };
  if (payload && typeof payload.serviceId === 'string' && payload.serviceId.trim()) out.service_id = payload.serviceId.trim();
  else if (payload && typeof payload.service_id === 'string' && payload.service_id.trim()) out.service_id = payload.service_id.trim();
  return out;
}
)(ctx); }
// <<< mapReviewsRequest

// >>> handleProviderResponse
function handleProviderResponse(ctx) { return (
(ctx, payload) => {
  if (!payload || typeof payload !== 'object') { ctx.emit('PROVIDER_LOAD_ERROR', { error: 'Invalid provider response payload' }); return; }
  if (payload.error) { ctx.emit('PROVIDER_LOAD_ERROR', { error: String(payload.error) }); return; }
  ctx.ref('setProviderData')(payload);
}
)(ctx); }
// <<< handleProviderResponse

// >>> handleReviewsResponse
function handleReviewsResponse(ctx) { return (
(ctx, payload) => {
  if (!payload || typeof payload !== 'object') { ctx.emit('REVIEWS_LOAD_ERROR', { error: 'Invalid reviews response payload' }); return; }
  if (payload.error) { ctx.emit('REVIEWS_LOAD_ERROR', { error: String(payload.error) }); return; }
  ctx.ref('setReviews')(payload.data || []);
}
)(ctx); }
// <<< handleReviewsResponse
