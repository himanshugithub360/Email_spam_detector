"""Measure the deployed system on real scam reports and real genuine texts, none of them used in training.

Needs the files made by data/real_reports.py. Stores the result as "real_world" in metrics.json.

    python evaluate_real.py
"""

import json

import numpy as np
import pandas as pd

from analyzer import Analyzer
from spam_utils import BASE_DIR, METRICS_PATH, SpamDetector

REAL = BASE_DIR / "artifacts" / "real_world"


def main() -> None:
    scams, genuine = pd.read_csv(REAL / "test_scams.csv"), pd.read_csv(REAL / "test_genuine.csv")
    texts = list(scams["text"]) + list(genuine["text"])
    detector = SpamDetector(use_transformer=True)
    detector.TRANSFORMER_MAX_BATCH = len(texts)
    flagged = np.array([bool(r["is_spam"]) for r in Analyzer(detector).analyze_many(texts, compact=True)])
    scams["hit"], genuine["hit"] = flagged[:len(scams)], flagged[len(scams):]
    # The random sample gives the headline number; the extra rows only fill up small groups.
    main_part = scams[scams["part"] == "main"]
    share = lambda d, by: {k: {"messages": int(len(g)), "flagged": round(float(g["hit"].mean()), 4)}  # noqa: E731
                           for k, g in d.groupby(by) if len(g) >= 100}
    out = {"scam_reports": int(len(main_part)), "scams_caught": round(float(main_part["hit"].mean()), 4),
           "by_type": share(scams, "scam_type"), "by_language": share(scams, "language"),
           "genuine_texts": int(len(genuine)), "false_alarms": int(genuine["hit"].sum()),
           "genuine_by_kind": {k: [int(g["hit"].sum()), int(len(g))] for k, g in genuine.groupby("kind")}}
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    metrics["real_world"] = out
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
