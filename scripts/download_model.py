"""Download the embedding model into models/ and check it.

    python scripts/download_model.py

Uses only the standard library, so the Docker build can run it before the app is copied.
The model is BAAI/bge-small-en-v1.5 (MIT licence), as converted to a small ONNX file by
Xenova/bge-small-en-v1.5. The exact version is pinned, and every file must match its SHA-256.
"""

import hashlib
import urllib.request
from pathlib import Path

REVISION = "ea104dacec62c0de699686887e3f920caeb4f3e3"
BASE_URL = f"https://huggingface.co/Xenova/bge-small-en-v1.5/resolve/{REVISION}"
MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "bge-small-en-v1.5"
FILES = {
    "model_quantized.onnx": (
        "onnx/model_quantized.onnx",
        "6c9c6101a956d62dfb5e7190c538226c0c5bb9cb27b651234b6df063ee7dbfe4",
    ),
    "tokenizer.json": (
        "tokenizer.json",
        "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    ),
}


def matches(path: Path, sha256: str) -> bool:
    return path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == sha256


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name, (remote, sha256) in FILES.items():
        path = MODEL_DIR / name
        if matches(path, sha256):
            print(f"{name}: already here")
            continue
        with urllib.request.urlopen(f"{BASE_URL}/{remote}", timeout=120) as response:  # noqa: S310
            data = response.read()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise SystemExit(f"{name}: SHA-256 does not match the pinned value; nothing was saved")
        path.write_bytes(data)
        print(f"{name}: downloaded, {len(data):,} bytes")


if __name__ == "__main__":
    main()
