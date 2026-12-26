"""Rules for the real-world data: it is optional, private details are filled in, and test messages stay locked."""

import importlib.util
import random
import re
from pathlib import Path

import numpy as np
import pytest

import train

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("real_reports", ROOT / "data" / "real_reports.py")
rr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rr)


def test_training_works_without_the_downloaded_files(monkeypatch, tmp_path):
    monkeypatch.setattr(train, "BASE_DIR", tmp_path)
    empty = train.load_real("train")
    assert len(empty) == 0 and list(empty.columns) == ["label", "text", "source", "group"]
    assert len(train.finish(empty)) == 0


def test_masked_details_are_filled():
    text = rr.fill("Hi <NAMED_ENTITY>, pay at <URL> or call <PHONE_NUMBER> by <DATE_TIME> ref <US_SSN>", random.Random(1))
    assert not re.search(r"<[A-Z_]+>", text)


def test_genuine_codes_are_not_treated_as_scams():
    code = "Your OTP is 482913. Do not share it with anyone."
    trap = "Your OTP is 482913, do not share. Not you? Click <URL>"
    assert rr.OTP.search(code) and rr.KEEP_SECRET.search(code) and not rr.ASKS.search(code)
    assert rr.ASKS.search(trap)
    assert rr.ROUTINE.search("Your order has been delivered")


def test_locked_messages_never_reach_training():
    hashes = rr.HASHES.read_text(encoding="utf-8").split()
    assert len(hashes) == len(set(hashes)) == 3146
    scams, used = rr.RAW / "test_scams.csv", rr.RAW / "train.csv"
    if not (scams.exists() and used.exists()):
        pytest.skip("real-world files not downloaded")
    import pandas as pd
    test = pd.read_csv(scams)
    assert set(test["raw"].map(rr.sha)) == set(hashes)
    seen = set(rr.norm(pd.concat([pd.read_csv(rr.RAW / f)["text"] for f in ("train.csv", "val.csv")])))
    locked = pd.concat([test["text"], pd.read_csv(rr.RAW / "test_genuine.csv")["text"]])
    assert not seen & set(rr.norm(locked))


def test_mean_f1_counts_each_source_equally():
    y = np.array([1, 0, 1, 1, 1, 1])
    pred = np.array([1, 0, 0, 0, 0, 0])
    assert train.mean_f1(y, pred, ["a", "a", "b", "b", "b", "b"]) == pytest.approx(0.5)
