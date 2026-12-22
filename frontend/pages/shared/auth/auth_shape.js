// >>> draw
function draw(ctx) { return (
(ctx) => {
  const container = ctx.html('div', 'auth-component', {
    class: 'auth-component',
    role: 'region',
    'aria-label': 'Authentication'
  });

  const roleSelect = ctx.html('select', 'auth-role-select', {
    class: 'auth-role-select',
    'aria-label': 'Select your role'
  });
  const customerOption = ctx.html('option', 'auth-role-customer', { value: 'customer' }, 'Customer');
  const providerOption = ctx.html('option', 'auth-role-provider', { value: 'provider' }, 'Service Provider');
  roleSelect.appendChild(customerOption);
  roleSelect.appendChild(providerOption);

  const loginForm = ctx.html('form', 'auth-login-form', {
    class: 'auth-form auth-login-form',
    'aria-label': 'Login form'
  });
  const loginTitle = ctx.html('h3', 'auth-login-title', {}, 'Login');
  const loginEmail = ctx.html('input', 'auth-login-email', {
    type: 'email',
    placeholder: 'Email',
    required: true,
    'aria-label': 'Email'
  });
  const loginPassword = ctx.html('input', 'auth-login-password', {
    type: 'password',
    placeholder: 'Password',
    required: true,
    'aria-label': 'Password'
  });
  const loginSubmit = ctx.html('button', 'auth-login-submit', { type: 'submit' }, 'Sign In');
  loginForm.appendChild(loginTitle);
  loginForm.appendChild(loginEmail);
  loginForm.appendChild(loginPassword);
  loginForm.appendChild(loginSubmit);

  const signupForm = ctx.html('form', 'auth-signup-form', {
    class: 'auth-form auth-signup-form',
    'aria-label': 'Signup form'
  });
  const signupTitle = ctx.html('h3', 'auth-signup-title', {}, 'Sign Up');
  const signupName = ctx.html('input', 'auth-signup-name', {
    type: 'text',
    placeholder: 'Full Name',
    required: true,
    'aria-label': 'Full Name'
  });
  const signupEmail = ctx.html('input', 'auth-signup-email', {
    type: 'email',
    placeholder: 'Email',
    required: true,
    'aria-label': 'Email'
  });
  const signupPassword = ctx.html('input', 'auth-signup-password', {
    type: 'password',
    placeholder: 'Password',
    required: true,
    'aria-label': 'Password'
  });
  const signupSubmit = ctx.html('button', 'auth-signup-submit', { type: 'submit' }, 'Create Account');
  signupForm.appendChild(signupTitle);
  signupForm.appendChild(signupName);
  signupForm.appendChild(signupEmail);
  signupForm.appendChild(signupPassword);
  signupForm.appendChild(signupSubmit);

  const googleButton = ctx.html('button', 'auth-google-button', {
    class: 'auth-google-button',
    type: 'button',
    'aria-label': 'Sign in with Google'
  }, 'Sign in with Google');

  const forgotPasswordForm = ctx.html('form', 'auth-forgot-password-form', {
    class: 'auth-form auth-forgot-password-form',
    'aria-label': 'Forgot password form'
  });
  const forgotTitle = ctx.html('h3', 'auth-forgot-title', {}, 'Forgot Password');
  const forgotEmail = ctx.html('input', 'auth-forgot-email', {
    type: 'email',
    placeholder: 'Email',
    required: true,
    'aria-label': 'Email'
  });
  const forgotSubmit = ctx.html('button', 'auth-forgot-submit', { type: 'submit' }, 'Reset Password');
  forgotPasswordForm.appendChild(forgotTitle);
  forgotPasswordForm.appendChild(forgotEmail);
  forgotPasswordForm.appendChild(forgotSubmit);

  const messageContainer = ctx.html('div', 'auth-message', {
    class: 'auth-message',
    'aria-live': 'polite'
  });

  container.appendChild(roleSelect);
  container.appendChild(loginForm);
  container.appendChild(signupForm);
  container.appendChild(googleButton);
  container.appendChild(forgotPasswordForm);
  container.appendChild(messageContainer);

  ctx.expose('getRoleSelect', () => roleSelect, 'Returns the role selection <select> element');
  ctx.expose('getLoginForm', () => loginForm, 'Returns the login <form> element');
  ctx.expose('getSignupForm', () => signupForm, 'Returns the signup <form> element');
  ctx.expose('getGoogleButton', () => googleButton, 'Returns the Google OAuth <button> element');
  ctx.expose('getForgotPasswordForm', () => forgotPasswordForm, 'Returns the forgot password <form> element');
  ctx.expose('injectAuthMessage', (text, type = 'info') => {
    messageContainer.textContent = text;
    messageContainer.className = 'auth-message auth-message--' + type;
    messageContainer.setAttribute('role', 'alert');
  }, 'Injects an auth status message into the message container');

  ctx.render('auth-component');
}
)(ctx); }
// <<< draw

// >>> style
function style(ctx) { return (
(ctx) => {
  const style = document.createElement('style');
  style.textContent = `
    .auth-component {
      display: flex;
      flex-direction: column;
      gap: 1rem;
      padding: 1rem;
      max-width: 400px;
      margin: 0 auto;
      font-family: system-ui, -apple-system, sans-serif;
    }
    .auth-role-select {
      padding: 0.5rem;
      font-size: 1rem;
      border: 1px solid #ccc;
      border-radius: 4px;
    }
    .auth-form {
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
      padding: 1rem;
      border: 1px solid #ddd;
      border-radius: 8px;
      background: #fff;
    }
    .auth-form h3 {
      margin: 0 0 0.5rem 0;
      font-size: 1.25rem;
      color: #111;
    }
    .auth-form input {
      padding: 0.5rem;
      font-size: 1rem;
      border: 1px solid #ccc;
      border-radius: 4px;
    }
    .auth-form button[type="submit"] {
      padding: 0.5rem 1rem;
      font-size: 1rem;
      background: #2563eb;
      color: #fff;
      border: none;
      border-radius: 4px;
      cursor: pointer;
    }
    .auth-form button[type="submit"]:hover {
      background: #1d4ed8;
    }
    .auth-google-button {
      padding: 0.5rem 1rem;
      font-size: 1rem;
      background: #fbbf24;
      color: #111;
      border: 1px solid #d97706;
      border-radius: 4px;
      cursor: pointer;
    }
    .auth-google-button:hover {
      background: #f59e0b;
    }
    .auth-message {
      padding: 0.75rem;
      border-radius: 4px;
      font-size: 0.9rem;
      text-align: center;
      display: none;
    }
    .auth-message--info {
      display: block;
      background: #dbeafe;
      color: #1e40af;
      border: 1px solid #bfdbfe;
    }
    .auth-message--error {
      display: block;
      background: #fee2e2;
      color: #991b1b;
      border: 1px solid #fecaca;
    }
    .auth-message--success {
      display: block;
      background: #d1fae5;
      color: #065f46;
      border: 1px solid #a7f3d0;
    }
    @media (max-width: 480px) {
      .auth-component {
        padding: 0.5rem;
      }
    }
  `;
  document.head.appendChild(style);
}
)(ctx); }
// <<< style
