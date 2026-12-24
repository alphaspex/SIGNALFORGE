(function () {
  'use strict';

  function getNavbarElements() {
    return Array.prototype.slice.call(document.querySelectorAll('sh-navbar'));
  }

  function syncNavbar() {
    var navbars = getNavbarElements();
    if (!navbars.length) return;
    var user = null;
    try { user = tk.getState('currentUser'); } catch (e) { user = null; }
    var name = '';
    var role = '';
    if (user && typeof user === 'object') {
      name = user.name || user.username || user.email || '';
      role = user.role || '';
    }
    var currentPage = '';
    try { currentPage = tk.page || ''; } catch (e) { currentPage = ''; }
    navbars.forEach(function (el) {
      if (name) el.setAttribute('user-name', String(name));
      else el.removeAttribute('user-name');
      if (role) el.setAttribute('user-role', String(role));
      else el.removeAttribute('user-role');
      if (currentPage) el.setAttribute('current-page', String(currentPage));
    });
  }

  function clearAuth() {
    try { tk.setState('token', null); } catch (e) {}
    try { tk.setState('currentUser', null); } catch (e) {}
    syncNavbar();
  }

  document.addEventListener('sh-logout', function () {
    clearAuth();
  });

  try {
    tk.on('unauthorized', function () {
      clearAuth();
    });
  } catch (e) {}

  ['token', 'currentUser', 'apiBaseUrl', 'selectedProjectId'].forEach(function (key) {
    try {
      tk.onState(key, function () { syncNavbar(); });
    } catch (e) {}
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', syncNavbar);
  } else {
    syncNavbar();
  }
})();
