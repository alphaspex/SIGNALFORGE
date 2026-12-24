// pages/todos/bridge.js
// Wires todo page signals to verified backend endpoints.
// All endpoint URLs, HTTP methods, and route_id values match server_graph.json.
import { connectPage } from '../shared/shared.js';

// Declarations for engine.js to register endpoints into bus.js
declarations = {
  endpoints: {
    health_check: { url: '/health', method: 'GET', route_id: 'health_check', schema: {} },
    list_todos_route: { url: '/api/todos', method: 'GET', route_id: 'list_todos_route', schema: {} },
    create_todo_route: { url: '/api/todos', method: 'POST', route_id: 'create_todo_route', schema: { title: { not_empty: true, min_length: 1, max_length: 100 } } },
    update_todo_route: { url: '/api/todos/:id', method: 'PATCH', route_id: 'update_todo_route', schema: { id: { not_empty: true }, done: { not_empty: true } } },
    delete_todo_route: { url: '/api/todos/:id', method: 'DELETE', route_id: 'delete_todo_route', schema: { id: { not_empty: true } } }
  },
  routes: [
    { from: 'todos_loaded', to: 'list_todos_route' },
    { from: 'todo_added', to: 'create_todo_route' },
    { from: 'todo_toggled', to: 'update_todo_route' },
    { from: 'todo_deleted', to: 'delete_todo_route' }
  ],
  rules: [
    { field: 'title', not_empty: true, min_length: 1, max_length: 100 },
    { field: 'id', not_empty: true },
    { field: 'done', not_empty: true }
  ]
};

document.addEventListener('DOMContentLoaded', () => {
  connectPage('todos', {
    todos_loaded: (todos) => actions.handleTodosLoaded(todos),
    todo_added: (todo) => actions.handleTodoAdded(todo),
    todo_toggled: ({ id, done }) => actions.handleTodoToggled({ id, done }),
    todo_deleted: (id) => actions.handleTodoDeleted(id),
    api_error: (message) => actions.handleApiError(message)
  });
});

// Custom response adapter for health check endpoint
tk.on('health_checked', (payload) => {
  console.log('Health check response:', payload);
});
