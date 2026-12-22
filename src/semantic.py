"""Search the law by meaning, using a small embedding model that runs inside the app.

An embedding turns text into a list of numbers (a vector). Texts with similar meanings get
vectors that point the same way, so "delete my data" lands near "right to erasure".

The passage vectors are computed in advance (scripts/build_vectors.py). At run time only the
question is embedded, on this server: it is never sent to another service.
"""

import hashlib
import json
from pathlib import Path

import numpy as np

from src.config import PROJECT_ROOT
from src.corpus import CORPUS_DIR, Passage
from src.search import SearchHit

MODEL_DIR = PROJECT_ROOT / "models" / "bge-small-en-v1.5"
MODEL_FILE = "model_quantized.onnx"
# The model's authors recommend this opening for questions (not for passages).
QUESTION_PREFIX = "Represent this sentence for searching relevant passages: "
WINDOW, OVERLAP = 150, 30  # words; long sections are embedded in overlapping pieces
MAX_TOKENS = 512
BATCH = 16


def model_available(model_dir: Path = MODEL_DIR) -> bool:
    return (model_dir / MODEL_FILE).exists() and (model_dir / "tokenizer.json").exists()


def corpus_fingerprint(corpus_dir: Path = CORPUS_DIR) -> str:
    return hashlib.sha256((corpus_dir / "chunks.jsonl").read_bytes()).hexdigest()


def windows(passages: dict[str, Passage]) -> tuple[list[str], list[str]]:
    """Cut every passage into pieces of WINDOW words. Returns the pieces and their passage IDs."""
    texts, owners = [], []
    for passage in passages.values():
        words = passage.text.split()
        for start in range(0, max(len(words) - OVERLAP, 1), WINDOW - OVERLAP):
            texts.append(f"{passage.title}. {' '.join(words[start : start + WINDOW])}")
            owners.append(passage.id)
    return texts, owners


class Embedder:
    """Runs the model: text in, one vector of length 1 per text out."""

    def __init__(self, model_dir: Path = MODEL_DIR) -> None:
        import onnxruntime
        from tokenizers import Tokenizer

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 1  # the server has a fraction of one CPU
        self.session = onnxruntime.InferenceSession(
            model_dir / MODEL_FILE, options, providers=["CPUExecutionProvider"]
        )
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(MAX_TOKENS)
        self.tokenizer.enable_padding()

    def embed(self, texts: list[str]) -> np.ndarray:
        batches = []
        for start in range(0, len(texts), BATCH):
            encoded = self.tokenizer.encode_batch(texts[start : start + BATCH])
            ids = np.array([e.ids for e in encoded], dtype=np.int64)
            mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
            output = self.session.run(
                None,
                {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)},
            )[0]
            batches.append(output[:, 0])  # this model puts the meaning in its first token
        vectors = np.concatenate(batches)
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def embed_question(self, question: str) -> np.ndarray:
        return self.embed([QUESTION_PREFIX + question])[0]


class SemanticIndex:
    """Compares a question's vector with the stored vectors of every passage."""

    def __init__(
        self, passages: dict[str, Passage], embedder: Embedder, corpus_dir: Path = CORPUS_DIR
    ) -> None:
        about = json.loads((corpus_dir / "vectors.json").read_text(encoding="utf-8"))
        if about["corpus_sha256"] != corpus_fingerprint(corpus_dir):
            raise ValueError("vectors are older than the corpus: run scripts/build_vectors.py")
        self.passages, self.embedder = passages, embedder
        self.vectors = np.load(corpus_dir / "vectors.npy").astype(np.float32)
        _, self.owners = windows(passages)
        if len(self.owners) != len(self.vectors):
            raise ValueError("vectors do not match the passages")

    def search(
        self, question: str, limit: int = 5, source_ids: set[str] | None = None
    ) -> list[SearchHit]:
        """Best passages first. A long passage scores as well as its best piece."""
        similarity = self.vectors @ self.embedder.embed_question(question)
        best: dict[str, float] = {}
        for owner, score in zip(self.owners, similarity.tolist(), strict=True):
            if source_ids is None or self.passages[owner].source_id in source_ids:
                best[owner] = max(score, best.get(owner, -1.0))
        ranked = sorted(best.items(), key=lambda item: (-item[1], item[0]))[:limit]
        return [SearchHit(score=round(s, 3), passage=self.passages[i]) for i, s in ranked]
