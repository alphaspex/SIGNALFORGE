// >>> wire
function wire(ctx) { return (
function wire(ctx) { return (
(ctx) => {
  ctx.endpoint('createBookingApi', '/bookings', { date: 'string', time: 'string', serviceId: 'string', providerId: 'string', notes: 'string' }, 'create_booking', { method: 'POST', headers: { Authorization: 'Bearer ' + (window.__TITANKRON_HEADERS__ && window.__TITANKRON_HEADERS__.authorization ? window.__TITANKRON_HEADERS__.authorization : '') } });
  ctx.endpoint('createPaymentIntentApi', '/payments/create-intent', { amount: 'number', bookingId: 'string' }, 'create_payment_intent', { method: 'POST', headers: { Authorization: 'Bearer ' + (window.__TITANKRON_HEADERS__ && window.__TITANKRON_HEADERS__.authorization ? window.__TITANKRON_HEADERS__.authorization : '') } });
  ctx.route('CREATE_BOOKING', 'createBookingApi');
  ctx.route('create_payment_intent', 'createPaymentIntentApi');
}
)(ctx); }
)(ctx); }
// <<< wire
