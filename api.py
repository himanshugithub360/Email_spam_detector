"""FastAPI backend + web frontend for SpamFinder.

Run with:
    uvicorn api:app --reload
then open http://localhost:8000 (interactive API docs at /docs).
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from analyzer import Analyzer
from email_tools import looks_like_email
from feedback import feedback_count, save_feedback
from spam_utils import DEFAULT_THRESHOLD, SpamDetector, load_metrics
from url_reputation import ReputationService

WEB_DIR = Path(__file__).resolve().parent / "web"
MAX_TEXT_LEN = 20_000
MAX_EMAIL_LEN = 2_000_000  # a raw .eml can be large (HTML, attachments)
MAX_BATCH = 5_000

app = FastAPI(
    title="SpamFinder API",
    version="3.0",
    description="Spam and scam detection: an ML model plus explainable checks of links, senders and red flags.",
)
detector = SpamDetector(use_transformer=True)
reputation = ReputationService()
analyzer = Analyzer(detector, reputation)


class PredictRequest(BaseModel):
    text: str = Field(..., max_length=MAX_TEXT_LEN)
    threshold: float = Field(DEFAULT_THRESHOLD, ge=0.0, le=1.0)


class AnalyzeRequest(BaseModel):
    text: str = Field(..., max_length=MAX_EMAIL_LEN, description="A message, or a raw email with its headers")
    threshold: float = Field(DEFAULT_THRESHOLD, ge=0.0, le=1.0)
    online_check: bool = Field(False, description="Also look the links up in live phishing lists "
                                                  "(sends only the links, never the message)")


class BatchRequest(BaseModel):
    texts: list[str] = Field(..., max_length=MAX_BATCH)
    threshold: float = Field(DEFAULT_THRESHOLD, ge=0.0, le=1.0)


class FeedbackRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_LEN)
    predicted_level: str = Field(..., max_length=20)
    correct_label: Literal["spam", "ham"]
    note: str = Field("", max_length=300)


def _require_text(text: str) -> None:
    if not text.strip():
        raise HTTPException(status_code=422, detail="Message is empty")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "engines": detector.engines}


@app.post("/api/predict")
def predict(req: PredictRequest) -> dict:
    """ML model only (kept for backwards compatibility). Use /api/analyze for the full report."""
    _require_text(req.text)
    return detector.predict(req.text, threshold=req.threshold).to_dict()


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest) -> dict:
    """Full scam report: risk level, scam type, red flags, link and sender checks, advice."""
    _require_text(req.text)
    if len(req.text) > MAX_TEXT_LEN and not looks_like_email(req.text):
        raise HTTPException(status_code=422, detail=f"Messages are limited to {MAX_TEXT_LEN:,} characters")
    return analyzer.analyze(req.text, threshold=req.threshold, online=req.online_check)


@app.get("/api/reputation")
def reputation_status() -> dict:
    """Which live link-reputation services this server can use (keys are set on the server)."""
    return reputation.status()


@app.post("/api/batch")
def batch(req: BatchRequest) -> dict:
    texts = [t[:MAX_TEXT_LEN] for t in req.texts]
    results = analyzer.analyze_many(texts, threshold=req.threshold, compact=True)
    n_spam = sum(r["is_spam"] for r in results)
    return {"count": len(results), "spam": n_spam, "results": results}


@app.post("/api/feedback")
def feedback(req: FeedbackRequest) -> dict:
    """Store an opt-in correction. Used to retrain the model (python train.py --feedback ...)."""
    if not save_feedback(req.text, req.predicted_level, req.correct_label, req.note):
        raise HTTPException(status_code=503, detail="Feedback storage is full right now")
    return {"saved": True, "total": feedback_count()}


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
