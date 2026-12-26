"""Learned risk combiner, the optional Extra Trees model, and the train/test split rule."""

import json

import pytest

import combiner as cb
from analyzer import Analyzer
from spam_utils import SpamDetector
from train import is_test_group


def make(models):
    return cb.Combiner({"models": models})


def test_variant_matches_available_models():
    assert cb.variant(0.3, 0.4) == "transformer+extra"
    assert cb.variant(0.3, None) == "transformer"
    assert cb.variant(None, 0.4) == "extra"
    assert cb.variant(None, None) == "classic"


def test_risk_is_a_probability_and_follows_weights():
    names = cb.FEATURES["classic"]
    c = make({"classic": {"features": names, "coef": [1.0] + [0.0] * (len(names) - 1), "intercept": 0.0}})
    low = c.risk(0.1, None, 0.1, 0, 0, 0, 1.0)
    high = c.risk(0.9, None, 0.9, 0, 0, 0, 1.0)
    assert 0 < low < 0.5 < high < 1


def test_missing_variant_falls_back_to_formula():
    analyzer = Analyzer(SpamDetector(), combiner=make({}))
    formula = Analyzer(SpamDetector(), combiner=None)
    text = "Congratulations! You won a FREE iPhone, claim now at http://win-prize.top"
    assert analyzer.analyze(text)["risk_score"] == formula.analyze(text)["risk_score"]


def test_learned_combiner_changes_the_risk():
    names = cb.FEATURES["classic"]
    always_safe = make({"classic": {"features": names, "coef": [0.0] * len(names), "intercept": -10.0}})
    report = Analyzer(SpamDetector(), combiner=always_safe).analyze("Win a FREE prize now http://x.top/claim")
    assert report["risk_score"] < 0.01 and not report["is_spam"]


def test_combiner_file_is_valid_when_present():
    if not cb.PATH.exists():
        pytest.skip("combiner not trained")
    data = json.loads(cb.PATH.read_text(encoding="utf-8"))
    for name, m in data["models"].items():
        assert m["features"] == cb.FEATURES[name]
        assert len(m["coef"]) == len(m["features"])


def test_training_only_templates_never_go_to_test():
    assert not any(is_test_group(f"t{prefix}{i:08x}") for prefix in ("s", "h") for i in range(400))
    assert any(is_test_group(f"s{i:08x}") for i in range(400))


def test_analyze_many_matches_analyze():
    a = Analyzer(SpamDetector())
    texts = ["See you at lunch tomorrow", "URGENT your KYC expired, update at http://sbi-kyc.top"]
    many = a.analyze_many(texts)
    assert [r["is_spam"] for r in many] == [a.analyze(t)["is_spam"] for t in texts]


def test_training_only_templates_are_not_near_copies_of_test_messages():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "data" / "check_overlap.py"
    spec = importlib.util.spec_from_file_location("check_overlap", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.overlaps().empty
