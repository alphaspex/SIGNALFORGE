# FlowBoard

FlowBoard is a host-agnostic web app with `pages/` frontend and `server/` backend.

Runtime contract:
- Start: `python _framework/http_server.py`
- Bind: `HOST` (default `0.0.0.0`), `PORT` (default `8000`)
- Health: `GET /_framework/health`

## Docker

```bash
docker compose up --build
```

Then open http://localhost:8000
