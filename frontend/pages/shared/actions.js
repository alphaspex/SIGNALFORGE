// pages/shared/actions.js
// TitanKron V0.9 PageActions Mini-Agent - Shared Todo Actions
// Provides shared todo CRUD functions backed by tk.request and shared state/events.

(function (tk) {
  'use strict';

  const DEFAULT_API_URL = window.location.origin + '/api';

  const state = {
    api_url: DEFAULT_API_URL,
    error: null,
    loading: false,
    todos: []
  };

  const subscribers = new Map();

  function notify(key, value) {
    const cbs = subscribers.get(key);
    if (cbs) {
      cbs.forEach((cb) => {
        try { cb(value); } catch (err) { console.error(err); }
      });
    }
  }

  function dispatchEvent(name, detail) {
    window.dispatchEvent(new CustomEvent(name, { bubbles: true, composed: true, detail }));
  }

  function setLoading(loading) {
    state.loading = loading;
    notify('loading', loading);
  }

  function setError(error) {
    state.error = error;
    notify('error', error);
  }

  function setTodos(todos) {
    state.todos = todos;
    notify('todos', todos);
  }

  async function fetchTodos(apiUrl) {
    const url = apiUrl || state.api_url || DEFAULT_API_URL;
    setLoading(true);
    setError(null);
    try {
      const todos = await tk.request('fetchTodos', { url });
      setTodos(Array.isArray(todos) ? todos : []);
      dispatchEvent('todos_loaded', { todos: state.todos });
      return state.todos;
    } catch (err) {
      const message = err && err.message ? err.message : String(err);
      setError(message);
      dispatchEvent('api_error', { message, source: 'fetchTodos' });
      throw err;
    } finally {
      setLoading(false);
    }
  }

  async function addTodo(apiUrl, title) {
    const url = apiUrl || state.api_url || DEFAULT_API_URL;
    setLoading(true);
    setError(null);
    try {
      const todo = await tk.request('addTodo', { url, title });
      const updated = [...state.todos, todo];
      setTodos(updated);
      dispatchEvent('todo_added', { todo });
      return todo;
    } catch (err) {
      const message = err && err.message ? err.message : String(err);
      setError(message);
      dispatchEvent('api_error', { message, source: 'addTodo' });
      throw err;
    } finally {
      setLoading(false);
    }
  }

  async function toggleTodo(apiUrl, id, done) {
    const url = apiUrl || state.api_url || DEFAULT_API_URL;
    setLoading(true);
    setError(null);
    try {
      const todo = await tk.request('toggleTodo', { url, id, done });
      const updated = state.todos.map((t) => (t.id === id ? todo : t));
      setTodos(updated);
      dispatchEvent('todo_toggled', { todo });
      return todo;
    } catch (err) {
      const message = err && err.message ? err.message : String(err);
      setError(message);
      dispatchEvent('api_error', { message, source: 'toggleTodo' });
      throw err;
    } finally {
      setLoading(false);
    }
  }

  async function deleteTodo(apiUrl, id) {
    const url = apiUrl || state.api_url || DEFAULT_API_URL;
    setLoading(true);
    setError(null);
    try {
      await tk.request('deleteTodo', { url, id });
      const updated = state.todos.filter((t) => t.id !== id);
      setTodos(updated);
      dispatchEvent('todo_deleted', { id });
      return id;
    } catch (err) {
      const message = err && err.message ? err.message : String(err);
      setError(message);
      dispatchEvent('api_error', { message, source: 'deleteTodo' });
      throw err;
    } finally {
      setLoading(false);
    }
  }

  const tkShared = {
    getState(key) {
      if (key === undefined) return { ...state };
      return state[key];
    },
    setState(key, value) {
      if (key === 'api_url') {
        state.api_url = value;
      } else if (key === 'error') {
        setError(value);
      } else if (key === 'loading') {
        setLoading(value);
      } else if (key === 'todos') {
        setTodos(value);
      } else {
        state[key] = value;
        notify(key, value);
      }
      return state[key];
    },
    subscribe(key, callback) {
      if (!subscribers.has(key)) subscribers.set(key, new Set());
      subscribers.get(key).add(callback);
      return () => {
        const cbs = subscribers.get(key);
        if (cbs) cbs.delete(callback);
      };
    },
    fetchTodos,
    addTodo,
    toggleTodo,
    deleteTodo
  };

  if (typeof tk === 'object' && tk !== null) {
    Object.assign(tk, tkShared);
  }

  return tkShared;
})(typeof tk !== 'undefined' ? tk : {});
