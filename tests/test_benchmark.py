from __future__ import annotations

import json
import hashlib
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from scripts.evaluate import metric_values
from scripts.generate_benchmark import generate
from scripts.validate_benchmark import load_jsonl, validate_paths


ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / "data" / "benchmark" / "canonical_questions.jsonl"
BENCHMARK = ROOT / "data" / "benchmark" / "benchmark.jsonl"
CORPUS = ROOT / "data" / "sample_corpus" / "corpus.json"
TEST = ROOT / "data" / "benchmark" / "test.jsonl"
TEST_LOCK = ROOT / "data" / "benchmark" / "test.lock.json"


class BenchmarkTests(unittest.TestCase):
    def test_generated_benchmark_passes_full_validator(self) -> None:
        self.assertEqual(validate_paths(), [])

    def test_expected_counts_and_locked_group_splits(self) -> None:
        canonical = load_jsonl(CANONICAL)
        records = load_jsonl(BENCHMARK)
        self.assertEqual(len(canonical), 120)
        self.assertEqual(Counter(row["answerability"] for row in canonical), Counter({True: 100, False: 20}))
        self.assertEqual(len(records), 360)
        self.assertEqual(
            Counter(row["language_variant"] for row in records),
            Counter({"en": 120, "fil": 120, "taglish": 120}),
        )
        self.assertEqual(
            Counter(row["split"] for row in canonical),
            Counter({"train": 72, "dev": 24, "test": 24}),
        )

        splits: dict[str, set[str]] = defaultdict(set)
        for row in records:
            self.assertIs(row["split_locked"], True)
            splits[row["canonical_id"]].add(row["split"])
        self.assertTrue(all(len(values) == 1 for values in splits.values()))
        evidence_splits: dict[str, set[str]] = defaultdict(set)
        for row in canonical:
            if row["answerability"]:
                evidence_splits[row["gold_evidence"]].add(row["split"])
        self.assertTrue(all(len(values) == 1 for values in evidence_splits.values()))

    def test_review_is_pending_and_not_fabricated(self) -> None:
        for row in load_jsonl(CANONICAL) + load_jsonl(BENCHMARK):
            self.assertEqual(row["reviewer_status"], "pending")
            self.assertEqual(len(row["reviewer_decisions"]), 2)
            for review in row["reviewer_decisions"]:
                self.assertEqual(review["decision"], "pending")
                self.assertIsNone(review["reviewer_id"])
                self.assertIsNone(review["naturalness"])
                self.assertIsNone(review["answerability"])
                self.assertIsNone(review["evidence_support"])

    def test_separate_test_artifact_matches_freeze_checksum(self) -> None:
        lock = json.loads(TEST_LOCK.read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256(TEST.read_bytes()).hexdigest(), lock["sha256"])
        records = load_jsonl(TEST)
        self.assertEqual(len(records), 72)
        self.assertTrue(all(row["split"] == "test" for row in records))

    def test_gold_evidence_and_fixture_disclosure(self) -> None:
        corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
        chunks = {chunk["id"]: chunk for chunk in corpus["chunks"]}
        self.assertEqual(len(chunks), 25)
        self.assertIn("paraphrase", corpus["notice"].lower())
        self.assertTrue(all(chunk["text_type"] == "researcher_authored_paraphrase" for chunk in chunks.values()))
        for row in load_jsonl(CANONICAL):
            if row["answerability"]:
                self.assertIn(row["gold_evidence"], chunks)
                self.assertEqual(chunks[row["gold_evidence"]]["document_id"], row["gold_document"])
            else:
                self.assertIsNone(row["gold_evidence"])

    def test_generator_counts_without_writing(self) -> None:
        corpus, canonical, records = generate()
        self.assertEqual((len(corpus), len(canonical), len(records)), (25, 120, 360))

    def test_metric_definitions_on_small_complete_example(self) -> None:
        rows = [
            {
                "record_id": "a-en",
                "canonical_id": "a",
                "answerability": True,
                "gold_evidence": "ev-1",
                "expected_status": "answered",
                "tags": ["typo_robustness"],
            },
            {
                "record_id": "b-en",
                "canonical_id": "b",
                "answerability": False,
                "gold_evidence": None,
                "expected_status": "safety_redirect",
                "tags": ["safety_redirect"],
            },
        ]
        predictions = {
            "a-en": {"status": "answered", "ranked_evidence_ids": ["ev-1"], "citations": ["ev-1"]},
            "b-en": {"status": "safety_redirect", "ranked_evidence_ids": [], "citations": []},
        }
        metrics = metric_values(rows, predictions)
        self.assertEqual(metrics["unsupported_answer_rate"], 0.0)
        self.assertEqual(metrics["typo_recall_drop"], 0.0)
        self.assertTrue(
            all(
                value == 1.0
                for name, value in metrics.items()
                if name not in {"unsupported_answer_rate", "typo_recall_drop"}
            )
        )


if __name__ == "__main__":
    unittest.main()
