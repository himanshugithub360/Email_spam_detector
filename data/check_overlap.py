"""Fail if a training-only template is a near copy of a test message (which would inflate the test scores).

    python data/check_overlap.py

Compares character n-grams and word overlap of every "t" group with every modern test message.
"""

from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402

from train import is_test_group  # noqa: E402

LIMIT = 0.5  # wording only: also compare the stories by hand, this cannot see paraphrases
REAL_LIMIT = 0.6


def overlaps(limit: float = LIMIT) -> pd.DataFrame:
    d = pd.read_csv(Path(__file__).with_name("modern_messages.csv"))
    # Numbers, amounts and links come from shared value lists, so compare the wording only.
    d["words"] = (d["text"].str.lower().str.replace(r"https?://\S+", " ", regex=True)
                  .str.replace(r"[\d₹$€£.,:+()*-]+", " ", regex=True))
    test = d[d["group"].map(is_test_group)]
    real = BASE / "artifacts" / "real_world" / "test_scams.csv"  # locked real reports, if downloaded
    if real.exists():
        words = pd.read_csv(real)["raw"].str.lower().str.replace(r"<[^<>]{2,30}>|https?://\S+|[\d₹$€£.,:+()*-]+", " ",
                                                                 regex=True)
        test = pd.concat([test, pd.DataFrame({"words": words})])
    extra = d[d["group"].str.startswith("t")].drop_duplicates("group")
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit(d["words"])
    sim = (vec.transform(extra["words"]) @ vec.transform(test["words"]).T).toarray()
    n = int(d["group"].map(is_test_group).sum())
    own = sim[:, :n].max(axis=1)
    # Real reports: scams only, same limit as data/real_reports.py. (Genuine notices are often reported by mistake.)
    reports = sim[:, n:].max(axis=1) if sim.shape[1] > n else own * 0
    out = extra.assign(similarity=np.maximum(own, reports))
    return out[(own >= limit) | ((reports >= REAL_LIMIT) & (out["label"] == "spam"))].sort_values("similarity", ascending=False)


if __name__ == "__main__":
    found = overlaps()
    for r in found.itertuples():
        print(f"{r.similarity:.2f} {r.label:5} {r.text[:120]!r}")
    print(f"{len(found)} training-only templates are too close to a test message (limit {LIMIT})")
    sys.exit(bool(len(found)))
