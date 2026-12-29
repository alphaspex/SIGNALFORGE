(function () {
  "use strict";
  function goTo(page) {
    if (tk.go) {
      tk.go(page);
    } else if (tk.navigate) {
      tk.navigate(page);
    }
  }
  async function checkAuthAndLoad() {
    var userId = null;
    try {
      if (tk.shared && tk.shared.auth_user_id) {
        userId = tk.shared.auth_user_id;
      } else if (tk.shared && typeof tk.shared.get === "function") {
        userId = tk.shared.get("auth_user_id");
      }
    } catch (e) {
      userId = null;
    }
    if (!userId) {
      goTo("auth");
      return;
    }
    const res = await tk.call("load_profile", { user_id: userId });
    if (!res || !res.ok) {
      return;
    }
    const data = res.data || {};
    if (data.is_completed === false) {
      goTo("set-profile");
    }
  }
  function bindLogout() {
    const btn = document.getElementById("logoutBtn");
    if (!btn) {
      return;
    }
    btn.addEventListener("click", async function () {
      await tk.call("do_logout", {});
      if (tk.shared && typeof tk.shared.clearAuth === "function") {
        tk.shared.clearAuth();
      }
      goTo("auth");
    });
  }
  document.addEventListener("DOMContentLoaded", function () {
    bindLogout();
    checkAuthAndLoad();
  });
})();
