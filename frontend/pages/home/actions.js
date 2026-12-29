(function () {
  "use strict";
  function go(page) {
    if (tk.go) {
      tk.go(page);
    } else if (tk.navigate) {
      tk.navigate(page);
    }
  }
  function getUserId() {
    try {
      if (tk.shared && typeof tk.shared.getAuthUserId === "function") {
        return tk.shared.getAuthUserId();
      }
    } catch (e) {}
    return null;
  }
  async function loadProfile() {
    const userId = getUserId();
    if (!userId) {
      go("auth");
      return;
    }
    const res = await tk.call("load_profile", { user_id: userId });
    if (!res || !res.ok) {
      return;
    }
    const data = res.data || {};
    if (data.is_completed === false) {
      try {
        if (tk.shared && typeof tk.shared.setProfileCompleted === "function") {
          tk.shared.setProfileCompleted(false);
        }
      } catch (e) {}
      go("set-profile");
    }
  }
  function bindLogout() {
    const btn = document.getElementById("logoutBtn");
    if (!btn) {
      return;
    }
    btn.addEventListener("click", async function () {
      await tk.call("do_logout", {});
      try {
        if (tk.shared && typeof tk.shared.clearAuth === "function") {
          tk.shared.clearAuth();
        }
      } catch (e) {}
      go("auth");
    });
  }
  document.addEventListener("DOMContentLoaded", function () {
    bindLogout();
    loadProfile();
  });
})();
