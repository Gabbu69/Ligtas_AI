"""Write the small verification snapshot displayed by the Command Center."""

from __future__ import annotations

import argparse
import json
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RECORD_PATH = PROJECT_ROOT / "artifacts" / "verification" / "last-run.json"
JUNIT_PATH = PROJECT_ROOT / "qa" / "pytest-junit.xml"
CHECK_NAMES = ("source_register", "benchmark", "tests", "index")


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _test_count(path: Path) -> int | None:
    try:
        root = ET.parse(path).getroot()
        if "tests" in root.attrib:
            return int(root.attrib["tests"])
        counts = [int(suite.attrib["tests"]) for suite in root.findall("testsuite")]
        return sum(counts) if counts else None
    except (OSError, ET.ParseError, TypeError, ValueError):
        return None


def write_record(status: str, stage: str, *, record_path: Path = RECORD_PATH) -> None:
    if status not in {"running", "passed", "failed"}:
        raise ValueError("unsupported verification status")
    checks = {name: "pending" for name in CHECK_NAMES}
    if stage in CHECK_NAMES:
        stage_index = CHECK_NAMES.index(stage)
        for name in CHECK_NAMES[:stage_index]:
            checks[name] = "passed"
        checks[stage] = "failed" if status == "failed" else "running"
    elif status == "passed" and stage == "complete":
        checks = {name: "passed" for name in CHECK_NAMES}

    payload = {
        "status": status,
        "verified_at_utc": _utc_now(),
        "stage": stage,
        "tests_passed": _test_count(JUNIT_PATH) if status == "passed" else None,
        "checks": checks,
    }
    record_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = record_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, record_path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("status", choices=("running", "passed", "failed"))
    parser.add_argument("stage")
    args = parser.parse_args()
    write_record(args.status, args.stage)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
