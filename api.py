"""FastAPI backend + static 3D web frontend for the spam detector.

Run with:
    uvicorn api:app --reload
then open http://localhost:8000
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from spam_utils import DEFAULT_THRESHOLD, SpamDetector, load_metrics

WEB_DIR = Path(__file__).resolve().parent / "web"
MAX_TEXT_LEN = 20_000
MAX_BATCH = 5_000

app = FastAPI(title="Spam Email Finder API", version="2.0")
detector = SpamDetector()


class PredictRequest(BaseModel):
    text: str = Field(..., max_length=MAX_TEXT_LEN)
    threshold: float = Field(DEFAULT_THRESHOLD, ge=0.0, le=1.0)


class BatchRequest(BaseModel):
    texts: list[str] = Field(..., max_length=MAX_BATCH)
    threshold: float = Field(DEFAULT_THRESHOLD, ge=0.0, le=1.0)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/predict")
def predict(req: PredictRequest) -> dict:
    if not req.text.strip():
        raise HTTPException(status_code=422, detail="Message is empty")
    return detector.predict(req.text, threshold=req.threshold).to_dict()


@app.post("/api/batch")
def batch(req: BatchRequest) -> dict:
    texts = [t[:MAX_TEXT_LEN] for t in req.texts]
    results = [r.to_dict() for r in detector.predict_many(texts, threshold=req.threshold)]
    n_spam = sum(r["is_spam"] for r in results)
    return {"count": len(results), "spam": n_spam, "results": results}


@app.get("/api/metrics")
def metrics() -> dict:
    data = load_metrics()
    if data is None:
        raise HTTPException(status_code=404, detail="No metrics yet - run python train.py")
    data = dict(data)
    data["top_spam_terms"] = dict(list(detector.spam_terms.items())[:20])
    return data


# Static frontend last, so /api/* routes take priority.
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
