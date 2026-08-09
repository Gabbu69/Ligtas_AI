import json
from pathlib import Path

from ligtas_ai.config import Settings
from ligtas_ai.diagnostics import _safe_origin, _verification_diagnostics


def test_safe_origin_never_exposes_external_absolute_paths(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    internal = project_root / "data" / "corpus.json"
    external = tmp_path / "private" / "source.json"

    assert _safe_origin(str(internal), project_root) == "data/corpus.json"
    assert _safe_origin(str(external), project_root) == "external/source.json"
    assert _safe_origin("package fallback", project_root) == "package fallback"


def test_verification_diagnostics_handles_missing_invalid_and_passed_records(
    tmp_path: Path,
) -> None:
    missing = _verification_diagnostics(tmp_path)
    assert missing.status == "not_recorded"

    record = tmp_path / "artifacts" / "verification" / "last-run.json"
    record.parent.mkdir(parents=True)
    record.write_text("not-json", encoding="utf-8")
    assert _verification_diagnostics(tmp_path).status == "invalid"

    record.write_text(
        json.dumps(
            {
                "status": "passed",
                "verified_at_utc": "2026-08-09T01:02:03Z",
                "stage": "complete",
                "tests_passed": 47,
                "checks": {"tests": "passed", "index": "passed"},
            }
        ),
        encoding="utf-8",
    )
    passed = _verification_diagnostics(tmp_path)
    assert passed.status == "passed"
    assert passed.tests_passed == 47
    assert passed.checks == {"tests": "passed", "index": "passed"}


def test_vercel_profile_places_generated_index_in_temporary_storage(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    monkeypatch.delenv("LIGTAS_INDEX_PATH", raising=False)

    settings = Settings.from_env()

    assert settings.runtime_profile == "hosted_demo"
    assert settings.index_path == (tmp_path / "ligtas-ai" / "ligtas.db").resolve()
