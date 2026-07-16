#!/usr/bin/env python3
"""Validate source provenance metadata and sample-corpus linkage."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "data" / "sources" / "manifest.json"
CORPUS_PATH = ROOT / "data" / "sample_corpus" / "corpus.json"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_SOURCE_FIELDS = {
    "id",
    "title",
    "agency",
    "url",
    "resource_type",
    "published_date",
    "date_note",
    "retrieved_date",
    "hazards",
    "languages",
    "rights_status",
    "rights_note",
    "sha256",
    "checksum_status",
    "included_in_sample",
}


def _is_official_ph_host(hostname: str) -> bool:
    host = hostname.lower().rstrip(".")
    return host == "gov.ph" or host.endswith(".gov.ph")


def validate_manifest_data(manifest: dict[str, Any], corpus: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    sources = manifest.get("sources")
    if not isinstance(sources, list):
        return ["manifest.sources must be a list"]
    if not 25 <= len(sources) <= 50:
        errors.append(f"source count must be 25-50, found {len(sources)}")

    seen_ids: set[str] = set()
    seen_urls: set[str] = set()
    for index, source in enumerate(sources):
        label = source.get("id", f"index {index}") if isinstance(source, dict) else f"index {index}"
        if not isinstance(source, dict):
            errors.append(f"{label}: source must be an object")
            continue
        missing = REQUIRED_SOURCE_FIELDS - source.keys()
        if missing:
            errors.append(f"{label}: missing fields {sorted(missing)}")
            continue
        source_id = source["id"]
        if source_id in seen_ids:
            errors.append(f"{label}: duplicate source id")
        seen_ids.add(source_id)
        if source["url"] in seen_urls:
            errors.append(f"{label}: duplicate source URL")
        seen_urls.add(source["url"])

        parsed = urlparse(source["url"])
        if parsed.scheme != "https" or not parsed.hostname:
            errors.append(f"{label}: URL must be absolute HTTPS")
        elif not _is_official_ph_host(parsed.hostname):
            errors.append(f"{label}: URL host is not an official .gov.ph host: {parsed.hostname}")
        if not isinstance(source["hazards"], list) or not source["hazards"]:
            errors.append(f"{label}: hazards must be a non-empty list")
        if not isinstance(source["languages"], list) or not source["languages"]:
            errors.append(f"{label}: languages must be a non-empty list")
        if not source["rights_status"] or not source["rights_note"]:
            errors.append(f"{label}: rights status and note are required")

        checksum = source["sha256"]
        checksum_status = source["checksum_status"]
        if checksum is not None and not SHA256_RE.fullmatch(checksum):
            errors.append(f"{label}: sha256 must be null or 64 lowercase hex characters")
        if str(checksum_status).startswith("verified") and checksum is None:
            errors.append(f"{label}: verified checksum status requires sha256")
        if checksum is not None and not str(checksum_status).startswith("verified"):
            errors.append(f"{label}: a populated sha256 must have a verified checksum status")

    if corpus is not None:
        corpus_sources = corpus.get("sources", [])
        corpus_chunks = corpus.get("chunks", [])
        corpus_source_ids = {row.get("id") for row in corpus_sources if isinstance(row, dict)}
        chunk_source_ids = {row.get("source_id") for row in corpus_chunks if isinstance(row, dict)}
        if corpus_source_ids != chunk_source_ids:
            errors.append("sample corpus sources must exactly match source_id values used by chunks")
        unknown = corpus_source_ids - seen_ids
        if unknown:
            errors.append(f"sample corpus references unknown manifest sources: {sorted(unknown)}")
        sample_flags = {source["id"] for source in sources if source.get("included_in_sample")}
        if corpus_source_ids != sample_flags:
            missing_flags = corpus_source_ids - sample_flags
            unused_flags = sample_flags - corpus_source_ids
            if missing_flags:
                errors.append(f"corpus sources not flagged included_in_sample: {sorted(missing_flags)}")
            if unused_flags:
                errors.append(f"sources flagged included_in_sample but unused: {sorted(unused_flags)}")
        for chunk in corpus_chunks:
            if chunk.get("text_type") != "researcher_authored_paraphrase":
                errors.append(f"{chunk.get('id')}: fixture text_type must disclose researcher_authored_paraphrase")
            if not chunk.get("section") and not chunk.get("page"):
                errors.append(f"{chunk.get('id')}: a page or section locator is required")
            digest = hashlib_sha256(chunk.get("text", ""))
            if chunk.get("content_sha256") != digest:
                errors.append(f"{chunk.get('id')}: content_sha256 does not match text")
    return errors


def hashlib_sha256(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate_paths(manifest_path: Path = MANIFEST_PATH, corpus_path: Path = CORPUS_PATH) -> list[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    corpus = json.loads(corpus_path.read_text(encoding="utf-8")) if corpus_path.exists() else None
    return validate_manifest_data(manifest, corpus)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--corpus", type=Path, default=CORPUS_PATH)
    args = parser.parse_args()
    errors = validate_paths(args.manifest, args.corpus)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    print(f"Manifest valid: {len(manifest['sources'])} official sources.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

