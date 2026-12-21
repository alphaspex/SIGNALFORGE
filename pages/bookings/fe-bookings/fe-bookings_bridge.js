// >>> wire
function wire(ctx) { return (
(ctx) => { const schema = {actor_role:'string', booking_id:'string', customer_id:'string', title:'string', status:'string', date:'string'}; ctx.endpoint('listBookings','/api/bookings',schema,'bookings-list',{method:'GET'}); ctx.endpoint('createBooking','/api/bookings',schema,'bookings-create',{method:'POST'}); ctx.endpoint('updateBooking','/api/bookings/:booking_id',schema,'bookings-update',{method:'PUT'}); ctx.route('BOOKINGS_LOAD','listBookings'); ctx.route('BOOKING_CREATE_REQUEST','createBooking'); ctx.route('BOOKING_UPDATE_REQUEST','updateBooking'); ctx.declareFlow('loadBookings',['listBookings'],'load bookings list'); ctx.declareFlow('createBookingFlow',['createBooking'],'create booking'); ctx.declareFlow('updateBookingFlow',['updateBooking'],'update booking'); }
)(ctx); }
// <<< wire
