(function () {
  "use strict";
  function getUserId() {
    try {
      if (tk.shared && typeof tk.shared.getAuthUserId === "function") {
        return tk.shared.getAuthUserId();
      }
    } catch (e) {}
    return null;
  }
  function goHome() {
    if (tk && typeof tk.go === "function") { tk.go("home"); return; }
    if (tk && typeof tk.navigate === "function") { tk.navigate("home"); }
  }
  async function loadProfile() {
    var uid = getUserId();
    if (!uid) { return; }
    const res = await tk.call("page_load", { user_id: Number(uid) });
    if (!res || !res.ok || !res.data) { return; }
    var d = res.data;
    if (d.is_completed) { goHome(); return; }
    if (d.first_name) { document.getElementById("first-name").value = d.first_name; }
    if (d.last_name) { document.getElementById("last-name").value = d.last_name; }
    if (d.age !== null && d.age !== undefined) { document.getElementById("age").value = String(d.age); }
    if (d.nickname) { document.getElementById("nickname").value = d.nickname; }
  }
  async function saveProfile() {
    var uid = getUserId();
    if (!uid) { return; }
    var ageRaw = document.getElementById("age").value.trim();
    const res = await tk.call("save_submit", {
      user_id: Number(uid),
      first_name: document.getElementById("first-name").value.trim() || null,
      last_name: document.getElementById("last-name").value.trim() || null,
      age: ageRaw === "" ? null : Number(ageRaw),
      nickname: document.getElementById("nickname").value.trim() || null
    });
    if (res && res.ok && res.data && res.data.is_completed) { goHome(); return; }
    document.getElementById("form-message").textContent = "Profile saved but not yet complete.";
  }
  function bind() {
    var btn = document.getElementById("save-btn");
    if (btn) { btn.addEventListener("click", saveProfile); }
    loadProfile();
  }
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", bind); }
  else { bind(); }
})();
