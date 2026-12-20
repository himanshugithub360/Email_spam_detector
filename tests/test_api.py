import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from api import app  # noqa: E402

client = TestClient(app)


def test_landing_page_is_served():
    res = client.get("/")
    assert res.status_code == 200
    assert "Catch spam before it" in res.text


def test_scanner_app_is_served():
    res = client.get("/app/")
    assert res.status_code == 200
    assert "app.js" in res.text and "Scanner" in res.text


def test_predict_spam():
    res = client.post("/api/predict", json={"text": "WINNER! Claim your free cash prize now, call 0800"})
    assert res.status_code == 200
    body = res.json()
    assert body["is_spam"] is True
    assert 0 <= body["spam_probability"] <= 1


def test_predict_rejects_empty_message():
    assert client.post("/api/predict", json={"text": "   "}).status_code == 422


def test_predict_rejects_bad_threshold():
    assert client.post("/api/predict", json={"text": "hi", "threshold": 2}).status_code == 422


def test_batch():
    res = client.post("/api/batch", json={"texts": ["Free entry, txt WIN now to claim prize", "see you at 5"]})
    body = res.json()
    assert body["count"] == 2
    assert body["results"][1]["is_spam"] is False


def test_metrics():
    body = client.get("/api/metrics").json()
    assert body["best_model"] in body["models"]
    assert body["top_spam_terms"]
