(function () {
  function vals() {
    return {
      email: document.getElementById("auth_email").value,
      password: document.getElementById("auth_password").value
    };
  }
  function failMsg(res) {
    if (res.error) return String(res.error);
    if (res.data && res.data.error) return String(res.data.error);
    return "Request failed";
  }
  function showError(msg) {
    document.getElementById("auth_error").textContent = msg;
  }
  async function onLogin() {
    showError("");
    var v = vals();
    const res = await tk.call("auth_login", { email: v.email, password: v.password });
    if (res.ok) {
      var d = res.data || {};
      var done = d.profile_completed === true;
      tk.shared.setAuthUserId(d.user_id);
      tk.shared.setProfileCompleted(done);
      if (done) tk.go("home");
      else tk.go("set-profile");
    } else {
      showError(failMsg(res));
    }
  }
  async function onRegister() {
    showError("");
    var v = vals();
    const res = await tk.call("auth_register", { email: v.email, password: v.password });
    if (res.ok) {
      var d = res.data || {};
      tk.shared.setAuthUserId(d.user_id);
      tk.shared.setProfileCompleted(false);
      tk.go("set-profile");
    } else {
      showError(failMsg(res));
    }
  }
  document.getElementById("auth_login_btn").addEventListener("click", onLogin);
  document.getElementById("auth_register_btn").addEventListener("click", onRegister);
})();
