"""Train and compare spam classifiers, then save the best one.

Usage:
    python train.py [--data spam.csv] [--max-features 3000] [--test-size 0.2]
"""

from __future__ import annotations

import argparse
import json
import pickle
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC

from spam_utils import (
    BASE_DIR,
    METRICS_PATH,
    MODEL_PATH,
    SPAM_TERMS_PATH,
    VECTORIZER_PATH,
    transform_text,
)

RANDOM_STATE = 2


def load_dataset(path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="latin-1")
    df = df.iloc[:, :2]
    df.columns = ["label", "text"]
    df["target"] = (df["label"].str.strip().str.lower() == "spam").astype(int)
    df = df.dropna(subset=["text"]).drop_duplicates(subset=["text"], keep="first")
    return df.reset_index(drop=True)


def candidate_models() -> dict:
    return {
        "Multinomial NB": MultinomialNB(),
        "Logistic Regression": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "Linear SVM": CalibratedClassifierCV(LinearSVC(class_weight="balanced"), cv=5),
        "Random Forest": RandomForestClassifier(n_estimators=50, random_state=RANDOM_STATE, n_jobs=-1),
        "Extra Trees": ExtraTreesClassifier(n_estimators=50, random_state=RANDOM_STATE, n_jobs=-1),
    }


def evaluate(y_true, y_pred) -> dict:
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
    }


def spam_indicator_terms(vectorizer, X, y, top_n: int = 300) -> dict[str, float]:
    """Words much more frequent (by TF-IDF weight) in spam than in ham."""
    spam_mean = np.asarray(X[y == 1].mean(axis=0)).ravel()
    ham_mean = np.asarray(X[y == 0].mean(axis=0)).ravel()
    ratio = np.log((spam_mean + 1e-3) / (ham_mean + 1e-3))
    terms = vectorizer.get_feature_names_out()
    top = np.argsort(ratio)[::-1][:top_n]
    return {str(terms[i]): round(float(ratio[i]), 4) for i in top if ratio[i] > 0}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", default=str(BASE_DIR / "spam.csv"))
    parser.add_argument("--max-features", type=int, default=3000)
    parser.add_argument("--test-size", type=float, default=0.2)
    args = parser.parse_args()

    df = load_dataset(args.data)
    print(f"Loaded {len(df)} unique messages ({df['target'].mean():.1%} spam)")
    df["transformed"] = df["text"].apply(transform_text)

    train_df, test_df = train_test_split(
        df, test_size=args.test_size, random_state=RANDOM_STATE, stratify=df["target"]
    )
    vectorizer = TfidfVectorizer(max_features=args.max_features)
    X_train = vectorizer.fit_transform(train_df["transformed"])
    X_test = vectorizer.transform(test_df["transformed"])
    y_train, y_test = train_df["target"].values, test_df["target"].values

    results, fitted = {}, {}
    for name, model in candidate_models().items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        results[name] = evaluate(y_test, y_pred)
        results[name]["confusion_matrix"] = confusion_matrix(y_test, y_pred).tolist()
        fitted[name] = model

    table = pd.DataFrame(results).T[["accuracy", "precision", "recall", "f1"]].sort_values("f1", ascending=False)
    print("\nModel comparison (test set):")
    print(table.round(4).to_string())

    best_name = table.index[0]
    best_model = fitted[best_name]
    print(f"\nBest model: {best_name}")

    with open(VECTORIZER_PATH, "wb") as f:
        pickle.dump(vectorizer, f)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(best_model, f)

    metrics = {
        "best_model": best_name,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n_messages": int(len(df)),
        "n_spam": int(df["target"].sum()),
        "test_size": args.test_size,
        "max_features": args.max_features,
        "best": results[best_name],
        "models": results,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    X_all = vectorizer.transform(df["transformed"])
    terms = spam_indicator_terms(vectorizer, X_all, df["target"].values)
    SPAM_TERMS_PATH.write_text(json.dumps(terms, indent=2), encoding="utf-8")

    print(f"Saved {MODEL_PATH.name}, {VECTORIZER_PATH.name}, {METRICS_PATH.name}, {SPAM_TERMS_PATH.name}")


if __name__ == "__main__":
    main()
