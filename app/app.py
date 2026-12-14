import os
import socket
import time
from datetime import datetime, timezone
from threading import Lock

import redis
from flask import Flask, Response, render_template, request
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Gauge, generate_latest
from redis.backoff import NoBackoff
from redis.retry import Retry


def create_app():
    app = Flask(__name__)
    host = os.getenv("REDIS_HOST")
    password = os.getenv("REDIS_PASSWORD")
    db = None
    if host:
        # Kubernetes service links may set REDIS_PORT to tcp://host:port.
        db = redis.Redis(
            host=host, port=int(os.getenv("REDIS_PORT", "6379").rsplit(":", 1)[-1]),
            password=password, socket_connect_timeout=1, socket_timeout=1,
            retry=Retry(NoBackoff(), 0),
        )
    counts = {"cats": 0, "dogs": 0}
    lock = Lock()
    info = {
        "version": os.getenv("APP_VERSION", "1.0.0"),
        "hostname": socket.gethostname(),
        "title": os.getenv("APP_TITLE", "Cats vs Dogs"),
        "message": os.getenv("WELCOME_MESSAGE", "Which team gets your vote?"),
        "environment": os.getenv("APP_ENVIRONMENT", "development"),
        "storage": "redis" if db else "memory",
        "db_credential_loaded": bool(password),
    }

    registry = CollectorRegistry()
    requests = Counter("http_requests_total", "HTTP requests",
                       ["method", "endpoint", "status"], registry=registry)
    votes = Counter("cats_dogs_votes_total", "Votes cast", ["option"], registry=registry)
    for option in counts:
        votes.labels(option)
    version = Gauge("cats_dogs_app_info", "Running version", ["version"], registry=registry)
    version.labels(info["version"]).set(1)

    @app.after_request
    def record_request(response):
        endpoint = request.url_rule.rule if request.url_rule else "unmatched"
        requests.labels(request.method, endpoint, response.status_code).inc()
        return response

    @app.errorhandler(redis.RedisError)
    def redis_unavailable(error):
        return {"error": "Storage unavailable"}, 503

    @app.get("/healthz")
    def health():
        return "ok"

    @app.get("/readyz")
    def ready():
        if db:
            db.ping()
        return "ready"

    @app.get("/api/info")
    def app_info():
        return info

    @app.get("/api/results")
    def results():
        if db:
            cats, dogs = db.hmget("votes", "cats", "dogs")
            return {"cats": int(cats or 0), "dogs": int(dogs or 0)}
        with lock:
            return counts.copy()

    @app.post("/api/vote")
    def vote():
        option = request.args.get("option")
        if option not in counts:
            return {"error": "Choose cats or dogs"}, 400
        if db:
            # Store the count and event together in a Redis transaction.
            with db.pipeline() as pipe:
                pipe.hincrby("votes", option, 1)
                pipe.lpush("vote_events", f"{datetime.now(timezone.utc).isoformat()} {option}")
                pipe.execute()
        else:
            with lock:
                counts[option] += 1
        votes.labels(option).inc()
        return results()

    @app.get("/")
    def index():
        return render_template("index.html", info=info, counts=results(),
                               theme=os.getenv("THEME_COLOR", "#e4572e"))

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)

    @app.get("/api/burn")
    def burn():
        seconds = min(60, max(0, request.args.get("seconds", 1, type=int)))
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            pass  # Deliberately consume CPU for the alert demo.
        return {"seconds": seconds}

    return app


app = create_app()
