// >>> draw
function draw(ctx) { return (
(ctx) => {
  const container = ctx.html('div', 'booking-root', { class: 'booking-component' });

  const form = ctx.html('form', 'booking-form', { class: 'booking-form', novalidate: true });

  const dateInput = ctx.html('input', 'booking-date-input', {
    type: 'date',
    class: 'booking-input',
    required: true,
    placeholder: 'Select date'
  });

  const timeInput = ctx.html('input', 'booking-time-input', {
    type: 'time',
    class: 'booking-input',
    required: true,
    placeholder: 'Select time'
  });

  const serviceSelect = ctx.html('select', 'booking-service-select', {
    class: 'booking-select',
    required: true
  });
  const defaultOption = ctx.html('option', 'booking-service-default', { value: '', disabled: true, selected: true });
  defaultOption.textContent = 'Choose a service';
  serviceSelect.appendChild(defaultOption);

  const summaryContainer = ctx.html('div', 'booking-summary-container', {
    class: 'booking-summary'
  });

  const paymentButton = ctx.html('button', 'booking-payment-button', {
    type: 'button',
    class: 'booking-payment-button',
    disabled: true
  });
  paymentButton.textContent = 'Pay with Stripe';

  const confirmationSection = ctx.html('div', 'booking-confirmation', {
    class: 'booking-confirmation',
    hidden: true
  });
  confirmationSection.textContent = 'Booking confirmed! Thank you for your reservation.';

  form.appendChild(dateInput);
  form.appendChild(timeInput);
  form.appendChild(serviceSelect);
  form.appendChild(summaryContainer);
  form.appendChild(paymentButton);
  form.appendChild(confirmationSection);

  container.appendChild(form);

  ctx.render('booking-root');

  ctx.expose('getDateInput', () => document.getElementById('booking-date-input'), 'returns the date input element');
  ctx.expose('getTimeInput', () => document.getElementById('booking-time-input'), 'returns the time input element');
  ctx.expose('getServiceSelect', () => document.getElementById('booking-service-select'), 'returns the service select element');
  ctx.expose('getPaymentButton', () => document.getElementById('booking-payment-button'), 'returns the payment button element');
  ctx.expose('injectBookingSummary', (summaryHtml) => {
    const el = document.getElementById('booking-summary-container');
    if (el) el.innerHTML = summaryHtml;
  }, 'injects pricing summary HTML into the summary container');
}
)(ctx); }
// <<< draw
