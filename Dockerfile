# Provider-neutral container image for this exported repo.
# Works on any container host, VPS, or custom setup that runs Docker/OCI images.
# Runtime contract (injected at export): python _framework/http_server.py
# Bind env vars: HOST (default 0.0.0.0), PORT (default 8000)
# Health endpoint: GET /_framework/health

FROM python:3.12-slim-bookworm

WORKDIR /app

COPY . .

# Defaults only — hosts may override HOST/PORT at runtime (e.g. $PORT injected by platform).
# The server entrypoint reads HOST/PORT from the environment at startup.
ENV HOST=0.0.0.0 \
    PORT=8000

EXPOSE 8000

# Use only the Python standard library (no curl/wget assumed in slim image).
# Respects $PORT/$HOST env vars with the same defaults as the server.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; port=os.environ.get('PORT','8000'); urllib.request.urlopen(f\"http://127.0.0.1:{port}/_framework/health\", timeout=4)" || exit 1

CMD ["python", "_framework/http_server.py"]
