"""Prepare real-world messages for training and testing. Nothing here is committed: only this script is.

Sources, downloaded by hand into artifacts/real_world/ (see README, "Real-world data"):
  * final_dataset_output.csv  scam texts reported by real users, 2025 (Agarwal et al., "Fishing for
                              Smishing", IMC '25, CC BY 4.0). Private details are masked with tags.
  * nus/en.zip                real personal English texts (Chen & Kan, NUS SMS Corpus, 2013)
  * tatoeba/<lang>.tsv.bz2    everyday sentences in 7 languages (tatoeba.org, CC BY 2.0 FR)

    python data/real_reports.py      writes artifacts/real_world/{train,val,test}.csv

Rules that keep the test honest:
  * The test scams are locked by hash in data/real_test_hashes.txt. Training reports that look like one of them
    (the same campaign with small changes) are dropped.
  * Genuine texts are split by sender, and texts that also appear in spam.csv are dropped.
  * Many "reports" are ordinary messages (real one-time codes, delivery notices). A report is only trained on as
    a scam if it asks for something: a link, a number to call, or a lure. One-line "wrong number" openers are left
    out, because the text alone is the same as a genuine one.
"""

from __future__ import annotations

import bz2
import hashlib
import random
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "artifacts" / "real_world"
HASHES = Path(__file__).with_name("real_test_hashes.txt")
LANGS = {"English": "eng", "Spanish": "spa", "French": "fra", "German": "deu", "Portuguese": "por",
         "Hindi": "hin", "Dutch": "nld", "Italian": "ita"}
# More scams than this only added false alarms on validation, without catching more.
MAX_SPAM = 3000
NUS_TRAIN, NUS_TEST = 1700, 1000
TATOEBA_TRAIN, TATOEBA_TEST = 250, 100  # per language

TAG = re.compile(r"<([A-Z_]{2,30})>")
CUE = re.compile(
    r"(?i)<URL>|<PHONE_NUMBER>|https?:|www\.|\b(?:click|tap|call|contact|reply|verify|update|confirm|claim|visit|"
    r"log ?in|sign ?in|won|winner|prize|blocked|suspended|locked|expire[ds]?|disconnected|unpaid|refund|loan|earn|"
    r"job|whats ?app|telegram|kyc|fee|reward|gift|bonus|invest\w*|bitcoin|crypto)\b")
OTP = re.compile(r"(?i)\b(?:otp|one[- ]time (?:pin|password|passcode|code)|verification code|security code|passcode)\b")
KEEP_SECRET = re.compile(r"(?i)(?:do not|don'?t|never|not to) (?:share|disclose|give|reveal)|valid (?:for|till|until)")
ASKS = re.compile(r"(?i)<URL>|<PHONE_NUMBER>|https?:|www\.|\b(?:click|call|visit|blocked|suspended|if (?:this|it) was ?n.?t)\b")
ROUTINE = re.compile(
    r"(?i)\b(?:has been|was|is) (?:successfully )?(?:delivered|shipped|dispatched|picked up)\b|out for delivery"
    r"|thank you for (?:your (?:order|payment|purchase)|shopping|ordering|banking)|\b(?:credited to|debited from)\b"
    r"|your appointment|recharge (?:of|was|is) .*success|available balance|avl\.? ?bal")
FAMILY = {"hey mum/dad"}


def norm(s: pd.Series) -> pd.Series:
    return (s.str.lower().str.replace(r"<[^<>]{2,30}>|https?://\S+|[\W\d_]+", " ", regex=True).str.strip())


def sha(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def fill(text: str, rng: random.Random) -> str:
    """Put varied, realistic values where the researchers masked private details."""
    def value(m: re.Match) -> str:
        k = m.group(1)
        if k == "URL":
            return rng.choice(["https://", "http://", ""]) + rng.choice(
                ["bit.ly/", "is.gd/", "cutt.ly/", "tinyurl.com/", "my-page.info/", "secure-form.net/", "web-portal.com/",
                 "customer-page.org/", "online-help.site/"]) + "".join(rng.choices("abcdefghkmnpqrstuvwxyz23456789", k=6))
        if k == "PHONE_NUMBER":
            return rng.choice(["+91", "+44 7", "+1 ", "0", ""]) + "".join(rng.choices("0123456789", k=10))
        if k == "NAMED_ENTITY":
            return rng.choice(["Rahul", "Sarah", "David", "Maria", "Priya", "Anna", "Mark", "Laura", "Amit", "Peter"])
        if k == "DATE_TIME":
            return rng.choice(["today", "tomorrow", "Monday", "Friday", "24 hours", "12/03", "21 June", "10:30"])
        if k == "LOCATION":
            return rng.choice(["London", "Delhi", "Madrid", "Mumbai", "New York", "Paris", "Berlin"])
        if k == "EMAIL_ADDRESS":
            return "contact" + str(rng.randint(1, 99)) + "@example.com"
        if k == "NRP":
            return rng.choice(["Indian", "British", "Spanish"])
        return "".join(rng.choices("0123456789", k=rng.choice([4, 6, 8, 9])))
    return TAG.sub(value, text)


def max_similarity(a: pd.Series, b: pd.Series, vec) -> np.ndarray:
    B = vec.transform(b).T.tocsr()
    A = vec.transform(a)
    return np.concatenate([(A[i:i + 1000] @ B).max(axis=1).toarray().ravel() for i in range(0, A.shape[0], 1000)])


def drop_near_duplicates(d: pd.DataFrame, vec, limit: float) -> pd.DataFrame:
    """Keep one message per campaign: drop a message if an earlier kept block has a close copy."""
    X = vec.transform(d["k"])
    keep: list[int] = []
    for i in range(0, X.shape[0], 1000):
        block = X[i:i + 1000]
        ok = np.ones(block.shape[0], bool)
        if keep:
            ok &= (block @ X[keep].T).max(axis=1).toarray().ravel() < limit
        inner = (block @ block.T).tocoo()
        for r, c, v in zip(inner.row, inner.col, inner.data):
            if v >= limit and c < r and ok[c]:
                ok[r] = False
        keep += [i + j for j in np.flatnonzero(ok)]
    return d.iloc[keep]


def load_reports() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    d = pd.read_csv(RAW / "final_dataset_output.csv", low_memory=False)[["text", "language", "scam_type"]]
    d["raw"] = d["text"].astype(str).str.strip()
    d["k"] = norm(d["raw"])
    d = d[d["k"].str.len() >= 10].drop_duplicates("k").reset_index(drop=True)
    locked = set(HASHES.read_text(encoding="utf-8").split())
    in_test = d["raw"].map(sha).isin(locked)
    test, pool = d[in_test], d[~in_test]
    pool = pool[pool["language"].isin(LANGS)].sample(frac=1, random_state=11)

    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4), min_df=2, max_features=60000).fit(d["k"])
    near_test = max_similarity(pool["k"], test["k"], vec) >= 0.6
    print(f"reports: {len(d)} unique | locked test {len(test)} | dropped as look-alikes of the test {near_test.sum()}")
    pool = drop_near_duplicates(pool[~near_test], vec, 0.75)

    codes = pool["raw"].map(lambda s: bool(OTP.search(s)))
    genuine = codes & pool["raw"].map(lambda s: bool(KEEP_SECRET.search(s)) and not ASKS.search(s))
    asks = pool["raw"].map(lambda s: bool(CUE.search(s))) | (pool["language"].ne("English") & pool["raw"].str.contains("<URL>|<PHONE"))
    routine = pool["raw"].map(lambda s: bool(ROUTINE.search(s)))
    scam = ((asks | pool["scam_type"].isin(FAMILY)) & ~codes & ~routine
            & pool["scam_type"].ne("wrong number") & pool["k"].str.len().ge(25))
    print(f"  after one-per-campaign {len(pool)} | kept as scams {scam.sum()} | genuine one-time codes {genuine.sum()} "
          f"| left out as unclear {len(pool) - scam.sum() - genuine.sum()}")
    return test, pool[scam], pool[genuine]


def load_nus() -> tuple[pd.DataFrame, pd.DataFrame]:
    import html
    z = zipfile.ZipFile(RAW / "nus" / "en.zip")
    s = z.read(z.infolist()[0]).decode("utf-8", "replace")
    rows = re.findall(r"<text>(.*?)</text>.*?<userID>(.*?)</userID>", s, re.S)
    d = pd.DataFrame(rows, columns=["raw", "user"])
    d["raw"] = d["raw"].map(html.unescape).str.strip()
    d["k"] = norm(d["raw"])
    sms = pd.read_csv(BASE / "spam.csv", encoding="latin-1").iloc[:, 1].astype(str)
    d = d[(d["k"].str.len() >= 10) & ~d["k"].isin(set(norm(sms)))].drop_duplicates("k")
    in_test = d["user"].map(lambda u: int(hashlib.md5(f"nus{u}".encode()).hexdigest(), 16) % 5 == 0)
    # No single sender may dominate either side.
    pick = lambda x, n: (x.sample(frac=1, random_state=5).groupby("user").head(40)).head(n)  # noqa: E731
    d["language"] = "English"
    return pick(d[~in_test], NUS_TRAIN), pick(d[in_test], NUS_TEST)


def load_tatoeba() -> tuple[pd.DataFrame, pd.DataFrame]:
    train, test = [], []
    for name, code in LANGS.items():
        path = RAW / "tatoeba" / f"{code}.tsv.bz2"
        if not path.exists():
            continue
        lines = bz2.open(path, "rt", encoding="utf-8").read().splitlines()
        rng = random.Random(code)
        texts = [x.split("\t")[2] for x in rng.sample(lines, 6000)]
        texts = list(dict.fromkeys(t for t in texts if 20 <= len(t) <= 200))
        # Join one to three sentences, so lengths look like messages rather than single sentences.
        out, i = [], 0
        while len(out) < TATOEBA_TRAIN + TATOEBA_TEST and i + 3 < len(texts):
            n = rng.choice([1, 1, 2, 3])
            out.append(" ".join(texts[i:i + n]))
            i += n
        d = pd.DataFrame({"raw": out, "language": name})
        test.append(d.iloc[:TATOEBA_TEST])
        train.append(d.iloc[TATOEBA_TEST:])
    return pd.concat(train), pd.concat(test)


def main() -> None:
    rng = random.Random(3)
    test, scam, codes = load_reports()
    # Every scam in the smaller languages, topped up with English ones to MAX_SPAM.
    other, english = scam[scam["language"] != "English"], scam[scam["language"] == "English"]
    scam = pd.concat([other, english.sample(min(MAX_SPAM - len(other), len(english)), random_state=7)])
    n_codes = len(codes) // 4
    nus_train, nus_test = load_nus()
    tat_train, tat_test = load_tatoeba()

    def part(d, label, kind):
        return pd.DataFrame({"label": label, "text": [fill(t, rng) for t in d["raw"]], "source": "real", "kind": kind,
                             "language": d["language"].values,
                             "scam_type": d["scam_type"].values if "scam_type" in d else ""})

    train = pd.concat([part(scam, "spam", "report"), part(codes.iloc[n_codes:], "ham", "code"),
                       part(nus_train, "ham", "personal"), part(tat_train, "ham", "everyday")], ignore_index=True)
    train["group"] = ["r" + sha(t) for t in train["text"]]
    in_val = train["group"].map(lambda g: int(hashlib.md5(f"val{g}".encode()).hexdigest(), 16) % 8 == 0)
    ham_test = pd.concat([part(codes.iloc[:n_codes], "ham", "code"), part(nus_test, "ham", "personal"),
                          part(tat_test, "ham", "everyday")], ignore_index=True)
    train[~in_val].to_csv(RAW / "train.csv", index=False)
    train[in_val].to_csv(RAW / "val.csv", index=False)
    ham_test.to_csv(RAW / "test_genuine.csv", index=False)
    for name, d in (("train", train[~in_val]), ("val", train[in_val]), ("test_genuine", ham_test)):
        print(name, len(d), d.groupby(["label", "kind"]).size().to_dict())
    print(train[train.label == "spam"].language.value_counts().to_dict())


if __name__ == "__main__":
    main()
