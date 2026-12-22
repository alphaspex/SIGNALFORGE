# TitanKron V0.7

Local Services Marketplace — full-stack platform for finding local service providers, booking appointments, and leaving reviews.

## Deployment

This project is configured for Render hosting:
- Backend: Docker Web Service (Free)
- Frontend: Static Site (Free)
- Database: PostgreSQL (Free, 1 GB)

## Local Development

### Backend
```bash
cd backend
pip install -r requirements.txt
python _framework/http_server.py
```

### Frontend
Serve the `frontend/` directory with any static file server.

## Render

Push to GitHub and connect the repository to Render. The `render.yaml` blueprint will provision all services automatically.
