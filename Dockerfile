FROM python:3.12-slim
WORKDIR /app
COPY . /app
EXPOSE 8000
ENV HOST=0.0.0.0 PORT=8000
CMD ["python", "_framework/http_server.py"]
