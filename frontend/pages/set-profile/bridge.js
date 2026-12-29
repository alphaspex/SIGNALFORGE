(function () {
  tk.registerEndpoint("load-profile", "/api/profile/me", {}, "profile_me", { method: "GET" });
  tk.registerEndpoint("save-profile", "/api/profile/save", {"age": "int", "first_name": "string", "last_name": "string", "nickname": "string"}, "profile_save", { method: "POST" });

  tk.registerRoute("load-profile", "profile_me");
  tk.registerRoute("save-profile", "profile_save");
  tk.registerRoute("redirect-login-register", "login-register");
  tk.registerRoute("redirect-home", "home");

  tk.registerValidator(function (payload, signal) {
    var p = payload || {};
    if (signal === "load-profile") {
      return { ok: true };
    }
    if (signal === "save-profile") {
      if (typeof p.first_name !== "string" || !p.first_name.trim()) return { ok: false, message: "First name is required" };
      if (typeof p.last_name !== "string" || !p.last_name.trim()) return { ok: false, message: "Last name is required" };
      if (typeof p.nickname !== "string" || !p.nickname.trim()) return { ok: false, message: "Nickname is required" };
      if (typeof p.age !== "number" || !Number.isInteger(p.age) || p.age <= 0) return { ok: false, message: "Age must be a positive integer" };
      return { ok: true };
    }
    return { ok: true };
  });
})();
