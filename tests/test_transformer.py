"""Transformer engine: blending, fallback, and (when the model file is present) real scoring."""

import pytest

import transformer_model
from spam_utils import SpamDetector

HAS_MODEL = (transformer_model.MODEL_DIR / "model.onnx").exists()


class FakeScorer:
    classic_weight = 0.5

    def __init__(self, value=1.0, fail=False):
        self.value, self.fail = value, fail

    def probabilities(self, texts):
        if self.fail:
            raise RuntimeError("out of memory")
        return [self.value for _ in texts]


@pytest.fixture()
def detector():
    return SpamDetector()


def test_blend_and_engines(detector):
    detector.transformer = FakeScorer(1.0)
    (blended, classic, deep), = detector.scored(["see you at lunch"])
    assert deep == 1.0
    assert blended == pytest.approx(0.5 * classic + 0.5 * 1.0)
    assert "transformer" in " ".join(detector.engines).lower()


def test_falls_back_to_classic_if_transformer_fails(detector):
    detector.transformer = FakeScorer(fail=True)
    (blended, classic, deep), = detector.scored(["see you at lunch"])
    assert deep is None and blended == classic


def test_can_be_turned_off(monkeypatch):
    monkeypatch.setenv("SPAMFINDER_TRANSFORMER", "0")
    assert transformer_model.load_transformer() is None


def test_missing_model_is_not_an_error(tmp_path):
    assert transformer_model.load_transformer(tmp_path) is None


@pytest.mark.skipif(not HAS_MODEL, reason="transformer model not built (run train_transformer.py)")
def test_real_model_separates_scam_from_normal():
    scorer = transformer_model.load_transformer()
    assert scorer is not None
    scam, normal, hinglish = scorer.probabilities([
        "URGENT: your account is blocked. Verify your KYC now at http://sbi-kyc-update.top or it will be closed",
        "Running 10 minutes late, start the meeting without me",
        "Aapka bijli ka connection aaj raat 9:30 baje kat jayega. Turant is number par call karein 9876543210",
    ])
    assert scam > 0.5 > normal
    assert hinglish > normal


def test_big_batches_use_classic_only(detector):
    detector.transformer = FakeScorer(1.0)
    texts = ["hello"] * (detector.TRANSFORMER_MAX_BATCH + 1)
    assert all(deep is None for _, _, deep in detector.scored(texts))
