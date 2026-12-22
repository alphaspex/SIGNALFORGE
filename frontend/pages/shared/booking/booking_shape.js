// >>> draw
function draw(ctx) { return (
(ctx) => {
  const container = ctx.html('div', 'booking-root', { class: 'booking-component' });
  container.style.cssText = 'box-sizing:border-box;width:100%;max-width:560px;margin:0 auto;padding:24px;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#17202a;';

  const form = ctx.html('form', 'booking-form', { class: 'booking-form', novalidate: true });
  form.style.cssText = 'display:flex;flex-direction:column;gap:16px;background:#ffffff;border:1px solid #e3e8ef;border-radius:16px;padding:24px;box-shadow:0 8px 30px rgba(23,32,42,.08);';

  const dateInput = ctx.html('input', 'booking-date-input', { type: 'date', class: 'booking-input', required: true, 'aria-label': 'Booking date' });
  dateInput.style.cssText = 'width:100%;box-sizing:border-box;padding:12px 14px;border:1px solid #cbd5e1;border-radius:10px;font-size:16px;background:#fff;';

  const timeInput = ctx.html('input', 'booking-time-input', { type: 'time', class: 'booking-input', required: true, 'aria-label': 'Booking time' });
  timeInput.style.cssText = 'width:100%;box-sizing:border-box;padding:12px 14px;border:1px solid #cbd5e1;border-radius:10px;font-size:16px;background:#fff;';

  const serviceSelect = ctx.html('select', 'booking-service-select', { class: 'booking-select', required: true, 'aria-label': 'Service' });
  serviceSelect.style.cssText = 'width:100%;box-sizing:border-box;padding:12px 14px;border:1px solid #cbd5e1;border-radius:10px;font-size:16px;background:#fff;';
  const defaultOption = ctx.html('option', 'booking-service-default', { value: '', disabled: true, selected: true });
  defaultOption.textContent = 'Choose a service';
  serviceSelect.appendChild(defaultOption);

  const summaryContainer = ctx.html('div', 'booking-summary-container', { class: 'booking-summary', 'aria-live': 'polite' });
  summaryContainer.style.cssText = 'background:#f8fafc;border:1px dashed #cbd5e1;border-radius:12px;padding:16px;font-size:14px;line-height:1.5;color:#334155;min-height:48px;';
  summaryContainer.textContent = 'Select a date, time and service to see your booking summary.';

  const paymentButton = ctx.html('button', 'booking-payment-button', { type: 'button', class: 'booking-payment-button', disabled: true });
  paymentButton.textContent = 'Pay with Stripe';
  paymentButton.style.cssText = 'width:100%;padding:14px 18px;border:0;border-radius:12px;background:#635bff;color:#fff;font-size:16px;font-weight:600;cursor:pointer;';

  const confirmationSection = ctx.html('div', 'booking-confirmation', { class: 'booking-confirmation', hidden: true, role: 'status' });
  confirmationSection.textContent = 'Booking confirmed! Thank you for your reservation.';
  confirmationSection.style.cssText = 'background:#ecfdf5;border:1px solid #a7f3d0;color:#065f46;border-radius:12px;padding:16px;font-size:15px;text-align:center;';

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
  ctx.expose('injectBookingSummary', (summaryHtml) => { const el = document.getElementById('booking-summary-container'); if (el) el.innerHTML = summaryHtml; }, 'injects pricing summary HTML into the summary container');
}
)(ctx); }
// <<< draw
