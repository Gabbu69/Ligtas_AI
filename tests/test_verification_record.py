import json
from pathlib import Path

import pytest

from scripts.record_verification import _test_count, write_record


def test_write_record_tracks_progress_and_completion(tmp_path: Path) -> None:
    record_path = tmp_path / "last-run.json"

    write_record("running", "tests", record_path=record_path)
    running = json.loads(record_path.read_text(encoding="utf-8"))
    assert running["checks"] == {
        "source_register": "passed",
        "benchmark": "passed",
        "tests": "running",
        "index": "pending",
    }

    write_record("passed", "complete", record_path=record_path)
    passed = json.loads(record_path.read_text(encoding="utf-8"))
    assert passed["status"] == "passed"
    assert set(passed["checks"].values()) == {"passed"}


def test_write_record_refuses_unknown_status(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unsupported verification status"):
        write_record("unknown", "tests", record_path=tmp_path / "last-run.json")


def test_test_count_supports_pytest_testsuites_document(tmp_path: Path) -> None:
    report = tmp_path / "pytest.xml"
    report.write_text(
        '<testsuites><testsuite tests="31"/><testsuite tests="17"/></testsuites>',
        encoding="utf-8",
    )

    assert _test_count(report) == 48
