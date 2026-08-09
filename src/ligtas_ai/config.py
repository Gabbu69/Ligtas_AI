"""Runtime configuration with conservative, low-resource defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _env_path(name: str, default: Path) -> Path:
    value = os.getenv(name)
    return Path(value).expanduser().resolve() if value else default.resolve()


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class Settings:
    """Application settings.

    Environment variables are intentionally few so the offline demo can be run
    from the supplied command files without a configuration service.
    """

    data_dir: Path
    index_path: Path
    web_dir: Path
    model_dir: Path | None = None
    answerability_model: Path | None = None
    retrieval_mode: str = "hybrid"
    top_k: int = 5
    answer_threshold: float = 0.42
    max_query_chars: int = 500
    strict_research: bool = False
    expected_corpus_version: str | None = None
    runtime_profile: str = "local"

    @classmethod
    def from_env(cls) -> "Settings":
        data_dir = _env_path("LIGTAS_DATA_DIR", PROJECT_ROOT / "data")
        hosted_demo = _env_bool("VERCEL")
        default_index_path = (
            Path(os.getenv("TMPDIR", "/tmp")) / "ligtas-ai" / "ligtas.db"
            if hosted_demo
            else data_dir / "index" / "ligtas.db"
        )
        model_value = os.getenv("LIGTAS_MODEL_DIR")
        default_model_dir = data_dir / "models" / "multilingual-e5-small"
        gate_value = os.getenv("LIGTAS_ANSWERABILITY_MODEL")
        default_gate = PROJECT_ROOT / "research" / "models" / "answerability.json"
        mode = os.getenv("LIGTAS_RETRIEVAL_MODE", "hybrid").strip().lower()
        if mode not in {"bm25", "dense", "hybrid"}:
            mode = "hybrid"
        return cls(
            data_dir=data_dir,
            index_path=_env_path("LIGTAS_INDEX_PATH", default_index_path),
            web_dir=_env_path("LIGTAS_WEB_DIR", PROJECT_ROOT / "web"),
            model_dir=(
                Path(model_value).expanduser().resolve()
                if model_value
                else (default_model_dir.resolve() if default_model_dir.is_dir() else None)
            ),
            answerability_model=(
                Path(gate_value).expanduser().resolve()
                if gate_value
                else default_gate
            ),
            retrieval_mode=mode,
            top_k=max(1, min(20, int(os.getenv("LIGTAS_TOP_K", "5")))),
            answer_threshold=max(
                0.0, min(1.0, float(os.getenv("LIGTAS_ANSWER_THRESHOLD", "0.42")))
            ),
            max_query_chars=max(
                50, min(2000, int(os.getenv("LIGTAS_MAX_QUERY_CHARS", "500")))
            ),
            strict_research=_env_bool("LIGTAS_STRICT_RESEARCH"),
            expected_corpus_version=(
                os.getenv("LIGTAS_EXPECTED_CORPUS_VERSION", "").strip() or None
            ),
            runtime_profile="hosted_demo" if hosted_demo else "local",
        )
