"""Fine-tune a multilingual DistilBERT spam classifier and ship it as a small int8 ONNX model.

Why a transformer: the word/character model is excellent on wording it has seen, but a transformer
understands meaning, so it catches scam styles that use new words ("unseen" templates) better.

What this script does
  1. Uses exactly the same data and train/test split as train.py (modern scams are split by template,
     so the test set measures scam styles the model never saw).
  2. Shrinks the 119k-token multilingual vocabulary to the tokens the training data uses plus every
     single-character piece. Unseen words still split into smaller pieces, but the model shrinks from
     ~540 MB to well under 100 MB, so it fits in git and in a 512 MB server.
  3. Fine-tunes on CPU (dynamic padding keeps short SMS fast), picks the best epoch on a validation split.
  4. Exports to ONNX, quantizes to int8, checks the int8 model still agrees, and picks the blend weight
     with the existing model on the validation split.
  5. Writes models/transformer/{model.onnx, tokenizer.json, info.json} and adds a "transformer"
     section to metrics.json.

Needs the training extras (not used by the web app):
    pip install torch --index-url https://download.pytorch.org/whl/cpu
    pip install transformers tokenizers onnx onnxruntime onnxscript scikit-learn pandas nltk
Usage:
    python train_transformer.py [--epochs 3] [--base distilbert-base-multilingual-cased]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from spam_utils import BASE_DIR, METRICS_PATH, SpamDetector
from text_normalize import model_text
from train import RANDOM_STATE, evaluate, finish, is_test_group, load_modern, load_real, load_sms, mean_f1

OUT_DIR = BASE_DIR / "models" / "transformer"
MAX_LEN = 128


def split_data(test_size: float = 0.2):
    sms = finish(load_sms(BASE_DIR / "spam.csv"))
    modern = finish(load_modern(BASE_DIR / "data" / "modern_messages.csv"))
    sms_train, sms_test = train_test_split(sms, test_size=test_size, random_state=RANDOM_STATE,
                                           stratify=sms["target"])
    in_test = modern["group"].map(is_test_group)
    modern_train, modern_test = modern[~in_test], modern[in_test]
    # Validation (for picking the epoch and the blend weight) comes out of the training side only,
    # again by template for modern messages, so the test set stays untouched.
    sms_tr, sms_val = train_test_split(sms_train, test_size=0.12, random_state=RANDOM_STATE,
                                       stratify=sms_train["target"])
    in_val = modern_train["group"].map(lambda g: int(hashlib.md5(f"val{g}".encode()).hexdigest(), 16) % 6 == 0)
    real_train, real_val = finish(load_real("train")), finish(load_real("val"))
    train_df = pd.concat([sms_tr, modern_train[~in_val], real_train], ignore_index=True)
    val_df = pd.concat([sms_val, modern_train[in_val], real_val], ignore_index=True)
    test_df = pd.concat([sms_test, modern_test], ignore_index=True)
    for df in (train_df, val_df, test_df):
        df["model_text"] = df["text"].map(model_text)
    return train_df, val_df, test_df


# ---------------------------------------------------------------------------------------------- vocab
def prune_vocab(tokenizer, model, texts: list[str]):
    """Keep special tokens, single-character pieces and every token the training data uses."""
    from tokenizers import Tokenizer

    vocab: dict[str, int] = tokenizer.get_vocab()
    used: set[int] = set()
    for t in texts:
        used.update(tokenizer(t, truncation=True, max_length=MAX_LEN)["input_ids"])
    keep = set(tokenizer.all_special_ids) | used
    for tok, idx in vocab.items():
        piece = tok[2:] if tok.startswith("##") else tok
        if len(piece) == 1:
            keep.add(idx)
    old_ids = sorted(keep)
    id_to_tok = {i: t for t, i in vocab.items()}
    new_vocab = {id_to_tok[old]: new for new, old in enumerate(old_ids)}

    spec = json.loads(tokenizer.backend_tokenizer.to_str())
    spec["model"]["vocab"] = new_vocab
    for name, item in (spec.get("post_processor") or {}).get("special_tokens", {}).items():
        item["ids"] = [new_vocab[name]]
    for added in spec.get("added_tokens", []):
        added["id"] = new_vocab[added["content"]]
    spec["padding"] = None
    spec["truncation"] = None
    new_tok = Tokenizer.from_str(json.dumps(spec))

    import torch
    emb = model.get_input_embeddings()
    new_emb = torch.nn.Embedding(len(old_ids), emb.weight.shape[1], padding_idx=new_vocab[tokenizer.pad_token])
    new_emb.weight.data = emb.weight.data[torch.tensor(old_ids)].clone()
    model.set_input_embeddings(new_emb)
    model.config.vocab_size = len(old_ids)
    model.config.pad_token_id = new_vocab[tokenizer.pad_token]
    return new_tok, new_vocab[tokenizer.pad_token]


def encode(tok, texts: list[str]) -> list[list[int]]:
    tok.enable_truncation(MAX_LEN)
    return [e.ids for e in tok.encode_batch(texts)]


def batches(ids: list[list[int]], labels, batch_size: int, pad_id: int, shuffle: bool):
    import torch
    order = list(range(len(ids)))
    if shuffle:
        random.shuffle(order)
        # Group similar lengths together (within shuffled chunks) so padding stays small.
        chunks = [order[i:i + batch_size * 50] for i in range(0, len(order), batch_size * 50)]
        order = [j for c in chunks for j in sorted(c, key=lambda k: len(ids[k]))]
        groups = [order[i:i + batch_size] for i in range(0, len(order), batch_size)]
        random.shuffle(groups)
    else:
        order.sort(key=lambda k: len(ids[k]))
        groups = [order[i:i + batch_size] for i in range(0, len(order), batch_size)]
    for g in groups:
        width = max(len(ids[k]) for k in g)
        x = torch.full((len(g), width), pad_id, dtype=torch.long)
        m = torch.zeros((len(g), width), dtype=torch.long)
        for row, k in enumerate(g):
            x[row, :len(ids[k])] = torch.tensor(ids[k])
            m[row, :len(ids[k])] = 1
        y = torch.tensor([int(labels[k]) for k in g]) if labels is not None else None
        yield g, x, m, y


def torch_probs(model, ids, pad_id) -> np.ndarray:
    import torch
    model.eval()
    out = np.zeros(len(ids))
    with torch.no_grad():
        for g, x, m, _ in batches(ids, None, 64, pad_id, shuffle=False):
            p = torch.softmax(model(input_ids=x, attention_mask=m).logits, dim=-1)[:, 1].numpy()
            out[g] = p
    return out


def scores(y, p, is_sms, threshold=0.5) -> dict:
    pred = (p >= threshold).astype(int)
    res = evaluate(y, pred)
    res["sms"] = evaluate(y[is_sms], pred[is_sms])
    res["modern"] = evaluate(y[~is_sms], pred[~is_sms])
    res["score"] = (res["sms"]["f1"] + res["modern"]["f1"]) / 2
    return res


# ---------------------------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="distilbert-base-multilingual-cased")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=4e-5)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--threads", type=int, default=0)
    args = ap.parse_args()

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

    random.seed(RANDOM_STATE)
    np.random.seed(RANDOM_STATE)
    torch.manual_seed(RANDOM_STATE)
    if args.threads:
        torch.set_num_threads(args.threads)

    train_df, val_df, test_df = split_data()
    print(f"train {len(train_df)} | val {len(val_df)} | test {len(test_df)}", flush=True)

    hf_tok = AutoTokenizer.from_pretrained(args.base)
    model = AutoModelForSequenceClassification.from_pretrained(args.base, num_labels=2)
    before = len(hf_tok)
    tok, pad_id = prune_vocab(hf_tok, model, list(train_df["model_text"]))
    print(f"vocab {before} -> {model.config.vocab_size} tokens", flush=True)

    tr_ids, va_ids, te_ids = (encode(tok, list(d["model_text"])) for d in (train_df, val_df, test_df))
    y_tr, y_va, y_te = (d["target"].values for d in (train_df, val_df, test_df))
    sms_va, sms_te = (val_df["source"] == "sms").values, (test_df["source"] == "sms").values

    steps = math.ceil(len(tr_ids) / args.batch) * args.epochs
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    sched = get_linear_schedule_with_warmup(opt, int(0.06 * steps), steps)
    spam_share = y_tr.mean()
    loss_fn = torch.nn.CrossEntropyLoss(weight=torch.tensor([1.0, float(min(4.0, (1 - spam_share) / spam_share / 2))], dtype=torch.float32))

    best_score, best_state, history = -1.0, None, []
    t0 = time.time()
    for epoch in range(1, args.epochs + 1):
        model.train()
        total, n = 0.0, 0
        for step, (_, x, m, y) in enumerate(batches(tr_ids, y_tr, args.batch, pad_id, shuffle=True), 1):
            loss = loss_fn(model(input_ids=x, attention_mask=m).logits, y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            total, n = total + loss.item(), n + 1
            if step % 50 == 0:
                print(f"  epoch {epoch} step {step} loss {total / n:.4f} ({time.time() - t0:.0f}s)", flush=True)
        p_val = torch_probs(model, va_ids, pad_id)
        val = scores(y_va, p_val, sms_va)
        val["score"] = mean_f1(y_va, (p_val >= 0.5).astype(int), val_df["source"])
        history.append({"epoch": epoch, "loss": total / n, "val_score": val["score"],
                        "val_sms_f1": val["sms"]["f1"], "val_modern_f1": val["modern"]["f1"]})
        print(f"epoch {epoch}: loss {total / n:.4f} | val SMS F1 {val['sms']['f1']:.4f} "
              f"other F1 {val['modern']['f1']:.4f} mean {val['score']:.4f}", flush=True)
        if val["score"] > best_score:
            best_score = val["score"]
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_state)
    model.eval()

    # ------------------------------------------------------------------ export + quantize
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fp32 = OUT_DIR / "model.fp32.onnx"
    dummy = (torch.tensor([tr_ids[0]]), torch.ones((1, len(tr_ids[0])), dtype=torch.long))

    class Wrapped(torch.nn.Module):
        def __init__(self, m):
            super().__init__()
            self.m = m

        def forward(self, input_ids, attention_mask):
            return torch.softmax(self.m(input_ids=input_ids, attention_mask=attention_mask).logits, dim=-1)

    torch.onnx.export(Wrapped(model), dummy, str(fp32), input_names=["input_ids", "attention_mask"],
                      output_names=["probs"], opset_version=17, dynamo=False,
                      dynamic_axes={"input_ids": {0: "b", 1: "s"}, "attention_mask": {0: "b", 1: "s"},
                                    "probs": {0: "b"}})
    from onnxruntime.quantization import QuantType, quantize_dynamic
    int8 = OUT_DIR / "model.onnx"
    quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8)
    fp32.unlink()
    (OUT_DIR / "model.fp32.onnx.data").unlink(missing_ok=True)
    tok.no_truncation()
    tok.save(str(OUT_DIR / "tokenizer.json"))

    # ------------------------------------------------------------------ evaluate what actually ships
    from transformer_model import TransformerScorer
    scorer = TransformerScorer(OUT_DIR, threads=args.threads or None)
    p_va = np.array(scorer.probabilities(list(val_df["text"])))
    p_te = np.array(scorer.probabilities(list(test_df["text"])))
    agree = float(np.mean((p_te >= 0.5) == (torch_probs(model, te_ids, pad_id) >= 0.5)))

    classic = SpamDetector()
    c_va = np.array(classic.spam_probabilities(list(val_df["text"])))
    c_te = np.array(classic.spam_probabilities(list(test_df["text"])))
    best_w, best_blend = 1.0, -1.0
    for w in np.linspace(0, 1, 11):  # w = share of the classic model in the blend
        s = mean_f1(y_va, (w * c_va + (1 - w) * p_va >= 0.5).astype(int), val_df["source"])
        if s > best_blend + 1e-9:
            best_w, best_blend = float(w), s

    transformer_res = scores(y_te, p_te, sms_te)
    classic_res = scores(y_te, c_te, sms_te)
    blend_res = scores(y_te, best_w * c_te + (1 - best_w) * p_te, sms_te)
    size_mb = int8.stat().st_size / 1e6

    print(f"\nint8 ONNX model: {size_mb:.1f} MB, agrees with PyTorch on {agree:.1%} of test messages")
    for name, r in (("classic", classic_res), ("transformer", transformer_res), (f"blend w={best_w:.1f}", blend_res)):
        print(f"{name:>16}: F1 {r['f1']:.4f} | SMS F1 {r['sms']['f1']:.4f} | "
              f"unseen modern F1 {r['modern']['f1']:.4f} recall {r['modern']['recall']:.4f}")

    info = {
        "base_model": args.base,
        "max_len": MAX_LEN,
        "vocab_size": int(model.config.vocab_size),
        "classic_weight": best_w,
        "size_mb": round(size_mb, 1),
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (OUT_DIR / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")

    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    metrics["transformer"] = {**info, "history": history, "int8_agreement": agree,
                              "test": transformer_res, "blend_test": blend_res, "classic_test": classic_res}
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"Saved {OUT_DIR.relative_to(BASE_DIR)} and the 'transformer' section of metrics.json")


if __name__ == "__main__":
    main()
