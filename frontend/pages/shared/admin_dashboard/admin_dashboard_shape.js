// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div', 'admin-dashboard', {
    class: 'admin-dashboard',
    role: 'main',
    'aria-label': 'Admin Dashboard'
  });

  // Stats cards section
  const statsSection = ctx.html('section', 'admin-stats-section', {
    class: 'admin-stats-section',
    'aria-label': 'Overview statistics'
  });
  const statsTitle = ctx.html('h2', 'admin-stats-title', {
    class: 'admin-stats-title'
  }, 'Overview');
  const statsGrid = ctx.html('div', 'admin-stats-grid', {
    class: 'admin-stats-grid'
  });
  statsSection.appendChild(statsTitle);
  statsSection.appendChild(statsGrid);

  // Tables container
  const tablesContainer = ctx.html('div', 'admin-tables-container', {
    class: 'admin-tables-container'
  });

  // Users table
  const usersSection = ctx.html('section', 'admin-users-section', {
    class: 'admin-table-section',
    'aria-label': 'Users management'
  });
  const usersTitle = ctx.html('h2', 'admin-users-title', {
    class: 'admin-table-title'
  }, 'Users');
  const usersTableWrap = ctx.html('div', 'admin-users-table-wrap', {
    class: 'admin-table-wrap'
  });
  const usersTable = ctx.html('table', 'admin-users-table', {
    class: 'admin-table',
    role: 'grid',
    'aria-label': 'Users table'
  });
  const usersThead = ctx.html('thead', 'admin-users-thead');
  const usersTrHead = ctx.html('tr', 'admin-users-tr-head');
  ['ID', 'Name', 'Email', 'Role', 'Status', 'Joined'].forEach(text => {
    const th = ctx.html('th', `admin-users-th-${text.toLowerCase()}`, {
      scope: 'col'
    }, text);
    usersTrHead.appendChild(th);
  });
  usersThead.appendChild(usersTrHead);
  const usersTbody = ctx.html('tbody', 'admin-users-tbody');
  usersTable.appendChild(usersThead);
  usersTable.appendChild(usersTbody);
  usersTableWrap.appendChild(usersTable);
  usersSection.appendChild(usersTitle);
  usersSection.appendChild(usersTableWrap);

  // Categories table
  const categoriesSection = ctx.html('section', 'admin-categories-section', {
    class: 'admin-table-section',
    'aria-label': 'Categories management'
  });
  const categoriesTitle = ctx.html('h2', 'admin-categories-title', {
    class: 'admin-table-title'
  }, 'Categories');
  const categoriesTableWrap = ctx.html('div', 'admin-categories-table-wrap', {
    class: 'admin-table-wrap'
  });
  const categoriesTable = ctx.html('table', 'admin-categories-table', {
    class: 'admin-table',
    role: 'grid',
    'aria-label': 'Categories table'
  });
  const categoriesThead = ctx.html('thead', 'admin-categories-thead');
  const categoriesTrHead = ctx.html('tr', 'admin-categories-tr-head');
  ['ID', 'Name', 'Slug', 'Items', 'Created'].forEach(text => {
    const th = ctx.html('th', `admin-categories-th-${text.toLowerCase()}`, {
      scope: 'col'
    }, text);
    categoriesTrHead.appendChild(th);
  });
  categoriesThead.appendChild(categoriesTrHead);
  const categoriesTbody = ctx.html('tbody', 'admin-categories-tbody');
  categoriesTable.appendChild(categoriesThead);
  categoriesTable.appendChild(categoriesTbody);
  categoriesTableWrap.appendChild(categoriesTable);
  categoriesSection.appendChild(categoriesTitle);
  categoriesSection.appendChild(categoriesTableWrap);

  // Reviews table
  const reviewsSection = ctx.html('section', 'admin-reviews-section', {
    class: 'admin-table-section',
    'aria-label': 'Reviews moderation'
  });
  const reviewsTitle = ctx.html('h2', 'admin-reviews-title', {
    class: 'admin-table-title'
  }, 'Reviews Moderation');
  const reviewsTableWrap = ctx.html('div', 'admin-reviews-table-wrap', {
    class: 'admin-table-wrap'
  });
  const reviewsTable = ctx.html('table', 'admin-reviews-table', {
    class: 'admin-table',
    role: 'grid',
    'aria-label': 'Reviews table'
  });
  const reviewsThead = ctx.html('thead', 'admin-reviews-thead');
  const reviewsTrHead = ctx.html('tr', 'admin-reviews-tr-head');
  ['ID', 'User', 'Provider', 'Rating', 'Comment', 'Status', 'Date'].forEach(text => {
    const th = ctx.html('th', `admin-reviews-th-${text.toLowerCase()}`, {
      scope: 'col'
    }, text);
    reviewsTrHead.appendChild(th);
  });
  reviewsThead.appendChild(reviewsTrHead);
  const reviewsTbody = ctx.html('tbody', 'admin-reviews-tbody');
  reviewsTable.appendChild(reviewsThead);
  reviewsTable.appendChild(reviewsTbody);
  reviewsTableWrap.appendChild(reviewsTable);
  reviewsSection.appendChild(reviewsTitle);
  reviewsSection.appendChild(reviewsTableWrap);

  // Providers table
  const providersSection = ctx.html('section', 'admin-providers-section', {
    class: 'admin-table-section',
    'aria-label': 'Providers management'
  });
  const providersTitle = ctx.html('h2', 'admin-providers-title', {
    class: 'admin-table-title'
  }, 'Providers');
  const providersTableWrap = ctx.html('div', 'admin-providers-table-wrap', {
    class: 'admin-table-wrap'
  });
  const providersTable = ctx.html('table', 'admin-providers-table', {
    class: 'admin-table',
    role: 'grid',
    'aria-label': 'Providers table'
  });
  const providersThead = ctx.html('thead', 'admin-providers-thead');
  const providersTrHead = ctx.html('tr', 'admin-providers-tr-head');
  ['ID', 'Business Name', 'Category', 'Rating', 'Status', 'Joined'].forEach(text => {
    const th = ctx.html('th', `admin-providers-th-${text.toLowerCase().replace(' ', '-')}`, {
      scope: 'col'
    }, text);
    providersTrHead.appendChild(th);
  });
  providersThead.appendChild(providersTrHead);
  const providersTbody = ctx.html('tbody', 'admin-providers-tbody');
  providersTable.appendChild(providersThead);
  providersTable.appendChild(providersTbody);
  providersTableWrap.appendChild(providersTable);
  providersSection.appendChild(providersTitle);
  providersSection.appendChild(providersTableWrap);

  // Assemble
  tablesContainer.appendChild(usersSection);
  tablesContainer.appendChild(categoriesSection);
  tablesContainer.appendChild(reviewsSection);
  tablesContainer.appendChild(providersSection);

  root.appendChild(statsSection);
  root.appendChild(tablesContainer);

  ctx.render('main');

  // Exposed DOM helpers
  ctx.expose('getStatsCards', () => statsGrid, 'Returns the stats cards grid container element');
  ctx.expose('getUsersTable', () => usersTable, 'Returns the users table element');
  ctx.expose('getCategoriesTable', () => categoriesTable, 'Returns the categories table element');
  ctx.expose('getReviewsTable', () => reviewsTable, 'Returns the reviews table element');
  ctx.expose('getProvidersTable', () => providersTable, 'Returns the providers table element');
  ctx.expose('injectUserRows', (rows) => {
    usersTbody.innerHTML = '';
    rows.forEach(row => {
      const tr = ctx.html('tr', `admin-users-tr-${row.id}`, {
        role: 'row'
      });
      ['id', 'name', 'email', 'role', 'status', 'joined'].forEach(key => {
        const td = ctx.html('td', `admin-users-td-${row.id}-${key}`, {
          role: 'gridcell'
        }, String(row[key] ?? ''));
        tr.appendChild(td);
      });
      usersTbody.appendChild(tr);
    });
  }, 'Injects user rows into the users table tbody');
  ctx.expose('injectCategoryRows', (rows) => {
    categoriesTbody.innerHTML = '';
    rows.forEach(row => {
      const tr = ctx.html('tr', `admin-categories-tr-${row.id}`, {
        role: 'row'
      });
      ['id', 'name', 'slug', 'items', 'created'].forEach(key => {
        const td = ctx.html('td', `admin-categories-td-${row.id}-${key}`, {
          role: 'gridcell'
        }, String(row[key] ?? ''));
        tr.appendChild(td);
      });
      categoriesTbody.appendChild(tr);
    });
  }, 'Injects category rows into the categories table tbody');
  ctx.expose('injectReviewRows', (rows) => {
    reviewsTbody.innerHTML = '';
    rows.forEach(row => {
      const tr = ctx.html('tr', `admin-reviews-tr-${row.id}`, {
        role: 'row'
      });
      ['id', 'user', 'provider', 'rating', 'comment', 'status', 'date'].forEach(key => {
        const td = ctx.html('td', `admin-reviews-td-${row.id}-${key}`, {
          role: 'gridcell'
        }, String(row[key] ?? ''));
        tr.appendChild(td);
      });
      reviewsTbody.appendChild(tr);
    });
  }, 'Injects review rows into the reviews table tbody');
  ctx.expose('injectProviderRows', (rows) => {
    providersTbody.innerHTML = '';
    rows.forEach(row => {
      const tr = ctx.html('tr', `admin-providers-tr-${row.id}`, {
        role: 'row'
      });
      ['id', 'business-name', 'category', 'rating', 'status', 'joined'].forEach(key => {
        const td = ctx.html('td', `admin-providers-td-${row.id}-${key}`, {
          role: 'gridcell'
        }, String(row[key] ?? ''));
        tr.appendChild(td);
      });
      providersTbody.appendChild(tr);
    });
  }, 'Injects provider rows into the providers table tbody');
}
)(ctx); }
// <<< draw
