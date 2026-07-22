"""Defense-readiness checks that never turn preliminary artifacts into results."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from .config import PROJECT_ROOT, Settings
from .service import LigtasService


EXPECTED_SYSTEMS = ("bm25", "dense", "hybrid", "hybrid_gate")
PLACEHOLDER_FILES = (
    PROJECT_ROOT / "academic" / "thesis.md",
    PROJECT_ROOT / "academic" / "dataset_card.md",
    PROJECT_ROOT / "academic" / "manuals" / "user_manual.md",
)
PLACEHOLDER_MARKERS = (
    "[COLLEGE / DEPARTMENT]",
    "[DEGREE PROGRAM]",
    "[DEGREE]",
    "[RESEARCHER NAME]",
    "[RESEARCHER NAME AND INSTITUTIONAL CONTACT]",
    "[ADVISER NAME AND CREDENTIALS]",
    "[ADVISER NAME AND CONTACT]",
    "[INSTITUTIONAL CONTACT]",
)


def _load_results(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not path.is_file():
        return None, f"locked evaluation report is missing: {path}"
    try:
        if path.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("report exceeds the 10 MB safety limit")
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        return None, f"locked evaluation report is invalid: {type(exc).__name__}"
    if not isinstance(value, dict):
        return None, "locked evaluation report must be a JSON object"
    return value, None


def _result_errors(path: Path) -> list[str]:
    report, error = _load_results(path)
    if error:
        return [error]
    assert report is not None
    errors: list[str] = []
    if report.get("split") != "test":
        errors.append("evaluation report is not identified as the locked test split")
    if report.get("strict_provenance") is not True:
        errors.append("evaluation report does not confirm strict provenance")
    if report.get("final_release_checks") is not True:
        errors.append("evaluation report has not passed final release checks")

    systems = report.get("systems")
    systems = systems if isinstance(systems, dict) else {}
    for system_id in EXPECTED_SYSTEMS:
        system = systems.get(system_id)
        if not isinstance(system, dict) or system.get("status") != "evaluated":
            errors.append(f"{system_id} locked-test results are not complete")
            continue
        if not isinstance(system.get("metrics"), dict) or not system["metrics"]:
            errors.append(f"{system_id} has no stored evaluation metrics")
        performance = system.get("performance")
        if not isinstance(performance, dict):
            errors.append(f"{system_id} has no stored resource measurements")
            continue
        warm = performance.get("warm_latency_ms")
        required = {
            "warm p95 latency": warm.get("p95") if isinstance(warm, dict) else None,
            "peak RAM": performance.get("peak_ram_mb"),
            "disk footprint": performance.get("disk_footprint_bytes"),
        }
        for label, value in required.items():
            if not isinstance(value, (int, float)):
                errors.append(f"{system_id} is missing measured {label}")
    return errors


def _placeholder_errors() -> list[str]:
    errors: list[str] = []
    for path in PLACEHOLDER_FILES:
        if not path.is_file():
            errors.append(f"required defense document is missing: {path.name}")
            continue
        text = path.read_text(encoding="utf-8-sig")
        found = [marker for marker in PLACEHOLDER_MARKERS if marker in text]
        if found:
            relative = path.relative_to(PROJECT_ROOT)
            errors.append(f"{relative} still contains identity or institution placeholders")
    return errors


def defense_preflight(
    settings: Settings,
    *,
    results_path: Path | None = None,
    check_documents: bool = True,
) -> list[str]:
    """Return every known blocker without opening or modifying the locked dataset."""

    errors: list[str] = []
    if not settings.strict_research:
        errors.append("LIGTAS_STRICT_RESEARCH must be enabled")
    if not settings.expected_corpus_version:
        errors.append("LIGTAS_EXPECTED_CORPUS_VERSION must be set")

    diagnostic_settings = replace(settings, strict_research=False)
    try:
        service = LigtasService(diagnostic_settings)
    except (OSError, RuntimeError, ValueError) as exc:
        return [*errors, f"application context could not be loaded: {exc}"]
    try:
        health = service.health()
    finally:
        service.close()

    if health.evidence_status != "source_extracts":
        errors.append("research fixture evidence is active; exact source extracts are required")
    if not 25 <= health.source_count <= 50:
        errors.append(f"final corpus requires 25-50 approved documents; found {health.source_count}")
    if settings.expected_corpus_version and health.corpus_version != settings.expected_corpus_version:
        errors.append("active corpus version does not match LIGTAS_EXPECTED_CORPUS_VERSION")
    if health.dense_backend != "multilingual-e5-small-onnx":
        errors.append("the pinned multilingual-e5-small ONNX backend is not active")
    if len(health.dense_model_sha256) != 64:
        errors.append("the dense model does not expose a valid SHA-256")
    if not health.gate_compatible:
        errors.append("the answerability gate is incompatible with the active retrieval context")
    if health.gate_status != "final_human_validated":
        errors.append("the answerability gate is not final_human_validated")

    result_file = results_path or PROJECT_ROOT / "research" / "results" / "evaluation-test.json"
    errors.extend(_result_errors(result_file.resolve()))
    if check_documents:
        errors.extend(_placeholder_errors())
    return list(dict.fromkeys(errors))
