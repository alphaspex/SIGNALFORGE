// >>> initAdminDashboard
function initAdminDashboard(ctx) { return (
(ctx) => {
  ctx.declareSignal('ADMIN_GET_STATS', {}, 'Fetch admin stats via bridge');
  ctx.declareSignal('ADMIN_STATS_LOADED', { stats: 'object' }, 'Admin stats loaded from bridge');
  ctx.declareSignal('ADMIN_STATS_ERROR', { error: 'string' }, 'Admin stats load failed');
  ctx.declareSignal('ADMIN_GET_USERS', {}, 'Fetch admin users via bridge');
  ctx.declareSignal('ADMIN_USERS_LOADED', { users: 'array' }, 'Admin users loaded from bridge');
  ctx.declareSignal('ADMIN_USERS_ERROR', { error: 'string' }, 'Admin users load failed');
  ctx.declareSignal('ADMIN_GET_CATEGORIES', {}, 'Fetch admin categories via bridge');
  ctx.declareSignal('ADMIN_CATEGORIES_LOADED', { categories: 'array' }, 'Admin categories loaded from bridge');
  ctx.declareSignal('ADMIN_CATEGORIES_ERROR', { error: 'string' }, 'Admin categories load failed');
  ctx.declareSignal('ADMIN_GET_REVIEWS', {}, 'Fetch admin reviews via bridge');
  ctx.declareSignal('ADMIN_REVIEWS_LOADED', { reviews: 'array' }, 'Admin reviews loaded from bridge');
  ctx.declareSignal('ADMIN_REVIEWS_ERROR', { error: 'string' }, 'Admin reviews load failed');
  ctx.declareSignal('ADMIN_GET_PROVIDERS', {}, 'Fetch admin providers via bridge');
  ctx.declareSignal('ADMIN_PROVIDERS_LOADED', { providers: 'array' }, 'Admin providers loaded from bridge');
  ctx.declareSignal('ADMIN_PROVIDERS_ERROR', { error: 'string' }, 'Admin providers load failed');
  ctx.declareSignal('ADMIN_PUT_USER', { userId: 'string', active: 'boolean' }, 'Update user status via bridge');
  ctx.declareSignal('ADMIN_USER_TOGGLED', { userId: 'string', active: 'boolean' }, 'User status toggled successfully');
  ctx.declareSignal('ADMIN_USER_TOGGLE_ERROR', { userId: 'string', error: 'string' }, 'User toggle failed');
  ctx.declareSignal('ADMIN_POST_CATEGORY', { name: 'string', description: 'string' }, 'Create a new category via bridge');
  ctx.declareSignal('ADMIN_CATEGORY_CREATED', { category: 'object' }, 'Category created successfully');
  ctx.declareSignal('ADMIN_CATEGORY_CREATE_ERROR', { error: 'string' }, 'Category creation failed');
  ctx.declareSignal('ADMIN_PUT_CATEGORY', { categoryId: 'string', name: 'string', description: 'string' }, 'Update a category via bridge');
  ctx.declareSignal('ADMIN_CATEGORY_UPDATED', { categoryId: 'string', category: 'object' }, 'Category updated successfully');
  ctx.declareSignal('ADMIN_CATEGORY_UPDATE_ERROR', { categoryId: 'string', error: 'string' }, 'Category update failed');
  ctx.declareSignal('ADMIN_PUT_REVIEW', { reviewId: 'string', status: 'string' }, 'Moderate a review via bridge');
  ctx.declareSignal('ADMIN_REVIEW_MODERATED', { reviewId: 'string', status: 'string' }, 'Review moderated successfully');
  ctx.declareSignal('ADMIN_REVIEW_MODERATE_ERROR', { reviewId: 'string', error: 'string' }, 'Review moderation failed');
  ctx.declareSignal('ADMIN_PUT_PROVIDER', { providerId: 'string', active: 'boolean' }, 'Update provider status via bridge');
  ctx.declareSignal('ADMIN_PROVIDER_UPDATED', { providerId: 'string', provider: 'object' }, 'Provider updated successfully');
  ctx.declareSignal('ADMIN_PROVIDER_UPDATE_ERROR', { providerId: 'string', error: 'string' }, 'Provider update failed');

  const loadStats = async () => {
    try {
      const result = await ctx.emit('ADMIN_GET_STATS', {});
      if (result && result.ok) {
        ctx.emit('ADMIN_STATS_LOADED', { stats: result.data || {} });
      } else {
        ctx.emit('ADMIN_STATS_ERROR', { error: result && result.error ? result.error : 'Failed to load stats' });
      }
    } catch (err) {
      ctx.emit('ADMIN_STATS_ERROR', { error: err.message || 'Unknown stats error' });
    }
  };

  const loadUsers = async () => {
    try {
      const result = await ctx.emit('ADMIN_GET_USERS', {});
      if (result && result.ok) {
        const users = result.data || [];
        ctx.shapeQuery('admin_dashboard', 'injectUserRows', users);
        ctx.emit('ADMIN_USERS_LOADED', { users });
      } else {
        ctx.emit('ADMIN_USERS_ERROR', { error: result && result.error ? result.error : 'Failed to load users' });
      }
    } catch (err) {
      ctx.emit('ADMIN_USERS_ERROR', { error: err.message || 'Unknown users error' });
    }
  };

  const loadCategories = async () => {
    try {
      const result = await ctx.emit('ADMIN_GET_CATEGORIES', {});
      if (result && result.ok) {
        const categories = result.data || [];
        ctx.shapeQuery('admin_dashboard', 'injectCategoryRows', categories);
        ctx.emit('ADMIN_CATEGORIES_LOADED', { categories });
      } else {
        ctx.emit('ADMIN_CATEGORIES_ERROR', { error: result && result.error ? result.error : 'Failed to load categories' });
      }
    } catch (err) {
      ctx.emit('ADMIN_CATEGORIES_ERROR', { error: err.message || 'Unknown categories error' });
    }
  };

  const loadReviews = async () => {
    try {
      const result = await ctx.emit('ADMIN_GET_REVIEWS', {});
      if (result && result.ok) {
        const reviews = result.data || [];
        ctx.shapeQuery('admin_dashboard', 'injectReviewRows', reviews);
        ctx.emit('ADMIN_REVIEWS_LOADED', { reviews });
      } else {
        ctx.emit('ADMIN_REVIEWS_ERROR', { error: result && result.error ? result.error : 'Failed to load reviews' });
      }
    } catch (err) {
      ctx.emit('ADMIN_REVIEWS_ERROR', { error: err.message || 'Unknown reviews error' });
    }
  };

  const loadProviders = async () => {
    try {
      const result = await ctx.emit('ADMIN_GET_PROVIDERS', {});
      if (result && result.ok) {
        const providers = result.data || [];
        ctx.shapeQuery('admin_dashboard', 'injectProviderRows', providers);
        ctx.emit('ADMIN_PROVIDERS_LOADED', { providers });
      } else {
        ctx.emit('ADMIN_PROVIDERS_ERROR', { error: result && result.error ? result.error : 'Failed to load providers' });
      }
    } catch (err) {
      ctx.emit('ADMIN_PROVIDERS_ERROR', { error: err.message || 'Unknown providers error' });
    }
  };

  const loadAll = async () => {
    await Promise.all([loadStats(), loadUsers(), loadCategories(), loadReviews(), loadProviders()]);
  };

  const toggleUserStatus = async (userId, currentActive) => {
    try {
      const result = await ctx.emit('ADMIN_PUT_USER', { userId, active: !currentActive });
      if (result && result.ok) {
        ctx.emit('ADMIN_USER_TOGGLED', { userId, active: !currentActive });
        await loadUsers();
      } else {
        ctx.emit('ADMIN_USER_TOGGLE_ERROR', { userId, error: result && result.error ? result.error : 'Failed to toggle user' });
      }
    } catch (err) {
      ctx.emit('ADMIN_USER_TOGGLE_ERROR', { userId, error: err.message || 'Unknown toggle error' });
    }
  };

  const createCategory = async (categoryData) => {
    try {
      const result = await ctx.emit('ADMIN_POST_CATEGORY', categoryData);
      if (result && result.ok) {
        ctx.emit('ADMIN_CATEGORY_CREATED', { category: result.data || {} });
        await loadCategories();
      } else {
        ctx.emit('ADMIN_CATEGORY_CREATE_ERROR', { error: result && result.error ? result.error : 'Failed to create category' });
      }
    } catch (err) {
      ctx.emit('ADMIN_CATEGORY_CREATE_ERROR', { error: err.message || 'Unknown create category error' });
    }
  };

  const updateCategory = async (categoryId, categoryData) => {
    try {
      const result = await ctx.emit('ADMIN_PUT_CATEGORY', { categoryId, ...categoryData });
      if (result && result.ok) {
        ctx.emit('ADMIN_CATEGORY_UPDATED', { categoryId, category: result.data || {} });
        await loadCategories();
      } else {
        ctx.emit('ADMIN_CATEGORY_UPDATE_ERROR', { categoryId, error: result && result.error ? result.error : 'Failed to update category' });
      }
    } catch (err) {
      ctx.emit('ADMIN_CATEGORY_UPDATE_ERROR', { categoryId, error: err.message || 'Unknown update category error' });
    }
  };

  const moderateReview = async (reviewId, status) => {
    try {
      const result = await ctx.emit('ADMIN_PUT_REVIEW', { reviewId, status });
      if (result && result.ok) {
        ctx.emit('ADMIN_REVIEW_MODERATED', { reviewId, status });
        await loadReviews();
      } else {
        ctx.emit('ADMIN_REVIEW_MODERATE_ERROR', { reviewId, error: result && result.error ? result.error : 'Failed to moderate review' });
      }
    } catch (err) {
      ctx.emit('ADMIN_REVIEW_MODERATE_ERROR', { reviewId, error: err.message || 'Unknown moderate review error' });
    }
  };

  const updateProviderStatus = async (providerId, providerData) => {
    try {
      const result = await ctx.emit('ADMIN_PUT_PROVIDER', { providerId, ...providerData });
      if (result && result.ok) {
        ctx.emit('ADMIN_PROVIDER_UPDATED', { providerId, provider: result.data || {} });
        await loadProviders();
      } else {
        ctx.emit('ADMIN_PROVIDER_UPDATE_ERROR', { providerId, error: result && result.error ? result.error : 'Failed to update provider' });
      }
    } catch (err) {
      ctx.emit('ADMIN_PROVIDER_UPDATE_ERROR', { providerId, error: err.message || 'Unknown update provider error' });
    }
  };

  const refreshStats = async () => {
    await loadStats();
  };

  ctx.on('click', 'admin-users-tbody', (e) => {
    const btn = e.target.closest('[data-toggle-user]');
    if (!btn) return;
    const userId = btn.dataset.userId;
    const active = btn.dataset.active === 'true';
    toggleUserStatus(userId, active);
  });

  ctx.on('click', 'admin-categories-tbody', (e) => {
    const btn = e.target.closest('[data-update-category]');
    if (!btn) return;
    const categoryId = btn.dataset.categoryId;
    const name = btn.dataset.categoryName;
    const description = btn.dataset.categoryDescription;
    updateCategory(categoryId, { name, description });
  });

  ctx.on('click', 'admin-reviews-tbody', (e) => {
    const btn = e.target.closest('[data-moderate-review]');
    if (!btn) return;
    const reviewId = btn.dataset.reviewId;
    const status = btn.dataset.status;
    moderateReview(reviewId, status);
  });

  ctx.on('click', 'admin-providers-tbody', (e) => {
    const btn = e.target.closest('[data-update-provider]');
    if (!btn) return;
    const providerId = btn.dataset.providerId;
    const active = btn.dataset.active === 'true';
    updateProviderStatus(providerId, { active: !active });
  });

  ctx.on('click', 'admin-dashboard', (e) => {
    if (e.target.matches('[data-refresh-stats]')) {
      refreshStats();
    }
    if (e.target.matches('[data-create-category]')) {
      const name = e.target.dataset.categoryName;
      const description = e.target.dataset.categoryDescription;
      createCategory({ name, description });
    }
  });

  loadAll();
}
)(ctx); }
// <<< initAdminDashboard

// >>> handleUserToggle
function handleUserToggle(ctx) { return (
(ctx, { userId, active }) => {
  return ctx.emit('ADMIN_PUT_USER', { userId, active: !active });
}
)(ctx); }
// <<< handleUserToggle

// >>> handleCreateCategory
function handleCreateCategory(ctx) { return (
(ctx, { name, description }) => {
  return ctx.emit('ADMIN_POST_CATEGORY', { name, description });
}
)(ctx); }
// <<< handleCreateCategory

// >>> handleUpdateCategory
function handleUpdateCategory(ctx) { return (
(ctx, { categoryId, name, description }) => {
  return ctx.emit('ADMIN_PUT_CATEGORY', { categoryId, name, description });
}
)(ctx); }
// <<< handleUpdateCategory

// >>> handleModerateReview
function handleModerateReview(ctx) { return (
(ctx, { reviewId, status }) => {
  return ctx.emit('ADMIN_PUT_REVIEW', { reviewId, status });
}
)(ctx); }
// <<< handleModerateReview

// >>> handleUpdateProvider
function handleUpdateProvider(ctx) { return (
(ctx, { providerId, active }) => {
  return ctx.emit('ADMIN_PUT_PROVIDER', { providerId, active });
}
)(ctx); }
// <<< handleUpdateProvider

// >>> handleRefreshStats
function handleRefreshStats(ctx) { return (
(ctx) => {
  return ctx.emit('ADMIN_GET_STATS', {});
}
)(ctx); }
// <<< handleRefreshStats
