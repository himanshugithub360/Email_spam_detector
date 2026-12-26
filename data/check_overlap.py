"""Fail if a training-only template is a near copy of a test message (which would inflate the test scores).

    python data/check_overlap.py

Compares character n-grams and word overlap of every "t" group with every modern test message.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402

from train import is_test_group  # noqa: E402

LIMIT = 0.5  # wording only: also compare the stories by hand, this cannot see paraphrases


def overlaps(limit: float = LIMIT) -> pd.DataFrame:
    d = pd.read_csv(Path(__file__).with_name("modern_messages.csv"))
    # Numbers, amounts and links come from shared value lists, so compare the wording only.
    d["words"] = (d["text"].str.lower().str.replace(r"https?://\S+", " ", regex=True)
                  .str.replace(r"[\d₹$€£.,:+()*-]+", " ", regex=True))
    test = d[d["group"].map(is_test_group)]
    extra = d[d["group"].str.startswith("t")].drop_duplicates("group")
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit(d["words"])
    sim = (vec.transform(extra["words"]) @ vec.transform(test["words"]).T).toarray()
    out = extra.assign(similarity=sim.max(axis=1))
    return out[out["similarity"] >= limit].sort_values("similarity", ascending=False)


if __name__ == "__main__":
    found = overlaps()
    for r in found.itertuples():
        print(f"{r.similarity:.2f} {r.label:5} {r.text[:120]!r}")
    print(f"{len(found)} training-only templates are too close to a test message (limit {LIMIT})")
    sys.exit(bool(len(found)))
