"""Read-only diagnostics for the lightweight local Command Center."""

from __future__ import annotations

import json
import platform
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from . import __version__
from .config import PROJECT_ROOT, Settings
from .models import (
    CommandCenterResponse,
    CorpusDiagnosticsResponse,
    GateDiagnosticsResponse,
    HealthResponse,
    IndexDiagnosticsResponse,
    RetrievalDiagnosticsResponse,
    RuntimeDiagnosticsResponse,
    VerificationDiagnosticsResponse,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _utc_timestamp(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


def _safe_origin(origin: str, project_root: Path) -> str:
    candidate = Path(origin)
    if not candidate.is_absolute():
        return origin
    try:
        return candidate.resolve().relative_to(project_root.resolve()).as_posix()
    except (OSError, ValueError):
        return f"external/{candidate.name}"


def _fts5_available() -> bool:
    try:
        with sqlite3.connect(":memory:") as connection:
            connection.execute("CREATE VIRTUAL TABLE command_center_fts USING fts5(value)")
        return True
    except sqlite3.Error:
        return False


def _index_diagnostics(path: Path, health: HealthResponse) -> IndexDiagnosticsResponse:
    fts5_available = _fts5_available()
    if not path.is_file():
        return IndexDiagnosticsResponse(
            status="missing",
            compatible=False,
            indexed_passages=0,
            size_bytes=0,
            fts5_available=fts5_available,
        )

    try:
        uri = f"{path.resolve().as_uri()}?mode=ro"
        with sqlite3.connect(uri, uri=True) as connection:
            version_row = connection.execute(
                "SELECT value FROM metadata WHERE key='corpus_version'"
            ).fetchone()
            indexed_passages = int(connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
            fts_passages = int(connection.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0])
        compatible = bool(
            version_row
            and version_row[0] == health.corpus_version
            and indexed_passages == health.chunk_count
            and fts_passages == health.chunk_count
        )
        stat = path.stat()
        return IndexDiagnosticsResponse(
            status="ready" if compatible else "incompatible",
            compatible=compatible,
            indexed_passages=indexed_passages,
            size_bytes=stat.st_size,
            modified_at_utc=_utc_timestamp(stat.st_mtime),
            fts5_available=fts5_available,
        )
    except (OSError, sqlite3.Error, TypeError, ValueError):
        return IndexDiagnosticsResponse(
            status="unreadable",
            compatible=False,
            indexed_passages=0,
            size_bytes=0,
            fts5_available=fts5_available,
        )


def _verification_diagnostics(project_root: Path) -> VerificationDiagnosticsResponse:
    path = project_root / "artifacts" / "verification" / "last-run.json"
    if not path.is_file():
        return VerificationDiagnosticsResponse(
            status="not_recorded",
            message="No completed verify.cmd run has been recorded in this checkout.",
        )
    try:
        if path.stat().st_size > 64 * 1024:
            raise ValueError("verification record is unexpectedly large")
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("verification record must be an object")
        status = payload.get("status")
        if status not in {"passed", "failed", "running"}:
            raise ValueError("verification status is invalid")
        checks = payload.get("checks")
        checks = checks if isinstance(checks, dict) else {}
        tests_passed = payload.get("tests_passed")
        return VerificationDiagnosticsResponse(
            status=status,
            verified_at_utc=(
                payload.get("verified_at_utc")
                if isinstance(payload.get("verified_at_utc"), str)
                else None
            ),
            stage=payload.get("stage") if isinstance(payload.get("stage"), str) else None,
            tests_passed=(
                tests_passed
                if isinstance(tests_passed, int) and not isinstance(tests_passed, bool)
                else None
            ),
            checks={str(key): str(value) for key, value in checks.items()},
            message=(
                "The recorded verification suite passed."
                if status == "passed"
                else "The most recent verification did not complete successfully."
            ),
        )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return VerificationDiagnosticsResponse(
            status="invalid",
            message="The verification record exists but could not be validated.",
        )


def collect_command_center(
    settings: Settings,
    health: HealthResponse,
    hazard_tags: Iterable[str],
    *,
    project_root: Path = PROJECT_ROOT,
) -> CommandCenterResponse:
    """Collect bounded diagnostics only when the page or API is requested."""

    operating_mode = (
        "demo"
        if health.evidence_status == "research_fixture"
        else "strict_research" if health.strict_research else "standard_offline"
    )
    index = _index_diagnostics(settings.index_path, health)
    try:
        available_disk_bytes = shutil.disk_usage(settings.index_path.parent).free
    except OSError:
        available_disk_bytes = 0
    backup_root = project_root / "backups"
    try:
        backup_count = sum(1 for item in backup_root.iterdir() if item.is_dir())
    except OSError:
        backup_count = 0

    normalized_hazards = sorted(
        {value.strip().lower() for value in hazard_tags if value and value.strip()}
    )
    dense_active = health.dense_backend == "multilingual-e5-small-onnx"
    return CommandCenterResponse(
        generated_at_utc=_utc_now(),
        readiness=health.status,
        operating_mode=operating_mode,
        backup_count=backup_count,
        corpus=CorpusDiagnosticsResponse(
            version=health.corpus_version,
            origin=_safe_origin(health.corpus_origin, project_root),
            date=health.corpus_date,
            source_count=health.source_count,
            passage_count=health.chunk_count,
            hazard_coverage=normalized_hazards,
            evidence_status=health.evidence_status,
        ),
        index=index,
        retrieval=RetrievalDiagnosticsResponse(
            mode=health.retrieval_mode,
            top_k=settings.top_k,
            dense_backend=health.dense_backend,
            dense_status="active" if dense_active else "deterministic_fallback",
            model_sha256=health.dense_model_sha256,
        ),
        gate=GateDiagnosticsResponse(
            version=health.gate_version,
            status=health.gate_status,
            compatible=health.gate_compatible,
            threshold=health.answer_threshold,
            strict_research=health.strict_research,
        ),
        runtime=RuntimeDiagnosticsResponse(
            application_version=__version__,
            runtime_profile=health.runtime_profile,
            python_version=platform.python_version(),
            sqlite_version=sqlite3.sqlite_version,
            available_disk_bytes=available_disk_bytes,
        ),
        verification=_verification_diagnostics(project_root),
    )
