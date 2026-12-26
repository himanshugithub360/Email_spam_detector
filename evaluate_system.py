"""Measure the full system as deployed (classic model blended with the transformer, plus all checks)
on the held-out test set, and store it as the "system" section of metrics.json.

Run after train.py and train_transformer.py:

    python evaluate_system.py
"""

import json

import numpy as np

from analyzer import Analyzer
from spam_utils import METRICS_PATH, SpamDetector
from train import evaluate
from train_transformer import split_data


def main() -> None:
    test = split_data()[-1]
    y, is_sms = test["target"].values, (test["source"] == "sms").values
    detector = SpamDetector(use_transformer=True)
    detector.TRANSFORMER_MAX_BATCH = len(test)  # score every test message with both models
    reports = Analyzer(detector).analyze_many(list(test["text"]), compact=True)
    pred = np.array([int(r["is_spam"]) for r in reports])
    system = evaluate(y, pred)
    system["sms"] = evaluate(y[is_sms], pred[is_sms])
    system["modern"] = evaluate(y[~is_sms], pred[~is_sms])
    system["engines"] = detector.engines
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    metrics["system_classic_only"] = metrics.get("system_classic_only") or metrics["system"]
    metrics["system"] = system
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Full system ({' + '.join(detector.engines)} + checks): accuracy {system['accuracy']:.4f} "
          f"F1 {system['f1']:.4f} | SMS F1 {system['sms']['f1']:.4f} | modern F1 {system['modern']['f1']:.4f}")


if __name__ == "__main__":
    main()
