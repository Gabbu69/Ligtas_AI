from __future__ import annotations

import json
from pathlib import Path

from ligtas_ai.config import Settings
from ligtas_ai.preflight import EXPECTED_SYSTEMS, defense_preflight


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path,
        index_path=tmp_path / "index.db",
        web_dir=Path(__file__).resolve().parents[1] / "web",
        strict_research=True,
        expected_corpus_version="builtin-sample-v1",
    )


def _complete_result() -> dict[str, object]:
    systems = {}
    for system_id in EXPECTED_SYSTEMS:
        systems[system_id] = {
            "status": "evaluated",
            "metrics": {"ndcg_at_5": {"point": 0.8, "low": 0.7, "high": 0.9}},
            "performance": {
                "warm_latency_ms": {"p95": 20.0},
                "peak_ram_mb": 250.0,
                "disk_footprint_bytes": 500_000_000,
            },
        }
    return {
        "split": "test",
        "strict_provenance": True,
        "final_release_checks": True,
        "systems": systems,
    }


def test_preflight_reports_fixture_blockers_without_fabricating_result_failures(
    tmp_path: Path,
) -> None:
    results = tmp_path / "evaluation-test.json"
    results.write_text(json.dumps(_complete_result()), encoding="utf-8")

    errors = defense_preflight(
        _settings(tmp_path),
        results_path=results,
        check_documents=False,
    )

    assert any("research fixture evidence" in error for error in errors)
    assert any("25-50 approved documents" in error for error in errors)
    assert any("ONNX backend" in error for error in errors)
    assert any("final_human_validated" in error for error in errors)
    assert not any("locked-test results are not complete" in error for error in errors)


def test_preflight_rejects_incomplete_or_nonfinal_evaluation(tmp_path: Path) -> None:
    results = tmp_path / "evaluation-test.json"
    results.write_text(
        json.dumps({"split": "dev", "systems": {"bm25": {"status": "evaluated"}}}),
        encoding="utf-8",
    )

    errors = defense_preflight(
        _settings(tmp_path),
        results_path=results,
        check_documents=False,
    )

    assert any("locked test split" in error for error in errors)
    assert any("strict provenance" in error for error in errors)
    assert any("final release checks" in error for error in errors)
    assert any("hybrid_gate locked-test results are not complete" in error for error in errors)
