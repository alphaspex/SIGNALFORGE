function showToast(message,kind){document.dispatchEvent(new CustomEvent("toast-show",{detail:{message:message,kind:kind||""}}));}
function navigateTo(page){document.dispatchEvent(new CustomEvent("navigate",{detail:{page:page}}));}
function setCurrentUser(user){document.dispatchEvent(new CustomEvent("auth-changed",{detail:{user:user||null}}));}
function emitProjectChanged(id){document.dispatchEvent(new CustomEvent("project-changed",{detail:{project_id:id,selected_project_id:id}}));}
function emitIssueChanged(issue){document.dispatchEvent(new CustomEvent("issue-changed",{detail:{issue:issue||null}}));}
