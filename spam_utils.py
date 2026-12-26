"""Shared text preprocessing and prediction helpers for the spam detector."""

from __future__ import annotations

import gzip
import os
import json
import pickle
import string
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import nltk
from nltk.stem.porter import PorterStemmer

from text_normalize import model_text, normalize_text

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model.pkl"
VECTORIZER_PATH = BASE_DIR / "vectorizer.pkl"
METRICS_PATH = BASE_DIR / "metrics.json"
SPAM_TERMS_PATH = BASE_DIR / "spam_terms.json"
# Optional second classic model (Extra Trees); only feeds the learned combiner. Made by train_combiner.py.
EXTRA_MODEL_PATH = BASE_DIR / "models" / "extra_trees.pkl"

DEFAULT_THRESHOLD = 0.5

_NLTK_RESOURCES = {
    "punkt": "tokenizers/punkt",
    "punkt_tab": "tokenizers/punkt_tab",
    "stopwords": "corpora/stopwords",
}

_stemmer = PorterStemmer()
# Words repeat a lot across messages, so cache their stems.
_stem = lru_cache(maxsize=100_000)(_stemmer.stem)


@lru_cache(maxsize=1)
def ensure_nltk_data() -> None:
    """Download the NLTK resources we need, only if they are missing (checked once per process)."""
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
        _stem(tok)
        for tok in tokenize(text)
        if tok not in stops and tok not in string.punctuation
    )


# Backwards-compatible alias for the original (misspelled) function name.
transfrom_text = transform_text


def stem_tokens(text: str) -> list[str]:
    """Tokenizer for the word-level TF-IDF features (stems, no stop words)."""
    return transform_text(text).split()


def load_pickle(path: Path):
    """Load a pickle that may be gzip-compressed (models are saved compressed since v2)."""
    data = Path(path).read_bytes()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return pickle.loads(data)


def save_pickle(obj, path: Path) -> None:
    Path(path).write_bytes(gzip.compress(pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL), compresslevel=9))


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
        use_transformer: bool = False,
    ):
        self.transformer = None
        if use_transformer:
            from transformer_model import load_transformer
            self.transformer = load_transformer()
        self.vectorizer = load_pickle(vectorizer_path)
        self.model = load_pickle(model_path)
        self.spam_terms: dict[str, float] = {}
        if Path(spam_terms_path).exists():
            self.spam_terms = json.loads(Path(spam_terms_path).read_text(encoding="utf-8"))
        self.extra_model = None
        if use_transformer and os.environ.get("SPAMFINDER_EXTRA_MODEL", "1") != "0" and EXTRA_MODEL_PATH.exists():
            try:
                self.extra_model = load_pickle(EXTRA_MODEL_PATH)
                if hasattr(self.extra_model, "n_jobs"):
                    self.extra_model.n_jobs = 1  # one request at a time: no thread start-up cost
            except (OSError, MemoryError, pickle.UnpicklingError, AttributeError, ValueError):
                self.extra_model = None

    @classmethod
    def from_objects(cls, vectorizer, model, spam_terms: dict[str, float] | None = None) -> "SpamDetector":
        """Build a detector from in-memory objects (used by train.py to evaluate before saving)."""
        det = cls.__new__(cls)
        det.vectorizer, det.model, det.spam_terms = vectorizer, model, spam_terms or {}
        det.transformer = None
        det.extra_model = None
        return det

    @property
    def engines(self) -> list[str]:
        return (["classic"] + (["transformer"] if self.transformer else [])
                + (["extra_trees"] if getattr(self, "extra_model", None) is not None else []))

    @property
    def uses_model_text(self) -> bool:
        """New models (v2) take de-obfuscated text and build word + character features themselves."""
        return self.vectorizer.__class__.__name__ == "FeatureUnion"

    def spam_probabilities(self, texts: list[str]) -> list[float]:
        """Spam probability per text: the classic model, blended with the transformer when it's loaded."""
        return [b for b, _, _ in self.scored(texts)]

    # Above this many texts at once, use the fast classic model only (keeps big batches quick on a small CPU).
    TRANSFORMER_MAX_BATCH = 25

    def scored(self, texts: list[str]) -> list[tuple[float, float, float | None]]:
        """(blended, classic, transformer-or-None) probability for each text."""
        classic = self.classic_probabilities(texts)
        if not self.transformer or not texts or len(texts) > self.TRANSFORMER_MAX_BATCH:
            return [(c, c, None) for c in classic]
        try:
            neural = self.transformer.probabilities(texts)
        except Exception:  # noqa: BLE001 - never let the optional model break a check
            return [(c, c, None) for c in classic]
        w = self.transformer.classic_weight
        return [(w * c + (1 - w) * n, c, n) for c, n in zip(classic, neural)]

    def _vectors(self, texts: list[str]):
        if self.uses_model_text:
            return self.vectorizer.transform([model_text(t) for t in texts])
        return self.vectorizer.transform([transform_text(t) for t in texts])

    def extra_probabilities(self, texts: list[str]) -> list[float] | None:
        """Spam probability from the optional Extra Trees model, or None if it isn't loaded."""
        if self.extra_model is None or not texts:
            return None
        try:
            return [float(p) for p in self.extra_model.predict_proba(self._vectors(texts))[:, 1]]
        except Exception:  # noqa: BLE001 - optional model, never break a check
            return None

    def classic_probabilities(self, texts: list[str]) -> list[float]:
        vectors = self._vectors(texts)
        if hasattr(self.model, "predict_proba"):
            return [float(p) for p in self.model.predict_proba(vectors)[:, 1]]
        return [float(p) for p in self.model.predict(vectors)]

    def find_spam_words(self, text: str, limit: int = 10) -> list[str]:
        """Original words in `text` whose stem is a strong spam indicator."""
        if not self.spam_terms:
            return []
        stops = _stop_words()
        scored: dict[str, float] = {}
        for tok in tokenize(normalize_text(text).text):
            if tok in stops:
                continue
            score = self.spam_terms.get(_stem(tok))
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
