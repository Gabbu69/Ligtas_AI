"""Profile LIGTAS-AI on the machine that will be used for the defense.

The report contains aggregate timings and hardware/resource facts only.  It
does not write question text or collect user, network, or location data.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import platform
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from ligtas_ai.benchmark import peak_ram_mb
from ligtas_ai.config import PROJECT_ROOT, Settings
from ligtas_ai.models import QueryRequest
from ligtas_ai.service import LigtasService


SAMPLE_QUESTIONS = (
    ("What should I prepare before a flood?", "en"),
    ("Ano ang gagawin habang lumilindol?", "fil"),
    ("Ano ang dapat nasa family emergency kit?", "taglish"),
    ("What are natural warning signs of a tsunami?", "en"),
    ("May bagyo ba bukas sa lugar ko?", "fil"),
    ("Which evacuation road is safest right now?", "en"),
)


class MemoryStatus(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_ulong),
        ("memory_load", ctypes.c_ulong),
        ("total_physical", ctypes.c_ulonglong),
        ("available_physical", ctypes.c_ulonglong),
        ("total_page_file", ctypes.c_ulonglong),
        ("available_page_file", ctypes.c_ulonglong),
        ("total_virtual", ctypes.c_ulonglong),
        ("available_virtual", ctypes.c_ulonglong),
        ("available_extended_virtual", ctypes.c_ulonglong),
    ]


def total_ram_mb() -> float | None:
    if os.name != "nt":
        return None
    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):  # type: ignore[attr-defined]
        return None
    return round(status.total_physical / (1024 * 1024), 1)


def directory_size(path: Path, *, excluded: set[str] | None = None) -> int:
    if not path.exists():
        return 0
    excluded = excluded or set()
    total = 0
    for root, directories, files in os.walk(path):
        directories[:] = [name for name in directories if name not in excluded]
        for name in files:
            try:
                total += (Path(root) / name).stat().st_size
            except OSError:
                continue
    return total


def percentile(values: list[float], proportion: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = max(0, math.ceil(proportion * len(ordered)) - 1)
    return round(ordered[index], 3)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Measure offline startup and query resource use.")
    parser.add_argument("--runs", type=int, default=5, help="Question-set repetitions (default: 5)")
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "research" / "results" / "runtime_profile.json",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = Settings.from_env()
    started = time.perf_counter()
    service = LigtasService(settings)
    initialization_ms = round((time.perf_counter() - started) * 1000, 3)

    latencies: list[float] = []
    statuses: dict[str, int] = {"answered": 0, "abstained": 0, "safety_redirect": 0}
    try:
        for _ in range(max(1, args.runs)):
            for question, language in SAMPLE_QUESTIONS:
                response = service.query(QueryRequest(question=question, language=language))  # type: ignore[arg-type]
                latencies.append(response.latency_ms)
                statuses[response.status] += 1
        health = service.health().model_dump()
    finally:
        service.close()

    project_bytes = directory_size(
        PROJECT_ROOT,
        excluded={".git", ".venv", "artifacts", "__pycache__", "models", "raw"},
    )
    model_bytes = directory_size(settings.model_dir) if settings.model_dir else 0
    venv_bytes = directory_size(PROJECT_ROOT / ".venv")
    disk = shutil.disk_usage(PROJECT_ROOT)
    report = {
        "schema_version": "1.0.0",
        "measured_at_utc": datetime.now(timezone.utc).isoformat(),
        "privacy": "Aggregate measurements only; no question text was written.",
        "hardware": {
            "platform": platform.platform(),
            "processor": platform.processor() or os.getenv("PROCESSOR_IDENTIFIER", "unknown"),
            "logical_processors": os.cpu_count(),
            "total_ram_mb": total_ram_mb(),
            "python": sys.version.split()[0],
        },
        "configuration": health,
        "measurements": {
            "service_initialization_ms": initialization_ms,
            "query_count": len(latencies),
            "warm_latency_median_ms": percentile(latencies, 0.50),
            "warm_latency_p95_ms": percentile(latencies, 0.95),
            "warm_latency_max_ms": round(max(latencies), 3),
            "peak_process_ram_mb": peak_ram_mb(),
            "project_bytes_excluding_git_and_artifacts": project_bytes,
            "model_bytes": model_bytes,
            "venv_bytes": venv_bytes,
            "drive_free_bytes": disk.free,
            "status_counts": statuses,
        },
        "acceptance_targets": {
            "service_initialization_le_45_seconds": initialization_ms <= 45_000,
            "warm_p95_le_5_seconds": percentile(latencies, 0.95) <= 5_000,
            "peak_ram_le_1_2_gib": peak_ram_mb() <= 1.2 * 1024,
            "installed_project_model_le_1_5_gib": (venv_bytes + project_bytes + model_bytes)
            <= 1.5 * 1024**3,
        },
        "measurement_notes": [
            "Service initialization measures Python-side corpus, index, and retriever startup after imports.",
            "Warm latency includes answered, abstained, and safety-routed fixed fixture queries.",
            "Peak RAM is the process peak working set; operating-system and browser memory are excluded.",
            "The active dense backend is recorded in configuration and must be checked before interpreting results.",
        ],
    }
    output = args.output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Report written to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
