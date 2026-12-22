// >>> wireBooking
function wireBooking(ctx) { return (
(ctx) => {
  const form = document.getElementById('booking-form');
  const dateInput = document.getElementById('booking-date-input');
  const timeInput = document.getElementById('booking-time-input');
  const serviceSelect = document.getElementById('booking-service-select');
  const paymentButton = document.getElementById('booking-payment-button');
  const confirmation = document.getElementById('booking-confirmation');

  let bookingState = {
    date: '',
    time: '',
    serviceId: '',
    providerId: '',
    notes: ''
  };

  const validateForm = () => {
    const isValid = !!bookingState.date && !!bookingState.time && !!bookingState.serviceId && !!bookingState.providerId;
    if (paymentButton) {
      paymentButton.disabled = !isValid;
    }
    return isValid;
  };

  const showError = (message) => {
    const errorEl = document.getElementById('booking-error-message');
    if (errorEl) {
      errorEl.textContent = message;
      errorEl.style.display = 'block';
    }
    if (confirmation) {
      confirmation.style.display = 'none';
    }
  };

  const hideError = () => {
    const errorEl = document.getElementById('booking-error-message');
    if (errorEl) {
      errorEl.style.display = 'none';
    }
  };

  const showConfirmation = (booking) => {
    if (confirmation) {
      confirmation.style.display = 'block';
      confirmation.textContent = 'Booking confirmed! Reference: ' + (booking && booking.id ? booking.id : 'N/A');
    }
    if (paymentButton) {
      paymentButton.style.display = 'none';
    }
  };

  const handleDateChange = (e) => {
    bookingState.date = e.target.value;
    hideError();
    validateForm();
  };

  const handleTimeChange = (e) => {
    bookingState.time = e.target.value;
    hideError();
    validateForm();
  };

  const handleServiceChange = (e) => {
    bookingState.serviceId = e.target.value;
    hideError();
    validateForm();
  };

  const handleFormSubmit = async (e) => {
    e.preventDefault();
    hideError();

    if (!validateForm()) {
      showError('Please fill in all required fields.');
      return;
    }

    const notesInput = document.getElementById('booking-notes-input');
    if (notesInput) {
      bookingState.notes = notesInput.value;
    }

    try {
      if (paymentButton) {
        paymentButton.disabled = true;
        paymentButton.textContent = 'Creating booking...';
      }

      const bookingResult = await ctx.emit('CREATE_BOOKING', {
        date: bookingState.date,
        time: bookingState.time,
        serviceId: bookingState.serviceId,
        providerId: bookingState.providerId,
        notes: bookingState.notes
      });

      if (bookingResult && bookingResult.ok) {
        try {
          const paymentResult = await ctx.emit('create_payment_intent', {
            bookingId: bookingResult.data && bookingResult.data.id ? bookingResult.data.id : null,
            amount: bookingResult.data && bookingResult.data.amount ? bookingResult.data.amount : 0
          });

          if (paymentResult && paymentResult.ok) {
            showConfirmation(bookingResult.data);
            await ctx.emit('BOOKING_SUCCESS', { booking: bookingResult.data });
          } else {
            showError(paymentResult && paymentResult.error ? paymentResult.error : 'Payment intent creation failed.');
            await ctx.emit('BOOKING_ERROR', { error: paymentResult && paymentResult.error ? paymentResult.error : 'Payment intent creation failed.' });
          }
        } catch (paymentErr) {
          showError('Payment processing error.');
          await ctx.emit('BOOKING_ERROR', { error: 'Payment processing error.' });
        }
      } else {
        showError(bookingResult && bookingResult.error ? bookingResult.error : 'Failed to create booking.');
        await ctx.emit('BOOKING_ERROR', { error: bookingResult && bookingResult.error ? bookingResult.error : 'Failed to create booking.' });
      }
    } catch (err) {
      showError('An unexpected error occurred.');
      await ctx.emit('BOOKING_ERROR', { error: 'An unexpected error occurred.' });
    } finally {
      if (paymentButton) {
        paymentButton.disabled = false;
        paymentButton.textContent = 'Pay & Confirm';
      }
    }
  };

  if (dateInput) {
    ctx.on('change', 'booking-date-input', handleDateChange);
  }
  if (timeInput) {
    ctx.on('change', 'booking-time-input', handleTimeChange);
  }
  if (serviceSelect) {
    ctx.on('change', 'booking-service-select', handleServiceChange);
  }
  if (form) {
    ctx.on('submit', 'booking-form', handleFormSubmit);
  }
}
)(ctx); }
// <<< wireBooking

// >>> wireProviderProfileBooking
function wireProviderProfileBooking(ctx) { return (
(ctx) => {
  const bookButtonCap = ctx.shapeQuery('provider_profile', 'getBookButton');
  const setBookingStateCap = ctx.shapeQuery('provider_profile', 'setBookingState');

  if (!bookButtonCap || !setBookingStateCap) {
    return;
  }

  const bookButton = bookButtonCap.element;
  if (!bookButton) {
    return;
  }

  const handleBookClick = async () => {
    try {
      await setBookingStateCap.setBookingState('loading');

      const bookingResult = await ctx.emit('CREATE_BOOKING', {
        date: '',
        time: '',
        serviceId: '',
        providerId: '',
        notes: ''
      });

      if (bookingResult && bookingResult.ok) {
        await setBookingStateCap.setBookingState('success');
        await ctx.emit('BOOKING_SUCCESS', { booking: bookingResult.data });
      } else {
        await setBookingStateCap.setBookingState('error');
        await ctx.emit('BOOKING_ERROR', { error: bookingResult && bookingResult.error ? bookingResult.error : 'Booking failed.' });
      }
    } catch (err) {
      await setBookingStateCap.setBookingState('error');
      await ctx.emit('BOOKING_ERROR', { error: 'An unexpected error occurred.' });
    }
  };

  ctx.on('click', 'provider_profile_book_button', handleBookClick);
}
)(ctx); }
// <<< wireProviderProfileBooking

// >>> initBookingSummary
function initBookingSummary(ctx) { return (
(ctx) => {
  const injectSummaryCap = ctx.shapeQuery('booking', 'injectBookingSummary');
  if (injectSummaryCap && injectSummaryCap.injectBookingSummary) {
    injectSummaryCap.injectBookingSummary();
  }
}
)(ctx); }
// <<< initBookingSummary

// >>> listenProviderProfileBookingEvents
function listenProviderProfileBookingEvents(ctx) { return (
(ctx) => {
  ctx.on('BOOKING_SUCCESS', null, (payload) => {
    const confirmation = document.getElementById('booking-confirmation');
    if (confirmation && payload && payload.booking) {
      confirmation.style.display = 'block';
      confirmation.textContent = 'Booking confirmed! Reference: ' + (payload.booking.id || 'N/A');
    }
  });

  ctx.on('BOOKING_ERROR', null, (payload) => {
    const errorEl = document.getElementById('booking-error-message');
    if (errorEl && payload && payload.error) {
      errorEl.textContent = payload.error;
      errorEl.style.display = 'block';
    }
    const paymentButton = document.getElementById('booking-payment-button');
    if (paymentButton) {
      paymentButton.disabled = false;
      paymentButton.textContent = 'Pay & Confirm';
    }
  });
}
)(ctx); }
// <<< listenProviderProfileBookingEvents

// >>> setProviderId
function setProviderId(ctx) { return (
(ctx, providerId) => {
  if (typeof providerId === 'string' && providerId.length > 0) {
    // providerId is stored in module-level booking state used during form submission
    // This function is called externally when a provider is selected
    window.__bookingProviderId = providerId;
  }
}
)(ctx); }
// <<< setProviderId
