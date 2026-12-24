// pages/todos/bridge.js
// Imports shared page connector and wires todo page signals to actions handlers.
// No backend route_id values exist in server_graph.json; relies on tk.* shared functions.
import { connectPage } from '../shared/shared.js';

document.addEventListener('DOMContentLoaded', () => {
  connectPage('todos', {
    todos_loaded: (todos) => actions.handleTodosLoaded(todos),
    todo_added: (todo) => actions.handleTodoAdded(todo),
    todo_toggled: ({ id, done }) => actions.handleTodoToggled({ id, done }),
    todo_deleted: (id) => actions.handleTodoDeleted(id),
    api_error: (message) => actions.handleApiError(message)
  });
});
