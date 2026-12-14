FROM python:3.12-alpine
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && adduser -D -u 10001 voter
COPY app.py .
COPY templates/ templates/

ARG APP_VERSION=1.0.0
ARG THEME_COLOR="#e4572e"
ENV APP_VERSION=${APP_VERSION} THEME_COLOR=${THEME_COLOR} PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"]
# A single process keeps the in-memory Prometheus counters together.
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--threads", "8", "app:app"]
