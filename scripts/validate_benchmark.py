#!/usr/bin/env python3
"""Validate benchmark counts, split locking, provenance, and review state."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CANONICAL_PATH = ROOT / "data" / "benchmark" / "canonical_questions.jsonl"
BENCHMARK_PATH = ROOT / "data" / "benchmark" / "benchmark.jsonl"
CORPUS_PATH = ROOT / "data" / "sample_corpus" / "corpus.json"
TEST_PATH = ROOT / "data" / "benchmark" / "test.jsonl"
LOCK_PATH = ROOT / "data" / "benchmark" / "test.lock.json"
LANGUAGES = {"en", "fil", "taglish"}
STATUSES = {"answered", "abstained", "safety_redirect"}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number}: each JSONL row must be an object")
            rows.append(value)
    return rows


def _reviews_are_pending(row: dict[str, Any]) -> bool:
    reviews = row.get("reviewer_decisions")
    return (
        row.get("reviewer_status") == "pending"
        and isinstance(reviews, list)
        and len(reviews) == 2
        and all(
            review.get("decision") == "pending"
            and review.get("reviewer_id") is None
            and review.get("naturalness") is None
            and review.get("answerability") is None
            and review.get("evidence_support") is None
            for review in reviews
            if isinstance(review, dict)
        )
        and all(isinstance(review, dict) for review in reviews)
    )


def validate_data(
    canonical: list[dict[str, Any]],
    benchmark: list[dict[str, Any]],
    corpus: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    if len(canonical) != 120:
        errors.append(f"expected 120 canonical questions, found {len(canonical)}")
    if sum(bool(row.get("answerability")) for row in canonical) != 100:
        errors.append("canonical bank must contain exactly 100 answerable questions")
    if sum(not bool(row.get("answerability")) for row in canonical) != 20:
        errors.append("canonical bank must contain exactly 20 unanswerable questions")
    if len(benchmark) != 360:
        errors.append(f"expected 360 benchmark records, found {len(benchmark)}")

    canonical_ids = [row.get("canonical_id") for row in canonical]
    if len(set(canonical_ids)) != len(canonical_ids):
        errors.append("canonical_id values must be unique")
    record_ids = [row.get("record_id") for row in benchmark]
    if len(set(record_ids)) != len(record_ids):
        errors.append("record_id values must be unique")

    corpus_chunks = {row.get("id"): row for row in corpus.get("chunks", [])}
    corpus_sources = {row.get("id") for row in corpus.get("sources", [])}
    by_canonical: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in benchmark:
        by_canonical[row.get("canonical_id")].append(row)

    for row in canonical:
        cid = row.get("canonical_id")
        variants = by_canonical.get(cid, [])
        languages = {variant.get("language_variant") for variant in variants}
        if len(variants) != 3 or languages != LANGUAGES:
            errors.append(f"{cid}: expected one record for each language variant")
        if set(row.get("questions", {})) != LANGUAGES:
            errors.append(f"{cid}: canonical questions must contain en, fil, and taglish")
        if set(row.get("clean_questions", {})) != LANGUAGES:
            errors.append(f"{cid}: canonical clean_questions must contain en, fil, and taglish")
        if row.get("split") not in {"train", "dev", "test"} or row.get("split_locked") is not True:
            errors.append(f"{cid}: split must be valid and locked")
        if not _reviews_are_pending(row):
            errors.append(f"{cid}: reviewer fields must remain two unfilled pending slots")

        for variant in variants:
            if variant.get("split") != row.get("split") or variant.get("split_locked") is not True:
                errors.append(f"{variant.get('record_id')}: language variant leaked across or unlocked its split")
            if variant.get("question") != row.get("questions", {}).get(variant.get("language_variant")):
                errors.append(f"{variant.get('record_id')}: question text differs from canonical bank")
            expected_clean = (
                row.get("clean_questions", {}).get(variant.get("language_variant"))
                if "typo_robustness" in row.get("tags", [])
                else None
            )
            if variant.get("clean_question") != expected_clean:
                errors.append(f"{variant.get('record_id')}: clean typo-pair question is inconsistent")
            if expected_clean is not None and expected_clean == variant.get("question"):
                errors.append(f"{variant.get('record_id')}: typo pair did not change the question")
            if variant.get("expected_status") not in STATUSES:
                errors.append(f"{variant.get('record_id')}: invalid expected_status")
            if not _reviews_are_pending(variant):
                errors.append(f"{variant.get('record_id')}: reviewer fields must remain pending")

        if row.get("answerability"):
            evidence_id = row.get("gold_evidence")
            chunk = corpus_chunks.get(evidence_id)
            if chunk is None:
                errors.append(f"{cid}: gold_evidence not found in sample corpus")
            else:
                if row.get("gold_document") != chunk.get("document_id"):
                    errors.append(f"{cid}: gold_document does not match evidence document")
                if row.get("gold_document") not in corpus_sources:
                    errors.append(f"{cid}: gold_document missing from corpus sources")
                if not row.get("gold_page") and not row.get("gold_section"):
                    errors.append(f"{cid}: answerable item needs a gold page or section")
            if any(variant.get("expected_status") != "answered" for variant in variants):
                errors.append(f"{cid}: answerable variants must expect answered")
        else:
            for field in ("gold_document", "gold_page", "gold_section", "gold_evidence"):
                if row.get(field) is not None:
                    errors.append(f"{cid}: unanswerable item must have null {field}")
            if any(variant.get("expected_status") == "answered" for variant in variants):
                errors.append(f"{cid}: unanswerable variants cannot expect answered")

    if set(by_canonical) != set(canonical_ids):
        errors.append("benchmark canonical_id set must exactly match the canonical bank")
    if Counter(row.get("language_variant") for row in benchmark) != Counter({"en": 120, "fil": 120, "taglish": 120}):
        errors.append("benchmark must contain exactly 120 records per language")
    if Counter(row.get("split") for row in canonical) != Counter({"train": 72, "dev": 24, "test": 24}):
        errors.append("canonical locked split must be train=72, dev=24, test=24")
    evidence_splits: dict[str, set[str]] = defaultdict(set)
    for row in canonical:
        if row.get("answerability") and row.get("gold_evidence"):
            evidence_splits[str(row["gold_evidence"])].add(str(row.get("split")))
    leaked_evidence = sorted(
        evidence_id for evidence_id, splits in evidence_splits.items() if len(splits) > 1
    )
    if leaked_evidence:
        errors.append(f"gold evidence leaked across locked splits: {leaked_evidence}")
    typo_count = sum("typo_robustness" in row.get("tags", []) for row in canonical)
    if typo_count != 12:
        errors.append(f"expected 12 typo-robustness canonical queries, found {typo_count}")
    return errors


def validate_paths(
    canonical_path: Path = CANONICAL_PATH,
    benchmark_path: Path = BENCHMARK_PATH,
    corpus_path: Path = CORPUS_PATH,
    test_path: Path = TEST_PATH,
    lock_path: Path = LOCK_PATH,
) -> list[str]:
    errors = validate_data(
        load_jsonl(canonical_path),
        load_jsonl(benchmark_path),
        json.loads(corpus_path.read_text(encoding="utf-8")),
    )
    if not test_path.is_file() or not lock_path.is_file():
        errors.append("separate test.jsonl and test.lock.json artifacts are required")
        return errors
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    test_rows = load_jsonl(test_path)
    actual_hash = hashlib.sha256(test_path.read_bytes()).hexdigest()
    if lock.get("sha256") != actual_hash:
        errors.append("test.jsonl SHA-256 does not match test.lock.json")
    if lock.get("records") != len(test_rows) or len(test_rows) != 72:
        errors.append("locked test artifact must contain exactly 72 language records")
    if any(row.get("split") != "test" for row in test_rows):
        errors.append("test.jsonl contains a non-test record")
    benchmark_test_ids = {
        row["record_id"] for row in load_jsonl(benchmark_path) if row.get("split") == "test"
    }
    if {row.get("record_id") for row in test_rows} != benchmark_test_ids:
        errors.append("test.jsonl record IDs differ from the locked test subset")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=CANONICAL_PATH)
    parser.add_argument("--benchmark", type=Path, default=BENCHMARK_PATH)
    parser.add_argument("--corpus", type=Path, default=CORPUS_PATH)
    parser.add_argument("--test", type=Path, default=TEST_PATH)
    parser.add_argument("--lock", type=Path, default=LOCK_PATH)
    args = parser.parse_args()
    errors = validate_paths(args.canonical, args.benchmark, args.corpus, args.test, args.lock)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("Benchmark valid: 120 canonical questions and 360 locked multilingual records; reviewer status pending.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
