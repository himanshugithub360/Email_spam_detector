"""Learned risk combiner: turns the model scores and the rule checks into one calibrated risk.

The hand-made formula in analyzer.py (`1 - (1 - model) * (1 - rules)`, minus trust credit) is kept as one of
the inputs and as the fallback. `train_combiner.py` fits a small logistic regression on the validation set
(never the test set) and stores its weights in models/combiner.json, with the decision point moved to 0.5 so
the app's strictness slider keeps its meaning.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

PATH = Path(__file__).resolve().parent / "models" / "combiner.json"
EPS = 1e-4

_CHECKS = ["formula", "rules", "credit", "flags", "language"]
# One variant per combination of available models, so the app can always use the best one it has.
FEATURES = {
    "transformer+extra": ["classic", "transformer", "extra"] + _CHECKS,
    "transformer": ["classic", "transformer"] + _CHECKS,
    "extra": ["classic", "extra"] + _CHECKS,
    "classic": ["classic"] + _CHECKS,
}


def variant(transformer: float | None, extra: float | None) -> str:
    if transformer is not None:
        return "transformer+extra" if extra is not None else "transformer"
    return "extra" if extra is not None else "classic"


def _logit(p: float) -> float:
    p = min(1 - EPS, max(EPS, float(p)))
    return math.log(p / (1 - p))


def feature_vector(names: list[str], classic: float, transformer: float | None, formula: float, rules: float,
                   credit: float, flags: int, language: float, extra: float | None = None) -> list[float]:
    values = {
        "classic": _logit(classic) * language,
        "transformer": _logit(transformer if transformer is not None else 0.5) * language,
        "extra": _logit(extra if extra is not None else 0.5) * language,
        "formula": _logit(formula),
        "rules": rules,
        "credit": credit,
        "flags": min(flags, 5) / 5,
        "language": language,
    }
    return [values[n] for n in names]


class Combiner:
    def __init__(self, data: dict):
        self.models = data["models"]

    @classmethod
    def load(cls, path: Path = PATH) -> "Combiner | None":
        try:
            return cls(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError):
            return None

    def risk(self, classic: float, transformer: float | None, formula: float, rules: float, credit: float,
             flags: int, language: float, extra: float | None = None) -> float | None:
        m = self.models.get(variant(transformer, extra))
        if not m:
            return None
        x = feature_vector(m["features"], classic, transformer, formula, rules, credit, flags, language, extra)
        z = m["intercept"] + sum(w * v for w, v in zip(m["coef"], x))
        return 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))
