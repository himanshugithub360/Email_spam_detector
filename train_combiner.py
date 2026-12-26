"""Fit the learned risk combiner (combiner.py) on the validation set and save models/combiner.json.

Run after train.py and train_transformer.py (then run evaluate_system.py to measure on the test set):

    python train_combiner.py

Validation messages come from the training side only (the same split as train_transformer.py). Their classic
scores come from a copy of the classic model trained without them, so the combiner sees honest,
out-of-sample scores. The test set is not touched.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

import combiner as cb
from analyzer import Analyzer
from spam_utils import EXTRA_MODEL_PATH, METRICS_PATH, SpamDetector, save_pickle
from train import build_vectorizer, candidate_models, evaluate
from train_transformer import split_data
from transformer_model import load_transformer


def score(y, pred, is_sms) -> float:
    """Same ranking as train.py: average F1 on SMS and on modern messages."""
    return (evaluate(y[is_sms], pred[is_sms])["f1"] + evaluate(y[~is_sms], pred[~is_sms])["f1"]) / 2


def main() -> None:
    train_df, val_df, _ = split_data()
    best_name = json.loads(METRICS_PATH.read_text(encoding="utf-8"))["best_model"]
    vec, model, extra = build_vectorizer(), candidate_models()[best_name], candidate_models()["Extra Trees"]
    X_train = vec.fit_transform(train_df["model_text"])
    model.fit(X_train, train_df["target"].values)
    extra.fit(X_train, train_df["target"].values)

    deployed = SpamDetector()
    detector = SpamDetector.from_objects(vec, model, deployed.spam_terms)
    detector.extra_model = extra
    detector.transformer = load_transformer()
    if detector.transformer is None:
        raise SystemExit("The transformer model is needed: run train_transformer.py first.")
    detector.TRANSFORMER_MAX_BATCH = len(val_df)

    reports = Analyzer(detector, combiner=None).analyze_many(list(val_df["text"]), compact=False)
    y, is_sms = val_df["target"].values, (val_df["source"] == "sms").values
    base = np.array([int(r["is_spam"]) for r in reports])
    print(f"Validation, hand-made formula: score {score(y, base, is_sms):.4f}")

    out = {"trained_on": f"validation set ({len(val_df)} messages)", "models": {}}
    for name, names in cb.FEATURES.items():
        X = np.array([cb.feature_vector(
            names, r["model_scores"]["classic"], r["model_scores"]["transformer"],
            r["risk_score"], r["rule_score"], r["trust_credit"], r["red_flag_count"],
            r["language"]["model_weight"], r["model_scores"]["extra"]) for r in reports])
        # Balance SMS and modern messages so each counts equally, like the ranking score.
        w = np.where(is_sms, 0.5 / is_sms.mean(), 0.5 / (~is_sms).mean())
        lr = LogisticRegression(C=1.0, max_iter=2000).fit(X, y, sample_weight=w)
        prob = lr.predict_proba(X)[:, 1]
        thresholds = np.round(np.arange(0.2, 0.81, 0.01), 2)
        best_t = max(thresholds, key=lambda t: (score(y, (prob >= t).astype(int), is_sms), -abs(t - 0.5)))
        # Move the decision point to 0.5 so the strictness slider keeps working the same way.
        intercept = float(lr.intercept_[0] - np.log(best_t / (1 - best_t)))
        pred = (prob >= best_t).astype(int)
        print(f"Validation, learned ({name}): score {score(y, pred, is_sms):.4f} at cut-off {best_t:.2f}")
        out["models"][name] = {"features": names, "coef": [round(float(c), 6) for c in lr.coef_[0]],
                               "intercept": round(intercept, 6), "validation_score": round(score(y, pred, is_sms), 4)}

    cb.PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")

    # The app's Extra Trees model: same settings, trained on the whole training side with the app's vectorizer.
    full = pd.concat([train_df, val_df], ignore_index=True)
    app_extra = candidate_models()["Extra Trees"].fit(deployed.vectorizer.transform(full["model_text"]),
                                                      full["target"].values)
    save_pickle(app_extra, EXTRA_MODEL_PATH)
    print(f"Saved {cb.PATH.name} and {EXTRA_MODEL_PATH.name}")


if __name__ == "__main__":
    main()
