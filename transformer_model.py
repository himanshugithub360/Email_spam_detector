"""Runs the fine-tuned multilingual transformer (int8 ONNX) for the web app.

Only needs `onnxruntime` and `tokenizers` (no PyTorch). Everything here is optional: if the model files
or the libraries are missing, or the server is short of memory, `load_transformer()` returns None and
SpamFinder keeps working with the classic model alone.

Turn it off with the environment variable SPAMFINDER_TRANSFORMER=0.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import numpy as np

from text_normalize import model_text

log = logging.getLogger("spamfinder.transformer")
MODEL_DIR = Path(__file__).resolve().parent / "models" / "transformer"


class TransformerScorer:
    def __init__(self, model_dir: Path = MODEL_DIR, threads: int | None = None):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        model_dir = Path(model_dir)
        self.info = json.loads((model_dir / "info.json").read_text(encoding="utf-8")) \
            if (model_dir / "info.json").exists() else {}
        self.max_len = int(self.info.get("max_len", 128))
        self.classic_weight = float(self.info.get("classic_weight", 0.5))
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(self.max_len)
        self.pad_id = self.tokenizer.token_to_id("[PAD]") or 0

        opts = ort.SessionOptions()
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        opts.intra_op_num_threads = threads or int(os.getenv("SPAMFINDER_TRANSFORMER_THREADS", "2"))
        opts.inter_op_num_threads = 1
        opts.enable_cpu_mem_arena = False  # keeps memory low on small servers
        self.session = ort.InferenceSession(str(model_dir / "model.onnx"), opts, providers=["CPUExecutionProvider"])

    def probabilities(self, texts: list[str], batch_size: int = 8) -> list[float]:
        if not texts:
            return []
        ids = [e.ids for e in self.tokenizer.encode_batch([model_text(t or "") for t in texts])]
        out = np.zeros(len(ids), dtype=np.float64)
        order = sorted(range(len(ids)), key=lambda k: len(ids[k]))  # similar lengths → little padding
        for start in range(0, len(order), batch_size):
            group = order[start:start + batch_size]
            width = max(len(ids[k]) for k in group)
            x = np.full((len(group), width), self.pad_id, dtype=np.int64)
            m = np.zeros((len(group), width), dtype=np.int64)
            for row, k in enumerate(group):
                x[row, :len(ids[k])] = ids[k]
                m[row, :len(ids[k])] = 1
            probs = self.session.run(["probs"], {"input_ids": x, "attention_mask": m})[0][:, 1]
            out[group] = probs
        return [float(p) for p in out]


def load_transformer(model_dir: Path = MODEL_DIR) -> TransformerScorer | None:
    if os.getenv("SPAMFINDER_TRANSFORMER", "1").strip().lower() in ("0", "false", "off", "no"):
        log.info("Transformer turned off by SPAMFINDER_TRANSFORMER")
        return None
    if not (Path(model_dir) / "model.onnx").exists():
        return None
    try:
        scorer = TransformerScorer(model_dir)
        scorer.probabilities(["warm-up"])
        return scorer
    except (ImportError, MemoryError, OSError, RuntimeError) as exc:  # noqa: BLE001 - optional component
        log.warning("Transformer not loaded (%s); using the classic model only", exc)
        return None
