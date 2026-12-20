import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from spam_utils import SpamDetector, transform_text, transfrom_text  # noqa: E402


def test_transform_lowercases_stems_and_drops_stopwords():
    assert transform_text("I am LOVING the Dancing!!") == "love danc"


def test_transform_keeps_numbers_and_drops_punctuation():
    assert transform_text("Call 0800 now!!! ...") == "call 0800"


def test_old_function_name_still_works():
    assert transfrom_text("Hello there") == transform_text("Hello there")


@pytest.fixture(scope="module")
def detector():
    return SpamDetector()


def test_obvious_spam(detector):
    result = detector.predict("WINNER!! You have won a free prize. Call now to claim your cash award")
    assert result.is_spam
    assert result.label == "Spam"
    assert "claim" in result.spam_words


def test_obvious_ham(detector):
    result = detector.predict("Are we still meeting for lunch tomorrow?")
    assert not result.is_spam
    assert result.spam_probability < 0.5


def test_threshold_changes_decision(detector):
    text = "Free entry to win tickets, text WIN now"
    p = detector.predict(text).spam_probability
    assert detector.predict(text, threshold=0.0).is_spam
    assert detector.predict(text, threshold=min(p + 0.01, 1.01)).is_spam is False


def test_predict_many_handles_empty_and_none(detector):
    results = detector.predict_many(["", None, "hello"])
    assert len(results) == 3
    assert all(0.0 <= r.spam_probability <= 1.0 for r in results)
