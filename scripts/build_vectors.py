"""Compute the passage vectors that search by meaning uses.

    python -m scripts.build_vectors            # write corpus/vectors.npy and corpus/vectors.json
    python -m scripts.build_vectors --check    # recompute and compare with the committed vectors

Run it after every change to the corpus. The check allows tiny differences, because the
compressed model rounds slightly differently on Intel and Apple processors.
"""

import argparse
import json

import numpy as np

from scripts.download_model import FILES, REVISION
from src.corpus import CORPUS_DIR, load_corpus
from src.semantic import MODEL_FILE, OVERLAP, WINDOW, Embedder, corpus_fingerprint, windows

MIN_SIMILARITY = 0.95  # every recomputed vector must point almost the same way


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    texts, owners = windows(load_corpus())
    vectors = Embedder().embed(texts)
    if args.check:
        saved = np.load(CORPUS_DIR / "vectors.npy").astype(np.float32)
        about = json.loads((CORPUS_DIR / "vectors.json").read_text(encoding="utf-8"))
        if about["corpus_sha256"] != corpus_fingerprint() or saved.shape != vectors.shape:
            raise SystemExit("vectors are OUT OF DATE: run python -m scripts.build_vectors")
        lowest = float((saved * vectors).sum(axis=1).min())
        if lowest < MIN_SIMILARITY:
            raise SystemExit(f"vectors differ from the model's output (similarity {lowest:.3f})")
        print(f"vectors are up to date (lowest similarity {lowest:.3f})")
        return
    np.save(CORPUS_DIR / "vectors.npy", vectors.astype(np.float16))
    about = {
        "model": "BAAI/bge-small-en-v1.5 (MIT), ONNX conversion Xenova/bge-small-en-v1.5",
        "model_revision": REVISION,
        "model_sha256": FILES[MODEL_FILE][1],
        "corpus_sha256": corpus_fingerprint(),
        "window_words": WINDOW,
        "overlap_words": OVERLAP,
        "pieces": len(texts),
        "passages": len(set(owners)),
        "dimensions": int(vectors.shape[1]),
    }
    (CORPUS_DIR / "vectors.json").write_text(json.dumps(about, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(texts)} vectors for {about['passages']} passages")


if __name__ == "__main__":
    main()
