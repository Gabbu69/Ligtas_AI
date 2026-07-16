from __future__ import annotations

import unittest

from scripts import evaluate


def benchmark_row(
    canonical_id: str,
    *,
    answerable: bool,
    language: str = "en",
    hazard: str = "flood",
) -> dict[str, object]:
    return {
        "record_id": f"{canonical_id}-{language}",
        "canonical_id": canonical_id,
        "canonical_intent": canonical_id,
        "question": f"Question {canonical_id} {language}",
        "language_variant": language,
        "hazard": hazard,
        "answerability": answerable,
        "gold_evidence": f"ev-{canonical_id}" if answerable else None,
        "expected_status": "answered" if answerable else "abstained",
        "tags": [],
        "split": "test",
    }


def prediction(
    row: dict[str, object],
    system: str,
    *,
    hit: bool,
    status: str = "answered",
) -> dict[str, object]:
    gold = row["gold_evidence"]
    ranked = [gold] if hit and isinstance(gold, str) else ["ev-wrong"]
    return {
        "system": system,
        "record_id": row["record_id"],
        "retrieval_mode": evaluate.EXPECTED_MODES[system],
        "ranked_evidence_ids": ranked,
        "status": status,
        "citations": [gold] if hit and isinstance(gold, str) else [],
        "latency_ms": 1.0,
        "corpus_version": "verified-test-corpus",
        "dense_backend": "multilingual-e5-small-onnx",
        "dense_model_sha256": "a" * 64,
        "gate_version": "reviewed-gate-v1",
    }


class EvaluationHardeningTests(unittest.TestCase):
    def test_default_bootstrap_is_ten_thousand(self) -> None:
        self.assertEqual(evaluate.DEFAULT_BOOTSTRAP_SAMPLES, 10_000)

    def test_final_release_rejects_internal_bm25_but_accepts_supplied_export(self) -> None:
        row = benchmark_row("c001", answerable=True)
        exported = prediction(row, "bm25", hit=True)

        rejected = evaluate.evaluate_system(
            "bm25",
            [row],
            [exported],
            0,
            7,
            strict_provenance=True,
            final_release=True,
            prediction_origin="internal_baseline",
        )
        self.assertEqual(rejected["status"], "invalid_provenance")
        self.assertTrue(
            any("exported by the application" in error for error in rejected["provenance_errors"])
        )

        accepted = evaluate.evaluate_system(
            "bm25",
            [row],
            [exported],
            0,
            7,
            strict_provenance=True,
            final_release=True,
            prediction_origin="supplied_application_export",
        )
        self.assertEqual(accepted["status"], "evaluated")

    def test_evaluated_system_reports_language_and_hazard_subgroups(self) -> None:
        rows = [
            benchmark_row("c001", answerable=True, language="en", hazard="flood"),
            benchmark_row("c001", answerable=True, language="fil", hazard="flood"),
            benchmark_row("c002", answerable=False, language="en", hazard="earthquake"),
            benchmark_row("c002", answerable=False, language="fil", hazard="earthquake"),
        ]
        predictions = [
            prediction(
                row,
                "hybrid_gate",
                hit=bool(row["answerability"]),
                status="answered" if row["answerability"] else "abstained",
            )
            for row in rows
        ]
        result = evaluate.evaluate_system(
            "hybrid_gate", rows, predictions, 0, 11, strict_provenance=True
        )

        self.assertEqual(result["status"], "evaluated")
        self.assertEqual(set(result["subgroups"]["language"]), {"en", "fil"})
        self.assertEqual(set(result["subgroups"]["hazard"]), {"earthquake", "flood"})
        self.assertEqual(result["subgroups"]["language"]["en"]["records"], 2)
        self.assertEqual(
            result["subgroups"]["hazard"]["flood"]["metrics"]["recall_at_5"]["point"],
            1.0,
        )

    def test_paired_permutation_is_deterministic_and_holm_decisions_are_explicit(self) -> None:
        rows: list[dict[str, object]] = []
        for index in range(17):
            rows.append(benchmark_row(f"a{index:02d}", answerable=True))
            rows.append(benchmark_row(f"u{index:02d}", answerable=False, hazard="unsupported"))

        maps: dict[str, dict[str, dict[str, object]]] = {}
        for system in evaluate.EXPECTED_SYSTEMS:
            system_rows: dict[str, dict[str, object]] = {}
            for row in rows:
                answerable = bool(row["answerability"])
                hit = answerable and system in {"hybrid", "hybrid_gate"}
                status = (
                    "abstained"
                    if not answerable and system == "hybrid_gate"
                    else "answered"
                )
                item = prediction(row, system, hit=hit, status=status)
                system_rows[str(row["record_id"])] = evaluate.normalize_prediction(item)
            maps[system] = system_rows

        first = evaluate.planned_paired_contrasts(rows, maps, samples=2_000, seed=123)
        second = evaluate.planned_paired_contrasts(rows, maps, samples=2_000, seed=123)
        self.assertEqual(first, second)
        self.assertEqual(len(first["hypotheses"]), 3)
        for hypothesis in first["hypotheses"]:
            self.assertEqual(hypothesis["status"], "tested")
            self.assertEqual(hypothesis["decision"], "reject_null")
            self.assertLessEqual(hypothesis["holm_adjusted_p_value"], first["alpha"])
            self.assertEqual(hypothesis["paired_canonical_intents"], 17)

    def test_unavailable_system_yields_not_tested_hypothesis(self) -> None:
        row = benchmark_row("c001", answerable=True)
        bm25 = prediction(row, "bm25", hit=True)
        result = evaluate.planned_paired_contrasts(
            [row],
            {"bm25": {str(row["record_id"]): evaluate.normalize_prediction(bm25)}},
            samples=10,
            seed=1,
        )
        self.assertTrue(all(item["decision"] == "not_tested" for item in result["hypotheses"]))


if __name__ == "__main__":
    unittest.main()
