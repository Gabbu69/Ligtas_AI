"""Reproducible benchmark prediction export used by the research evaluator."""

from __future__ import annotations

import ctypes
import json
import os
import sys
from pathlib import Path
from typing import Any, Iterable

from .models import QueryRequest
from .service import LigtasService


SUPPORTED_MODES = ("bm25", "dense", "hybrid", "hybrid+gate")


def _records(path: Path) -> Iterable[dict[str, Any]]:
    for line_number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        if not line.strip():
            continue
        value = json.loads(line)
        if not isinstance(value, dict):
            raise ValueError(f"Benchmark line {line_number} is not an object")
        yield value


def peak_ram_mb() -> float:
    """Return process peak working set without adding psutil as a dependency."""

    if os.name == "nt":
        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        handle = ctypes.windll.kernel32.GetCurrentProcess()  # type: ignore[attr-defined]
        success = ctypes.windll.psapi.GetProcessMemoryInfo(  # type: ignore[attr-defined]
            handle, ctypes.byref(counters), counters.cb
        )
        if success:
            return round(counters.PeakWorkingSetSize / (1024 * 1024), 3)
    try:
        import resource

        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        divisor = 1024 if sys.platform != "darwin" else 1024 * 1024
        return round(value / divisor, 3)
    except (ImportError, OSError):
        return 0.0


def export_predictions(
    service: LigtasService,
    benchmark_path: Path,
    output_path: Path,
    *,
    modes: tuple[str, ...] = SUPPORTED_MODES,
    split: str | None = None,
) -> int:
    """Write one prediction row per benchmark record and retrieval mode."""

    invalid = set(modes) - set(SUPPORTED_MODES)
    if invalid:
        raise ValueError(f"Unsupported modes: {', '.join(sorted(invalid))}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    dense_cache = service.settings.index_path.with_name(
        f"{service.settings.index_path.stem}-dense.bin"
    )
    index_paths = (
        service.settings.index_path,
        dense_cache,
        dense_cache.with_suffix(dense_cache.suffix + ".json"),
    )
    index_size = sum(path.stat().st_size for path in index_paths if path.exists())
    with output_path.open("w", encoding="utf-8", newline="\n") as stream:
        for ordinal, record in enumerate(_records(benchmark_path), start=1):
            if split and split != "all" and record.get("split") != split:
                continue
            record_id = str(record.get("record_id", record.get("id", f"record-{ordinal:04d}")))
            question = str(record.get("question", record.get("query", ""))).strip()
            language = str(record.get("language", record.get("language_variant", "auto"))).lower()
            if language not in {"auto", "en", "fil", "taglish"}:
                language = "auto"
            if not question:
                raise ValueError(f"Benchmark record {record_id} has no question")
            request = QueryRequest(question=question, language=language)  # type: ignore[arg-type]
            for mode in modes:
                trace = service.query_with_trace(
                    request,
                    mode=mode,
                    apply_gate=(mode == "hybrid+gate"),
                )
                response = trace.response
                clean_question = str(record.get("clean_question") or "").strip()
                clean_trace = None
                if clean_question and clean_question != question:
                    clean_trace = service.query_with_trace(
                        QueryRequest(question=clean_question, language=language),  # type: ignore[arg-type]
                        mode=mode,
                        apply_gate=(mode == "hybrid+gate"),
                    )
                row = {
                    "system": mode.replace("+", "_"),
                    "record_id": record_id,
                    "retrieval_mode": mode,
                    "ranked_evidence_ids": trace.ranked_evidence_ids,
                    "status": response.status,
                    "citations": [citation.model_dump() for citation in response.citations],
                    "latency_ms": response.latency_ms,
                    "phase": "first_query" if count == 0 else "warm",
                    "peak_ram_mb": peak_ram_mb(),
                    "index_size_bytes": index_size,
                    "corpus_version": service.corpus.version,
                    "dense_backend": service.retriever.dense_backend,
                    "dense_model_sha256": service.retriever.dense_model_sha256,
                    "gate_version": service.gate.model_version,
                    "answer_threshold": service.gate.threshold,
                }
                if clean_trace is not None:
                    row.update(
                        {
                            "clean_ranked_evidence_ids": clean_trace.ranked_evidence_ids,
                            "clean_status": clean_trace.response.status,
                            "clean_citations": [
                                citation.model_dump()
                                for citation in clean_trace.response.citations
                            ],
                            "clean_latency_ms": clean_trace.response.latency_ms,
                        }
                    )
                stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                count += 1
    return count
