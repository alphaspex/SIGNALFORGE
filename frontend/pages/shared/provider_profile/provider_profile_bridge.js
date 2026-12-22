// >>> wire
function wire(ctx) { return (
(ctx) => {
  // Provider fetch endpoint
  ctx.endpoint('getProviderApi', '/providers/:id', { providerId: 'string' }, 'get_provider');
  // Reviews endpoint filtered by service_id
  ctx.endpoint('getReviewsApi', '/reviews', { serviceId: 'string' }, 'get_reviews');
  // Booking creation endpoint
  ctx.endpoint('createBookingApi', '/bookings', { date: 'string', notes: 'string', providerId: 'string', serviceId: 'string', time: 'string' }, 'create_booking');

  // Route signals to local endpoints
  ctx.route('FETCH_PROVIDER', 'getProviderApi');
  ctx.route('FETCH_REVIEWS', 'getReviewsApi');
  ctx.route('CREATE_BOOKING', 'createBookingApi');

  // Validation policies
  ctx.validate('FETCH_PROVIDER', { providerId: 'string' });
  ctx.validate('FETCH_REVIEWS', { serviceId: 'string' });
  ctx.validate('CREATE_BOOKING', { date: 'string', notes: 'string', providerId: 'string', serviceId: 'string', time: 'string' });
}
)(ctx); }
// <<< wire

// >>> handleProviderResponse
function handleProviderResponse(ctx) { return (
(ctx, payload) => {
  if (!payload || typeof payload !== 'object') {
    ctx.emit('PROVIDER_LOAD_ERROR', { error: 'Invalid provider response payload' });
    return;
  }
  if (payload.error) {
    ctx.emit('PROVIDER_LOAD_ERROR', { error: String(payload.error) });
    return;
  }
  ctx.ref('setProviderData')(payload);
}
)(ctx); }
// <<< handleProviderResponse

// >>> handleReviewsResponse
function handleReviewsResponse(ctx) { return (
(ctx, payload) => {
  if (!payload || typeof payload !== 'object') {
    ctx.emit('REVIEWS_LOAD_ERROR', { error: 'Invalid reviews response payload' });
    return;
  }
  if (payload.error) {
    ctx.emit('REVIEWS_LOAD_ERROR', { error: String(payload.error) });
    return;
  }
  ctx.ref('setReviews')(payload.data || []);
}
)(ctx); }
// <<< handleReviewsResponse

// >>> handleBookingResponse
function handleBookingResponse(ctx) { return (
(ctx, payload) => {
  if (!payload || typeof payload !== 'object') {
    ctx.emit('BOOKING_ERROR', { error: 'Invalid booking response payload' });
    return;
  }
  if (payload.error) {
    ctx.emit('BOOKING_ERROR', { error: String(payload.error) });
    return;
  }
  ctx.emit('BOOKING_SUCCESS', { booking: payload });
  ctx.ref('setBookingState')(payload.status || 'success');
}
)(ctx); }
// <<< handleBookingResponse

// >>> sanitizeBookingPayload
function sanitizeBookingPayload(ctx) { return (
(payload) => {
  const sanitized = {};
  if (typeof payload.date === 'string') sanitized.date = payload.date.trim();
  if (typeof payload.notes === 'string') sanitized.notes = payload.notes.trim().slice(0, 1000);
  if (typeof payload.providerId === 'string') sanitized.providerId = payload.providerId.trim();
  if (typeof payload.serviceId === 'string') sanitized.serviceId = payload.serviceId.trim();
  if (typeof payload.time === 'string') sanitized.time = payload.time.trim();
  return sanitized;
}
)(ctx); }
// <<< sanitizeBookingPayload
