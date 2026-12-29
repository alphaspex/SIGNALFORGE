(function () {
  "use strict";
  function byId(id) { return document.getElementById(id); }
  var currentUserId = null;
  function sharedUserId() {
    try {
      if (typeof tk.getShared === "function") {
        var v = tk.getShared("user_id");
        if (typeof v === "number") return v;
        var u = tk.getShared("user");
        if (u && typeof u.id === "number") return u.id;
      }
    } catch (e) {}
    return currentUserId;
  }
  function userIdFrom(payload) {
    if (payload && typeof payload.user_id === "number") return payload.user_id;
    if (payload && payload.user && typeof payload.user.id === "number") return payload.user.id;
    return sharedUserId();
  }
  function setCompleted() {
    try { if (typeof tk.setShared === "function") tk.setShared("profile_completed", true); } catch (e) {}
    try { if (tk.shared) tk.shared.profile_completed = true; } catch (e) {}
  }
  function showError(msg) {
    var e = byId("profile-error");
    if (!e) return;
    e.textContent = msg || "";
    e.style.display = msg ? "block" : "none";
  }
  function prefill(data) {
    if (!data) return;
    if (typeof data.first_name === "string") byId("first_name").value = data.first_name;
    if (typeof data.last_name === "string") byId("last_name").value = data.last_name;
    if (typeof data.age === "number") byId("age").value = String(data.age);
    if (typeof data.nickname === "string") byId("nickname").value = data.nickname;
  }
  async function loadProfile(userId) {
    if (typeof userId !== "number") return;
    currentUserId = userId;
    var res = await tk.call("getProfile", { user_id: userId });
    if (res && res.ok && res.data) {
      prefill(res.data);
      if (res.data.profile_completed === true) setCompleted();
    } else if (res && !res.ok) {
      showError("Could not load your profile. Please try again.");
    }
  }
  async function saveProfile(event) {
    event.preventDefault();
    var firstName = byId("first_name").value.trim();
    var lastName = byId("last_name").value.trim();
    var ageRaw = byId("age").value.trim();
    var nickname = byId("nickname").value.trim();
    if (!firstName || !lastName || !ageRaw || !nickname) { showError("All fields are required."); return; }
    var age = parseInt(ageRaw, 10);
    if (isNaN(age)) { showError("Age must be a number."); return; }
    var userId = sharedUserId();
    if (typeof userId !== "number") { showError("Please sign in again."); return; }
    showError("");
    var res = await tk.call("updateProfile", { user_id: userId, first_name: firstName, last_name: lastName, age: age, nickname: nickname });
    if (res && res.ok && res.data && res.data.profile_completed === true) {
      setCompleted();
      tk.emit("profile:completed", { profile_completed: true });
      if (typeof tk.navigate === "function") tk.navigate("home");
      else if (typeof tk.go === "function") tk.go("home");
    } else {
      showError("Could not save your profile. Please try again.");
    }
  }
  function init() {
    var form = byId("profile-form");
    if (form) form.addEventListener("submit", saveProfile);
    if (typeof tk.on === "function") {
      tk.on("auth:changed", function (payload) { loadProfile(userIdFrom(payload)); });
      tk.on("profile:completed", function () { setCompleted(); });
    }
    loadProfile(sharedUserId());
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
