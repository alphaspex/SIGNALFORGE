const todoList = document.getElementById('todo-list');
const todoSection = document.getElementById('todo-section');
const loadingState = document.getElementById('loading-state');
const emptyState = document.getElementById('empty-state');
const errorState = document.getElementById('error-state');
const errorMessage = document.getElementById('error-message');
const todoForm = document.getElementById('todo-form');
const appToast = document.getElementById('app-toast');

if (!todoList || !todoSection || !loadingState || !emptyState || !errorState || !errorMessage || !todoForm || !appToast) {
  console.error('Missing required DOM elements in todos/actions.js');
}

function showSection(section) {
  if (!section) return;
  loadingState.hidden = true;
  emptyState.hidden = true;
  errorState.hidden = true;
  todoSection.hidden = true;
  section.hidden = false;
}

function showToast(message, type = 'success') {
  if (!appToast) return;
  appToast.setAttribute('message', message);
  appToast.setAttribute('type', type);
}

function createTodoItem(todo) {
  const item = document.createElement('sh-todo-item');
  item.setAttribute('id', 'todo-' + todo.id);
  item.setAttribute('done', String(todo.done));
  item.setAttribute('title', todo.title);
  item.setAttribute('created_at', todo.created_at);
  return item;
}

function handleTodosLoaded(todos) {
  if (!todoList || !todoSection) return;
  todoList.innerHTML = '';
  if (!todos || todos.length === 0) {
    showSection(emptyState);
    return;
  }
  const sorted = [...todos].sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
  sorted.forEach(todo => {
    todoList.appendChild(createTodoItem(todo));
  });
  showSection(todoSection);
}

function handleTodoAdded(todo) {
  if (!todoList || !todoSection || !todoForm) return;
  todoList.appendChild(createTodoItem(todo));
  todoForm.reset();
  showSection(todoSection);
  showToast('Todo added', 'success');
}

function handleTodoToggled({ id, done }) {
  if (!todoList) return;
  const item = document.getElementById('todo-' + id);
  if (item) item.setAttribute('done', String(done));
}

function handleTodoDeleted(id) {
  if (!todoList) return;
  const item = document.getElementById('todo-' + id);
  if (item) item.remove();
  if (todoList.children.length === 0 && todoSection) {
    showSection(emptyState);
  }
  showToast('Todo deleted', 'success');
}

function handleApiError(message) {
  if (!errorMessage) return;
  errorMessage.textContent = message;
  showSection(errorState);
}

async function fetchTodos() {
  await tk.request('list_todos_route', {});
}

async function addTodo(title) {
  await tk.request('create_todo_route', { title });
}

async function toggleTodo(id, done) {
  await tk.request('update_todo_route', { id, done });
}

async function deleteTodo(id) {
  await tk.request('delete_todo_route', { id });
}

tk.on('todos_loaded', handleTodosLoaded);
tk.on('todo_added', handleTodoAdded);
tk.on('todo_toggled', handleTodoToggled);
tk.on('todo_deleted', handleTodoDeleted);
tk.on('api_error', handleApiError);
