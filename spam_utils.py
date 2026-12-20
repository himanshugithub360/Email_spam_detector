"""Shared text preprocessing and prediction helpers for the spam detector."""

from __future__ import annotations

import json
import pickle
import string
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import nltk
from nltk.stem.porter import PorterStemmer

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model.pkl"
VECTORIZER_PATH = BASE_DIR / "vectorizer.pkl"
METRICS_PATH = BASE_DIR / "metrics.json"
SPAM_TERMS_PATH = BASE_DIR / "spam_terms.json"

DEFAULT_THRESHOLD = 0.5

_NLTK_RESOURCES = {
    "punkt": "tokenizers/punkt",
    "punkt_tab": "tokenizers/punkt_tab",
    "stopwords": "corpora/stopwords",
}

_stemmer = PorterStemmer()


def ensure_nltk_data() -> None:
    """Download the NLTK resources we need, only if they are missing."""
    for name, path in _NLTK_RESOURCES.items():
        try:
            nltk.data.find(path)
        except LookupError:
            nltk.download(name, quiet=True)


@lru_cache(maxsize=1)
def _stop_words() -> frozenset[str]:
    ensure_nltk_data()
    from nltk.corpus import stopwords

    return frozenset(stopwords.words("english"))


def tokenize(text: str) -> list[str]:
    """Lowercase and tokenize, keeping only alphanumeric tokens."""
    ensure_nltk_data()
    return [tok for tok in nltk.word_tokenize(str(text).lower()) if tok.isalnum()]


def transform_text(text: str) -> str:
    """Same preprocessing used in the notebook: tokenize, drop stop words, stem."""
    stops = _stop_words()
    return " ".join(
        _stemmer.stem(tok)
        for tok in tokenize(text)
        if tok not in stops and tok not in string.punctuation
    )


# Backwards-compatible alias for the original (misspelled) function name.
transfrom_text = transform_text


@dataclass
class Prediction:
    text: str
    is_spam: bool
    spam_probability: float
    spam_words: list[str]

    @property
    def label(self) -> str:
        return "Spam" if self.is_spam else "Not Spam"

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "label": self.label,
            "is_spam": self.is_spam,
            "spam_probability": round(self.spam_probability, 4),
            "spam_words": self.spam_words,
        }


class SpamDetector:
    """Loads the trained vectorizer + model and classifies messages."""

    def __init__(
        self,
        model_path: Path = MODEL_PATH,
        vectorizer_path: Path = VECTORIZER_PATH,
        spam_terms_path: Path = SPAM_TERMS_PATH,
    ):
        with open(vectorizer_path, "rb") as f:
            self.vectorizer = pickle.load(f)
        with open(model_path, "rb") as f:
            self.model = pickle.load(f)
        self.spam_terms: dict[str, float] = {}
        if Path(spam_terms_path).exists():
            self.spam_terms = json.loads(Path(spam_terms_path).read_text(encoding="utf-8"))

    def spam_probabilities(self, texts: list[str]) -> list[float]:
        vectors = self.vectorizer.transform([transform_text(t) for t in texts])
        if hasattr(self.model, "predict_proba"):
            return [float(p) for p in self.model.predict_proba(vectors)[:, 1]]
        return [float(p) for p in self.model.predict(vectors)]

    def find_spam_words(self, text: str, limit: int = 10) -> list[str]:
        """Original words in `text` whose stem is a strong spam indicator."""
        if not self.spam_terms:
            return []
        stops = _stop_words()
        scored: dict[str, float] = {}
        for tok in tokenize(text):
            if tok in stops:
                continue
            score = self.spam_terms.get(_stemmer.stem(tok))
            if score is not None:
                scored[tok] = max(score, scored.get(tok, 0.0))
        return sorted(scored, key=scored.get, reverse=True)[:limit]

    def predict_many(self, texts: list[str], threshold: float = DEFAULT_THRESHOLD) -> list[Prediction]:
        texts = ["" if t is None else str(t) for t in texts]
        probs = self.spam_probabilities(texts)
        return [
            Prediction(t, p >= threshold, p, self.find_spam_words(t))
            for t, p in zip(texts, probs)
        ]

    def predict(self, text: str, threshold: float = DEFAULT_THRESHOLD) -> Prediction:
        return self.predict_many([text], threshold)[0]


def load_metrics(path: Path = METRICS_PATH) -> dict | None:
    path = Path(path)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
