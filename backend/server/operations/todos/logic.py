import os
import json


def handle(inputs, transport):
    action = transport.get('action') or inputs.get('action')

    # Health check
    if action == 'health':
        return {'status': 'ok'}

    # CORS preflight
    if action == 'options':
        return {'_response': {'status': 200, 'headers': {
            'Access-Control-Allow-Origin': os.environ.get('FRONTEND_ORIGIN', '*'),
            'Access-Control-Allow-Methods': 'GET, POST, PATCH, DELETE, OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type'
        }, 'body': ''}}

    # GET /api/todos - list todos newest first
    if action == 'list_todos':
        result = transport['call_db']('todos', 'list_todos', {})
        todos = result.get('todos', []) if isinstance(result, dict) else result
        todos_sorted = sorted(todos, key=lambda t: t.get('created_at', ''), reverse=True)
        return {'todos': todos_sorted}

    # POST /api/todos - create todo
    if action == 'create_todo':
        title = (inputs.get('title') or '').strip()
        if not title or len(title) > 100:
            return {'_response': {'status': 400, 'body': {'error': 'title is required and must be 1-100 characters'}}}
        result = transport['call_db']('todos', 'create_todo', {'title': title})
        return result if isinstance(result, dict) else {'todo': result}

    # PATCH /api/todos/:id - update done
    if action == 'update_todo_done':
        todo_id = inputs.get('id')
        done = inputs.get('done')
        if not isinstance(done, bool):
            return {'_response': {'status': 400, 'body': {'error': 'done must be a boolean'}}}
        existing = transport['call_db']('todos', 'get_todo_by_id', {'id': todo_id})
        if not existing:
            return {'_response': {'status': 404, 'body': {'error': 'todo not found'}}}
        result = transport['call_db']('todos', 'update_todo_done', {'id': todo_id, 'done': done})
        return result if isinstance(result, dict) else {'todo': result}

    # DELETE /api/todos/:id - delete todo
    if action == 'delete_todo':
        todo_id = inputs.get('id')
        existing = transport['call_db']('todos', 'get_todo_by_id', {'id': todo_id})
        if not existing:
            return {'_response': {'status': 404, 'body': {'error': 'todo not found'}}}
        result = transport['call_db']('todos', 'delete_todo', {'id': todo_id})
        return result if isinstance(result, dict) else {'todo': existing}

    return {'_response': {'status': 404, 'body': {'error': 'not found'}}}
