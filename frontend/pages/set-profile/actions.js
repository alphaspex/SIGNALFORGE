(function () {
  "use strict";
  function getAuthUserId() {
    try {
      if (tk.state && typeof tk.state.get === "function") {
        return tk.state.get("auth_user_id");
      }
    } catch (e) {}
    try { return localStorage.getItem("auth_user_id"); } catch (e) {}
    return null;
  }
  function setCompleted(v) {
    try {
      if (tk.state && typeof tk.state.set === "function") {
        tk.state.set("profile_completed", v);
        return;
      }
    } catch (e) {}
    try { localStorage.setItem("profile_completed", v ? "1" : "0"); } catch (e) {}
  }
  function go(page) {
    if (typeof tk.go === "function") { tk.go(page); return; }
    if (typeof tk.navigate === "function") { tk.navigate(page); return; }
    window.location.hash = "#/" + page;
  }
  function showMessage(t) {
    var el = document.getElementById("form-message");
    if (el) { el.textContent = t; }
  }
  async function handlePageLoad() {
    var authId = getAuthUserId();
    if (!authId) { go("auth"); return; }
    var uid = Number(authId);
    if (!uid) { go("auth"); return; }
    var res = await tk.call("page_load", { user_id: uid });
    if (!res || !res.ok || !res.data) { return; }
    var d = res.data;
    if (d.is_completed) { setCompleted(true); go("home"); return; }
    if (d.first_name) { document.getElementById("first-name").value = d.first_name; }
    if (d.last_name) { document.getElementById("last-name").value = d.last_name; }
    if (d.age !== null && d.age !== undefined) { document.getElementById("age").value = String(d.age); }
    if (d.nickname) { document.getElementById("nickname").value = d.nickname; }
  }
  async function handleSave() {
    var authId = getAuthUserId();
    if (!authId) { go("auth"); return; }
    var firstEl = document.getElementById("first-name");
    var lastEl = document.getElementById("last-name");
    var ageEl = document.getElementById("age");
    var nickEl = document.getElementById("nickname");
    var ageRaw = ageEl.value.trim();
    var payload = {
      user_id: Number(authId),
      first_name: firstEl.value.trim() || null,
      last_name: lastEl.value.trim() || null,
      age: ageRaw === "" ? null : Number(ageRaw),
      nickname: nickEl.value.trim() || null
    };
    var res = await tk.call("save_submit", payload);
    if (res && res.ok && res.data && res.data.is_completed) {
      setCompleted(true);
      go("home");
    } else {
      showMessage("Profile saved but not yet complete.");
    }
  }
  document.addEventListener("DOMContentLoaded", handlePageLoad);
  var btn = document.getElementById("save-btn");
  if (btn) { btn.addEventListener("click", handleSave); }
})();
