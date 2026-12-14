from pathlib import Path
from unittest.mock import patch

import pytest
import redis


@pytest.fixture
def client(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "app"))
    monkeypatch.setenv("REDIS_HOST", "")
    monkeypatch.setenv("REDIS_PASSWORD", "test-only-password")
    monkeypatch.setenv("APP_VERSION", "2.1")
    from app import create_app

    return create_app().test_client()


def test_health(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200


def test_info(client):
    response = client.get("/api/info")
    assert response.json["version"] == "2.1"
    assert response.json["storage"] == "memory"
    assert response.json["db_credential_loaded"] is True
    page = client.get("/").text
    assert "database credential: loaded from Secret" in page
    assert "test-only-password" not in response.text + page


def test_vote(client):
    assert client.get("/api/results").json == {"cats": 0, "dogs": 0}
    for option in ("cats", "dogs", "cats"):
        assert client.post(f"/api/vote?option={option}").status_code == 200
    assert client.get("/api/results").json == {"cats": 2, "dogs": 1}


def test_invalid_vote(client):
    assert client.post("/api/vote?option=fish").status_code == 400
    assert client.post("/api/vote").status_code == 400
    assert client.get("/api/results").json == {"cats": 0, "dogs": 0}


def test_metrics(client):
    client.post("/api/vote?option=dogs")
    client.get("/unknown-path")
    metrics = client.get("/metrics").text
    assert 'http_requests_total{endpoint="/api/vote",method="POST",status="200"} 1.0' in metrics
    assert 'cats_dogs_votes_total{option="dogs"} 1.0' in metrics
    assert 'cats_dogs_app_info{version="2.1"} 1.0' in metrics
    assert "/unknown-path" not in metrics


def test_redis_outage(client, monkeypatch):
    from app import create_app

    monkeypatch.setenv("REDIS_HOST", "redis")
    monkeypatch.setenv("REDIS_PORT", "tcp://10.0.0.1:6379")
    with patch("redis.Redis") as store:
        store.return_value.ping.side_effect = redis.ConnectionError()
        probe = create_app().test_client()
        assert store.call_args.kwargs["port"] == 6379
        assert probe.get("/readyz").status_code == 503
        assert probe.get("/healthz").status_code == 200
