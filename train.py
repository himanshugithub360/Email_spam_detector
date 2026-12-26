"""Train and compare spam classifiers, then save the best one.

Training data:
  * spam.csv                      – the SMS Spam Collection (5,169 unique messages)
  * data/modern_messages.csv      – modern, email-style and multilingual scams + genuine messages
  * feedback/feedback.jsonl       – optional, corrections sent from the app (--feedback)

Features: word 1–2-grams (stemmed) + character 3–5-grams, built on de-obfuscated text
(so "FR33", "𝐅𝐑𝐄𝐄" and "F R E E" all look like "FREE" to the model).

Usage:
    python train.py [--feedback feedback/feedback.jsonl] [--test-size 0.2]
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion
from sklearn.svm import LinearSVC

from spam_utils import (
    BASE_DIR,
    METRICS_PATH,
    MODEL_PATH,
    SPAM_TERMS_PATH,
    VECTORIZER_PATH,
    save_pickle,
    SpamDetector,
    stem_tokens,
)
from text_normalize import model_text

RANDOM_STATE = 2
PLACEHOLDERS = {"urllink", "emailaddr", "moneyamt", "phonenum"}


def load_sms(path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="latin-1").iloc[:, :2]
    df.columns = ["label", "text"]
    df["source"] = "sms"
    return df


def load_modern(path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8")
    df["source"] = "modern"
    return df


def load_real(split: str) -> pd.DataFrame:
    """Real scam reports and genuine texts prepared by data/real_reports.py ("train" or "val").
    They are not in the repository; without them training still works, on the other data only."""
    path = BASE_DIR / "artifacts" / "real_world" / f"{split}.csv"
    if not path.exists():
        return pd.DataFrame(columns=["label", "text", "source", "group"])
    return pd.read_csv(path)[["label", "text", "source", "group"]]


def mean_f1(y, pred, source) -> float:
    """Average F1 over the kinds of data (old SMS, modern, real reports), so each counts equally."""
    source = np.asarray(source)
    return float(np.mean([f1_score(y[source == s], pred[source == s], zero_division=0) for s in np.unique(source)]))


def load_feedback(path) -> pd.DataFrame:
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if item.get("correct_label") in ("spam", "ham") and item.get("text"):
            rows.append({"label": item["correct_label"], "text": item["text"], "source": "feedback"})
    return pd.DataFrame(rows, columns=["label", "text", "source"])


def finish(df: pd.DataFrame) -> pd.DataFrame:
    df["target"] = (df["label"].astype(str).str.strip().str.lower() == "spam").astype(int)
    df = df.dropna(subset=["text"]).drop_duplicates(subset=["text"], keep="last")
    return df.reset_index(drop=True)


def is_test_group(group) -> bool:
    """A quarter of the modern templates are test-only, chosen by a hash of the template so the split is stable
    as templates are added. Groups starting with "t" are training-only templates and never go to the test set."""
    group = str(group)
    return not group.startswith("t") and int(hashlib.md5(group.encode()).hexdigest(), 16) % 4 == 0


def build_vectorizer() -> FeatureUnion:
    return FeatureUnion([
        ("word", TfidfVectorizer(tokenizer=stem_tokens, token_pattern=None, lowercase=False, ngram_range=(1, 2),
                                 min_df=2, max_features=20000, sublinear_tf=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=30000,
                                 sublinear_tf=True)),
    ])


def candidate_models() -> dict:
    return {
        "Complement NB": ComplementNB(alpha=0.3),
        "Logistic Regression": LogisticRegression(max_iter=2000, C=8, class_weight="balanced"),
        "Linear SVM": CalibratedClassifierCV(LinearSVC(C=0.5, class_weight="balanced"), cv=5),
        "Logistic Regression (unweighted)": LogisticRegression(max_iter=2000, C=8),
        "Linear SVM (unweighted)": CalibratedClassifierCV(LinearSVC(C=0.5), cv=5),
        "Random Forest": RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1),
        "Extra Trees": ExtraTreesClassifier(n_estimators=80, min_samples_leaf=2, random_state=RANDOM_STATE, n_jobs=-1),
    }


def evaluate(y_true, y_pred) -> dict:
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
    }


def spam_indicator_terms(texts, y, top_n: int = 300) -> dict[str, float]:
    """Words much more frequent (by TF-IDF weight) in spam than in ham, used for highlighting."""
    vec = TfidfVectorizer(tokenizer=stem_tokens, token_pattern=None, lowercase=False, min_df=3)
    X = vec.fit_transform(texts)
    spam_mean = np.asarray(X[y == 1].mean(axis=0)).ravel()
    ham_mean = np.asarray(X[y == 0].mean(axis=0)).ravel()
    ratio = np.log((spam_mean + 1e-3) / (ham_mean + 1e-3))
    terms = vec.get_feature_names_out()
    top = np.argsort(ratio)[::-1]
    out: dict[str, float] = {}
    for i in top:
        if ratio[i] <= 0 or len(out) >= top_n:
            break
        if terms[i] not in PLACEHOLDERS and not terms[i].isdigit():
            out[str(terms[i])] = round(float(ratio[i]), 4)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", default=str(BASE_DIR / "spam.csv"))
    parser.add_argument("--modern", default=str(BASE_DIR / "data" / "modern_messages.csv"))
    parser.add_argument("--feedback", default=None, help="feedback.jsonl exported from the app")
    parser.add_argument("--test-size", type=float, default=0.2)
    args = parser.parse_args()

    sms = finish(load_sms(args.data))
    modern = finish(load_modern(args.modern))
    print(f"SMS: {len(sms)} messages ({sms['target'].mean():.1%} spam) | "
          f"modern: {len(modern)} messages ({modern['target'].mean():.1%} spam)")

    # SMS: stratified split. Modern: split by template group so no template leaks into both sides.
    sms_train, sms_test = train_test_split(sms, test_size=args.test_size, random_state=RANDOM_STATE,
                                           stratify=sms["target"])
    # A template's group id is a hash of the template, so this split is stable as templates are added.
    in_test = modern["group"].map(is_test_group)
    modern_train, modern_test = modern[~in_test], modern[in_test]

    real_val = finish(load_real("val"))
    real = finish(pd.concat([load_real("train"), real_val], ignore_index=True))
    if len(real):
        print(f"Real reports and genuine texts: {len(real)} ({real['target'].mean():.1%} spam), training only")
    train_df = pd.concat([sms_train, modern_train, real], ignore_index=True)
    if args.feedback and Path(args.feedback).exists():
        fb = finish(load_feedback(args.feedback))
        print(f"Feedback: {len(fb)} corrected messages added to training")
        train_df = pd.concat([train_df, fb], ignore_index=True)
    test_df = pd.concat([sms_test, modern_test], ignore_index=True)

    train_df["model_text"] = train_df["text"].map(model_text)
    test_df["model_text"] = test_df["text"].map(model_text)

    # Pick the model on a validation set carved out of the training side (12% of SMS, and whole modern
    # templates), never on the test set. The same rule as train_transformer.py.
    is_sms_tr = (train_df["source"] == "sms").values
    sms_val_idx = train_test_split(np.flatnonzero(is_sms_tr), test_size=0.12, random_state=RANDOM_STATE,
                                   stratify=train_df["target"].values[is_sms_tr])[1]
    in_val = np.zeros(len(train_df), dtype=bool)
    in_val[sms_val_idx] = True
    in_val |= (train_df["source"] == "real").values & train_df["text"].isin(set(real_val["text"])).values
    in_val |= (train_df["source"] == "modern").values & train_df["group"].map(
        lambda g: int(hashlib.md5(f"val{g}".encode()).hexdigest(), 16) % 6 == 0).values
    fit_df, val_df = train_df[~in_val], train_df[in_val]
    val_vec = build_vectorizer()
    X_fit, X_val = val_vec.fit_transform(fit_df["model_text"]), val_vec.transform(val_df["model_text"])
    val_scores = {}
    for name, model in candidate_models().items():
        model.fit(X_fit, fit_df["target"].values)
        pred, y_val = model.predict(X_val), val_df["target"].values
        val_scores[name] = mean_f1(y_val, pred, val_df["source"])

    vectorizer = build_vectorizer()
    X_train = vectorizer.fit_transform(train_df["model_text"])
    X_test = vectorizer.transform(test_df["model_text"])
    y_train, y_test = train_df["target"].values, test_df["target"].values
    is_sms = (test_df["source"] == "sms").values

    results, fitted = {}, {}
    for name, model in candidate_models().items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        res = evaluate(y_test, y_pred)
        res["sms"] = evaluate(y_test[is_sms], y_pred[is_sms])
        res["modern"] = evaluate(y_test[~is_sms], y_pred[~is_sms])
        # Rank by the average F1 of the two test sets, so modern scams count as much as old SMS.
        res["score"] = (res["sms"]["f1"] + res["modern"]["f1"]) / 2
        results[name] = res
        fitted[name] = model

    table = pd.DataFrame({
        name: {"accuracy": r["accuracy"], "precision": r["precision"], "recall": r["recall"], "f1": r["f1"],
               "sms_f1": r["sms"]["f1"], "modern_f1": r["modern"]["f1"], "score": r["score"],
               "val_score": val_scores[name]}
        for name, r in results.items()
    }).T.sort_values("val_score", ascending=False)
    print("\nModel comparison (test set; ranked by validation score, which picks the model):")
    print(table.round(4).to_string())

    best_name = table.index[0]
    print(f"\nBest model: {best_name}")

    # The app combines the model with rule-based checks (links, senders, red flags). Measure that too.
    from analyzer import Analyzer

    all_df = pd.concat([sms, modern, real], ignore_index=True)
    terms = spam_indicator_terms(all_df["text"].map(model_text), all_df["target"].values)
    analyzer = Analyzer(SpamDetector.from_objects(vectorizer, fitted[best_name], terms))
    reports = analyzer.analyze_many(list(test_df["text"]), compact=True)
    y_sys = np.array([int(r["is_spam"]) for r in reports])
    system = evaluate(y_test, y_sys)
    system["sms"] = evaluate(y_test[is_sms], y_sys[is_sms])
    system["modern"] = evaluate(y_test[~is_sms], y_sys[~is_sms])
    print(f"Full system (model + rules): F1 {system['f1']:.4f} | SMS F1 {system['sms']['f1']:.4f} | "
          f"modern F1 {system['modern']['f1']:.4f} (model alone: {results[best_name]['modern']['f1']:.4f})")

    save_pickle(vectorizer, VECTORIZER_PATH)
    save_pickle(fitted[best_name], MODEL_PATH)

    metrics = {
        "best_model": best_name,
        "model_version": 2,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_messages": int(len(all_df)),
        "n_spam": int(all_df["target"].sum()),
        "datasets": {
            "sms": {"messages": int(len(sms)), "spam": int(sms["target"].sum()), "test": int(len(sms_test))},
            "modern": {"messages": int(len(modern)), "spam": int(modern["target"].sum()),
                       "test": int(len(modern_test))},
            "real": {"messages": int(len(real)), "spam": int(real["target"].sum()), "test": 0},
        },
        "test_size": args.test_size,
        "features": "word 1-2-grams (stemmed) + char 3-5-grams on de-obfuscated text",
        "best": results[best_name],
        "system": system,
        "models": results,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    SPAM_TERMS_PATH.write_text(json.dumps(terms, indent=2), encoding="utf-8")
    print(f"Saved {MODEL_PATH.name}, {VECTORIZER_PATH.name}, {METRICS_PATH.name}, {SPAM_TERMS_PATH.name}")


if __name__ == "__main__":
    main()
