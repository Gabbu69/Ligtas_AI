"""Download the pinned quantized multilingual E5 model with SHA-256 checks.

The base LIGTAS-AI installation does not need this download.  It is only used
for the dense and hybrid experimental configurations.  Files are fetched from
one immutable Hugging Face revision and written atomically so an interrupted
download cannot be mistaken for a valid model.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path


REPOSITORY = "Xenova/multilingual-e5-small"
REVISION = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"


@dataclass(frozen=True, slots=True)
class ModelFile:
    remote_path: str
    local_name: str
    size: int
    sha256: str


FILES = (
    ModelFile(
        "onnx/model_int8.onnx",
        "model_int8.onnx",
        118_054_593,
        "4d24e2bc01a447951524466ef533e52944bf48509e6552810bcee1a2711cb02c",
    ),
    ModelFile(
        "tokenizer.json",
        "tokenizer.json",
        17_082_730,
        "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    ),
    ModelFile(
        "config.json",
        "config.json",
        658,
        "cb99455288675345e1a4f411438d5d0adbba5fbd3a67ea4fb03c015433b996c1",
    ),
    ModelFile(
        "special_tokens_map.json",
        "special_tokens_map.json",
        167,
        "d05497f1da52c5e09554c0cd874037a083e1dc1b9cfd48034d1c717f1afc07a7",
    ),
    ModelFile(
        "tokenizer_config.json",
        "tokenizer_config.json",
        443,
        "a1d6bc8734a6f635dc158508bef000f8e2e5a759c7d92f984b2c86e5ff53425b",
    ),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def is_valid(path: Path, expected: ModelFile) -> bool:
    return (
        path.is_file()
        and path.stat().st_size == expected.size
        and sha256_file(path) == expected.sha256
    )


def download(destination: Path, expected: ModelFile) -> None:
    target = destination / expected.local_name
    if is_valid(target, expected):
        print(f"verified  {expected.local_name}")
        return

    partial = target.with_suffix(target.suffix + ".part")
    partial.unlink(missing_ok=True)
    url = (
        f"https://huggingface.co/{REPOSITORY}/resolve/"
        f"{REVISION}/{expected.remote_path}?download=true"
    )
    print(f"download  {expected.local_name} ({expected.size / 1_000_000:.1f} MB)")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "LIGTAS-AI/0.1 model-installer"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as handle:
            while block := response.read(1024 * 1024):
                handle.write(block)
    except Exception:
        partial.unlink(missing_ok=True)
        raise

    if not is_valid(partial, expected):
        actual_size = partial.stat().st_size if partial.exists() else 0
        actual_hash = sha256_file(partial) if partial.exists() else "missing"
        partial.unlink(missing_ok=True)
        raise RuntimeError(
            f"Integrity check failed for {expected.local_name}: "
            f"size={actual_size}, sha256={actual_hash}"
        )
    os.replace(partial, target)
    print(f"verified  {expected.local_name}")


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Download the pinned CPU-only multilingual E5 ONNX files."
    )
    parser.add_argument(
        "--destination",
        type=Path,
        default=project_root / "data" / "models" / "multilingual-e5-small",
        help="Model directory (default: data/models/multilingual-e5-small)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    destination = args.destination.expanduser().resolve()
    destination.mkdir(parents=True, exist_ok=True)
    try:
        for expected in FILES:
            download(destination, expected)
    except (OSError, RuntimeError, urllib.error.URLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Model ready at {destination}")
    print(f"Set LIGTAS_MODEL_DIR={destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
