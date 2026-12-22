// >>> initProviderProfile
function initProviderProfile(ctx) { return (
(ctx) => { const state = { providerId: null, providerData: null, reviews: [], portfolioImages: [], services: [], selectedServiceId: null, bookingForm: { serviceId: '', date: '', time: '', notes: '' }, bookingState: 'idle' }; ctx.declareSignal('FETCH_PROVIDER', { providerId: 'string' }, 'Fetch provider data by ID'); ctx.declareSignal('FETCH_REVIEWS', { serviceId: 'string' }, 'Fetch reviews filtered by service ID'); ctx.declareSignal('CREATE_BOOKING', { providerId: 'string', serviceId: 'string', date: 'string', time: 'string', notes: 'string' }, 'Create a new booking - delegated to booking component'); ctx.declareSignal('BOOKING_SUCCESS', { booking: 'object' }, 'Booking created successfully'); ctx.declareSignal('BOOKING_ERROR', { error: 'string' }, 'Booking failed'); ctx.declareSignal('SERVICE_FILTERED', { serviceId: 'string' }, 'Service filter changed'); ctx.declareSignal('PROVIDER_LOAD_ERROR', { error: 'string' }, 'Provider data load failed'); ctx.declareSignal('REVIEWS_LOAD_ERROR', { error: 'string' }, 'Reviews load failed'); const setBookingState = (status) => { state.bookingState = status; ctx.shapeQuery('provider_profile', 'setBookingState', { status }); }; const validateBookingForm = () => Boolean(state.bookingForm.serviceId && state.bookingForm.date && state.bookingForm.time); const handleBookClick = async () => { if (!validateBookingForm()) { setBookingState('error'); ctx.emit('BOOKING_ERROR', { error: 'Missing required booking fields' }); return; } setBookingState('loading'); try { await ctx.emit('CREATE_BOOKING', { providerId: state.providerId || '', serviceId: state.bookingForm.serviceId, date: state.bookingForm.date, time: state.bookingForm.time, notes: state.bookingForm.notes || '' }); setBookingState('idle'); } catch (err) { setBookingState('error'); ctx.emit('BOOKING_ERROR', { error: err && err.message ? err.message : 'Booking failed' }); } }; const handleServiceFilter = (serviceId) => { state.selectedServiceId = serviceId; return ctx.emit('SERVICE_FILTERED', { serviceId }); }; const bookBtn = ctx.shapeQuery('provider_profile', 'getBookButton'); const bookBtnId = bookBtn && bookBtn.id ? bookBtn.id : 'book-button'; ctx.on('click', bookBtnId, handleBookClick); if (ctx.setState) ctx.setState(state); return { state, setBookingState, validateBookingForm, handleBookClick, handleServiceFilter }; }
)(ctx); }
// <<< initProviderProfile

// >>> loadProviderData
function loadProviderData(ctx) { return (
(ctx, { providerId }) => {
  const state = ctx.getState ? ctx.getState() : {};
  state.providerId = providerId;

  return ctx.emit('FETCH_PROVIDER', { providerId })
    .then((result) => {
      if (result.ok && result.data) {
        state.providerData = result.data;
        ctx.shapeQuery('provider_profile', 'setProviderData', {
          name: result.data.name,
          specialty: result.data.specialty,
          rating: result.data.rating,
          location: result.data.location,
          avatar: result.data.avatar
        });

        if (result.data.services) {
          state.services = result.data.services;
          ctx.shapeQuery('provider_profile', 'setServices', { services: result.data.services });
        }

        if (result.data.portfolioImages) {
          state.portfolioImages = result.data.portfolioImages;
          ctx.shapeQuery('provider_profile', 'setPortfolioImages', { images: result.data.portfolioImages });
        }

        return result.data;
      }
      throw new Error(result.error || 'Failed to load provider data');
    })
    .catch((err) => {
      ctx.emit('PROVIDER_LOAD_ERROR', { error: err.message });
      throw err;
    });
}
)(ctx); }
// <<< loadProviderData

// >>> loadReviews
function loadReviews(ctx) { return (
(ctx, { serviceId }) => {
  return ctx.emit('FETCH_REVIEWS', { serviceId })
    .then((result) => {
      if (result.ok && result.data) {
        ctx.shapeQuery('provider_profile', 'setReviews', { reviews: result.data });
        return result.data;
      }
      throw new Error(result.error || 'Failed to load reviews');
    })
    .catch((err) => {
      ctx.emit('REVIEWS_LOAD_ERROR', { error: err.message });
      throw err;
    });
}
)(ctx); }
// <<< loadReviews

// >>> handleServiceFilter
function handleServiceFilter(ctx) { return (
(ctx, { serviceId }) => {
  const state = ctx.getState ? ctx.getState() : {};
  state.selectedServiceId = serviceId;
  return ctx.emit('SERVICE_FILTERED', { serviceId });
}
)(ctx); }
// <<< handleServiceFilter

// >>> submitBooking
function submitBooking(ctx) { return (
(ctx, bookingData) => { const state = ctx.getState ? ctx.getState() : {}; const data = bookingData || {}; const providerId = data.providerId || state.providerId || ''; const serviceId = data.serviceId || ''; const date = data.date || ''; const time = data.time || ''; const notes = data.notes || ''; if (!providerId || !serviceId || !date || !time) { ctx.shapeQuery('provider_profile', 'setBookingState', { status: 'error' }); ctx.emit('BOOKING_ERROR', { error: 'Missing required booking fields' }); return Promise.reject(new Error('Missing required booking fields')); } ctx.shapeQuery('provider_profile', 'setBookingState', { status: 'loading' }); return ctx.emit('CREATE_BOOKING', { providerId, serviceId, date, time, notes }).then((result) => { ctx.shapeQuery('provider_profile', 'setBookingState', { status: 'idle' }); return result; }).catch((err) => { ctx.shapeQuery('provider_profile', 'setBookingState', { status: 'error' }); ctx.emit('BOOKING_ERROR', { error: err && err.message ? err.message : 'Booking failed' }); throw err; }); }
)(ctx); }
// <<< submitBooking

// >>> wireBookingButton
function wireBookingButton(ctx) { return (
(ctx) => { const bookBtn = ctx.shapeQuery('provider_profile', 'getBookButton'); const targetId = bookBtn && bookBtn.id ? bookBtn.id : 'book-button'; ctx.on('click', targetId, async () => { const state = ctx.getState ? ctx.getState() : {}; const form = state.bookingForm || {}; if (!form.serviceId || !form.date || !form.time) { ctx.shapeQuery('provider_profile', 'setBookingState', { status: 'error' }); ctx.emit('BOOKING_ERROR', { error: 'Missing required booking fields' }); return; } ctx.shapeQuery('provider_profile', 'setBookingState', { status: 'loading' }); try { await ctx.emit('CREATE_BOOKING', { providerId: state.providerId || '', serviceId: form.serviceId, date: form.date, time: form.time, notes: form.notes || '' }); ctx.shapeQuery('provider_profile', 'setBookingState', { status: 'idle' }); } catch (err) { ctx.shapeQuery('provider_profile', 'setBookingState', { status: 'error' }); ctx.emit('BOOKING_ERROR', { error: err && err.message ? err.message : 'Booking failed' }); } }); }
)(ctx); }
// <<< wireBookingButton

// >>> updateBookingForm
function updateBookingForm(ctx) { return (
(ctx, field, value) => {
  const state = ctx.getState ? ctx.getState() : {};
  if (state.bookingForm) {
    state.bookingForm[field] = value;
  }
  return state.bookingForm;
}
)(ctx); }
// <<< updateBookingForm

// >>> validateBookingForm
function validateBookingForm(ctx) { return (
(ctx) => {
  const state = ctx.getState ? ctx.getState() : {};
  const { serviceId, date, time } = state.bookingForm || {};
  return Boolean(serviceId && date && time);
}
)(ctx); }
// <<< validateBookingForm
