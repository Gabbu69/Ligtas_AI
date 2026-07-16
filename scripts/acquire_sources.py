#!/usr/bin/env python3
"""Safely acquire static official sources and create a checksum-verified copy.

The command is a dry run unless ``--execute`` is supplied. Downloads go to
``data/raw`` (which must remain git-ignored). A source is marked verified only
after a complete, size-bounded download and format check succeeds.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data" / "sources" / "manifest.json"
DEFAULT_RAW_DIR = ROOT / "data" / "raw"
DEFAULT_VERIFIED_MANIFEST = ROOT / "data" / "sources" / "manifest.verified.json"
DEFAULT_REPORT = ROOT / "data" / "sources" / "acquisition-report.json"
ALLOWED_DEFAULT_TYPES = {"pdf"}
SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,79}$")


def _official_host(hostname: str | None) -> bool:
    if not hostname:
        return False
    host = hostname.lower().rstrip(".")
    return host == "gov.ph" or host.endswith(".gov.ph")


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def _suffix(source: dict[str, Any]) -> str:
    if source["resource_type"] == "pdf":
        return ".pdf"
    return ".html"


def _download_one(
    source: dict[str, Any],
    raw_dir: Path,
    max_bytes: int,
    timeout_seconds: float,
) -> dict[str, Any]:
    started = time.perf_counter()
    source_id = source["id"]
    result: dict[str, Any] = {
        "id": source_id,
        "url": source["url"],
        "status": "failed",
        "verified": False,
        "bytes": 0,
        "sha256": None,
        "error": None,
    }
    if not SAFE_ID.fullmatch(source_id):
        result["error"] = "unsafe source id"
        return result
    parsed = urlparse(source["url"])
    if parsed.scheme != "https" or not _official_host(parsed.hostname):
        result["error"] = "source URL is not HTTPS on an official .gov.ph host"
        return result

    raw_dir.mkdir(parents=True, exist_ok=True)
    destination = raw_dir / f"{source_id}{_suffix(source)}"
    temporary = raw_dir / f".{source_id}{_suffix(source)}.part"
    if temporary.exists():
        temporary.unlink()
    request = urllib.request.Request(
        source["url"],
        headers={"User-Agent": "LIGTAS-AI-research-acquisition/1.0 (+source provenance study)"},
    )
    digest = hashlib.sha256()
    byte_count = 0
    prefix = b""
    try:
        context = ssl.create_default_context()
        with urllib.request.urlopen(request, timeout=timeout_seconds, context=context) as response:
            final_url = response.geturl()
            final_host = urlparse(final_url).hostname
            if not _official_host(final_host):
                raise ValueError(f"redirect left official .gov.ph hosts: {final_host}")
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > max_bytes:
                raise ValueError(f"declared size {content_length} exceeds per-file limit {max_bytes}")
            with temporary.open("wb") as handle:
                while True:
                    block = response.read(min(64 * 1024, max_bytes - byte_count + 1))
                    if not block:
                        break
                    if not prefix:
                        prefix = block[:16]
                    byte_count += len(block)
                    if byte_count > max_bytes:
                        raise ValueError(f"download exceeded per-file limit {max_bytes}")
                    digest.update(block)
                    handle.write(block)
        if byte_count == 0:
            raise ValueError("empty response")
        if source["resource_type"] == "pdf" and not prefix.startswith(b"%PDF-"):
            raise ValueError("response does not have a PDF signature")
        os.replace(temporary, destination)
        result.update(
            {
                "status": "verified",
                "verified": True,
                "bytes": byte_count,
                "sha256": digest.hexdigest(),
                "final_url": final_url,
                "local_path": str(destination.relative_to(ROOT)).replace("\\", "/"),
            }
        )
    except (OSError, ValueError, urllib.error.URLError, urllib.error.HTTPError) as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
        result["bytes"] = byte_count
        if temporary.exists():
            temporary.unlink()
    finally:
        result["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 3)
    return result


def acquire(
    manifest: dict[str, Any],
    raw_dir: Path,
    allowed_types: set[str],
    selected_ids: set[str] | None,
    per_file_bytes: int,
    total_bytes: int,
    timeout_seconds: float,
    execute: bool,
) -> tuple[dict[str, Any], dict[str, Any]]:
    verified_manifest = copy.deepcopy(manifest)
    entries: list[dict[str, Any]] = []
    used_total = 0
    for source in verified_manifest["sources"]:
        if source["resource_type"] not in allowed_types:
            continue
        if selected_ids is not None and source["id"] not in selected_ids:
            continue
        if not execute:
            entries.append(
                {
                    "id": source["id"],
                    "url": source["url"],
                    "status": "planned",
                    "verified": False,
                    "bytes": 0,
                    "sha256": None,
                    "error": None,
                }
            )
            continue
        remaining = total_bytes - used_total
        if remaining <= 0:
            entries.append(
                {
                    "id": source["id"],
                    "url": source["url"],
                    "status": "skipped_total_limit",
                    "verified": False,
                    "bytes": 0,
                    "sha256": None,
                    "error": "total download limit reached",
                }
            )
            continue
        result = _download_one(source, raw_dir, min(per_file_bytes, remaining), timeout_seconds)
        entries.append(result)
        # Failed format checks still consumed network bytes and therefore count
        # against the total safety budget.
        used_total += int(result["bytes"])
        if result["verified"]:
            source["sha256"] = result["sha256"]
            source["checksum_status"] = "verified_download_sha256"
            source["verified_retrieved_date"] = time.strftime("%Y-%m-%d")
            source["verified_final_url"] = result.get("final_url")
            source["verified_bytes"] = result["bytes"]
            source["local_path"] = result["local_path"]

    report = {
        "schema_version": "1.0.0",
        "mode": "execute" if execute else "dry_run",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "limits": {
            "per_file_bytes": per_file_bytes,
            "total_bytes": total_bytes,
            "timeout_seconds": timeout_seconds,
            "allowed_resource_types": sorted(allowed_types),
        },
        "summary": {
            "selected": len(entries),
            "verified": sum(bool(entry["verified"]) for entry in entries),
            "failed": sum(entry["status"] == "failed" for entry in entries),
            "downloaded_bytes": used_total,
        },
        "entries": entries,
        "integrity_note": "Only entries with verified=true completed all checks. Failures and planned entries have no verified checksum.",
    }
    return verified_manifest, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--verified-manifest", type=Path, default=DEFAULT_VERIFIED_MANIFEST)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--types", default="pdf", help="Comma-separated resource types; default: pdf")
    parser.add_argument("--ids", help="Optional comma-separated source ids")
    parser.add_argument("--max-file-mib", type=float, default=20.0)
    parser.add_argument("--max-total-mib", type=float, default=120.0)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--execute", action="store_true", help="Perform downloads; otherwise only print the plan")
    args = parser.parse_args()

    if args.max_file_mib <= 0 or args.max_total_mib <= 0 or args.timeout <= 0:
        parser.error("size limits and timeout must be positive")
    allowed_types = {value.strip() for value in args.types.split(",") if value.strip()}
    if not allowed_types:
        parser.error("at least one resource type is required")
    selected_ids = {value.strip() for value in args.ids.split(",") if value.strip()} if args.ids else None
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    known_ids = {source["id"] for source in manifest["sources"]}
    if selected_ids and not selected_ids <= known_ids:
        parser.error(f"unknown source ids: {sorted(selected_ids - known_ids)}")

    verified, report = acquire(
        manifest,
        args.raw_dir,
        allowed_types,
        selected_ids,
        int(args.max_file_mib * 1024 * 1024),
        int(args.max_total_mib * 1024 * 1024),
        args.timeout,
        args.execute,
    )
    if args.execute:
        _write_json(args.verified_manifest, verified)
        _write_json(args.report, report)
        print(f"Verified {report['summary']['verified']} of {report['summary']['selected']} selected sources.")
        print(f"Report: {args.report}")
        print(f"Verified manifest copy: {args.verified_manifest}")
        return 0 if report["summary"]["failed"] == 0 else 2

    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("Dry run only. Re-run with --execute to download and write verification outputs.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
