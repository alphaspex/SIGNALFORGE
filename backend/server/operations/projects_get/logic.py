def handle(inputs, transport):
    project = transport['call_db']('projects', 'projects_get', {'id': inputs['id']})
    return {'project': project}
