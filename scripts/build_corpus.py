#!/usr/bin/env python3
"""Build a page/heading-aware exact-source corpus from verified local files."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from ligtas_ai.config import PROJECT_ROOT
from ligtas_ai.corpus import _read_local_document, _source_from_record


DEFAULT_MANIFEST = PROJECT_ROOT / "data" / "sources" / "manifest.verified.json"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "processed" / "corpus.json"
PIPELINE_VERSION = "page-heading-sentence-chunk-120-220-v1"
REQUIRED_HAZARDS = {
    "typhoon",
    "flood",
    "earthquake",
    "tsunami",
    "volcano",
    "landslide",
    "general_preparedness",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve_local_path(value: str, manifest_path: Path) -> Path:
    candidates = (
        (manifest_path.parent / value).resolve(),
        (PROJECT_ROOT / value).resolve(),
    )
    raw_root = (PROJECT_ROOT / "data" / "raw").resolve()
    for candidate in candidates:
        try:
            candidate.relative_to(raw_root)
        except ValueError:
            continue
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"verified local_path is missing or outside data/raw: {value}")


def build(manifest_path: Path, *, final: bool = False) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    documents: list[dict[str, Any]] = []
    chunks: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    included_records: list[dict[str, Any]] = []
    for record in manifest.get("sources", []):
        if not str(record.get("checksum_status", "")).startswith("verified"):
            continue
        local_name = record.get("local_path")
        if not local_name:
            skipped.append({"id": str(record.get("id")), "reason": "verified source has no local_path"})
            continue
        try:
            local_path = resolve_local_path(str(local_name), manifest_path)
        except FileNotFoundError as exc:
            skipped.append({"id": str(record.get("id")), "reason": str(exc)})
            continue
        actual_hash = sha256_file(local_path)
        if actual_hash != record.get("sha256"):
            skipped.append({"id": str(record.get("id")), "reason": "SHA-256 mismatch"})
            continue
        source = _source_from_record(record)
        extracted = _read_local_document(local_path, source)
        if not extracted:
            skipped.append({"id": source.id, "reason": "no extractable text or parser unavailable"})
            continue
        source.checksum = actual_hash
        source.checksum_status = str(record["checksum_status"])
        included_records.append(record)
        documents.append(
            {
                "id": source.id,
                "agency": source.agency,
                "title": source.title,
                "url": source.url,
                "published_date": source.published_date,
                "accessed_date": source.accessed_date,
                "license": source.license,
                "checksum": source.checksum,
                "checksum_status": source.checksum_status,
                "hazard_tags": list(source.hazard_tags),
            }
        )
        chunks.extend(
            {
                "id": chunk.id,
                "document_id": chunk.document_id,
                "page": chunk.page,
                "section": chunk.section,
                "text": chunk.text,
                "hazard_tags": list(chunk.hazard_tags),
                "text_type": "source_extract",
            }
            for chunk in extracted
        )
    fingerprint_payload = {
        "pipeline_version": PIPELINE_VERSION,
        "documents": sorted(documents, key=lambda row: row["id"]),
        "chunks": sorted(chunks, key=lambda row: row["id"]),
    }
    corpus_fingerprint = hashlib.sha256(
        json.dumps(
            fingerprint_payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    final_validation_errors: list[str] = []
    hazards: set[str] = set()
    for record in included_records:
        for value in record.get("hazards", []):
            hazard = str(value).strip().lower()
            if not hazard:
                continue
            if hazard.startswith("volcan"):
                hazard = "volcano"
            elif hazard in {"general", "preparedness", "all_hazards"}:
                hazard = "general_preparedness"
            hazards.add(hazard)
    if final:
        if not 25 <= len(documents) <= 50:
            final_validation_errors.append(
                f"final corpus requires 25-50 verified documents; found {len(documents)}"
            )
        missing_hazards = sorted(REQUIRED_HAZARDS - hazards)
        if missing_hazards:
            final_validation_errors.append(
                "final corpus is missing hazard coverage: " + ", ".join(missing_hazards)
            )
        unapproved = sorted(
            str(record.get("id", "unknown"))
            for record in included_records
            if record.get("research_inclusion_status") != "approved"
        )
        if unapproved:
            final_validation_errors.append(
                "final corpus contains sources without research_inclusion_status=approved: "
                + ", ".join(unapproved[:10])
            )
    return {
        "schema_version": "1.0.0",
        "pipeline_version": PIPELINE_VERSION,
        "corpus_fingerprint": corpus_fingerprint,
        "corpus_version": f"verified-{corpus_fingerprint[:16]}",
        "evidence_status": "source_extracts",
        "source_manifest": str(manifest_path),
        "documents": documents,
        "chunks": chunks,
        "build_summary": {
            "verified_documents": len(documents),
            "chunks": len(chunks),
            "hazards": sorted(hazards),
            "skipped": skipped,
            "final_validation_requested": final,
            "final_validation_errors": final_validation_errors,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--final",
        action="store_true",
        help="Require 25-50 approved sources and coverage of every registered hazard",
    )
    args = parser.parse_args()
    corpus = build(args.manifest.resolve(), final=args.final)
    if not corpus["documents"] or not corpus["chunks"]:
        print(json.dumps(corpus["build_summary"], ensure_ascii=False, indent=2))
        print("ERROR: no verified extractable sources; processed corpus was not written")
        return 2
    if corpus["build_summary"]["final_validation_errors"]:
        print(json.dumps(corpus["build_summary"], ensure_ascii=False, indent=2))
        print("ERROR: final corpus validation failed; processed corpus was not written")
        return 2
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(corpus, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(corpus["build_summary"], ensure_ascii=False, indent=2))
    print(f"Corpus written to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
