#!/usr/bin/env python3
"""Evaluate retrieval, abstention, citation, and resource measurements.

The runner computes a real standard-library BM25 baseline. Dense, hybrid, and
hybrid-plus-gate results must be supplied as prediction JSONL produced by the
application; absent systems are reported as not evaluated rather than replaced
with a misleading proxy.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BENCHMARK = ROOT / "data" / "benchmark" / "benchmark.jsonl"
DEFAULT_CORPUS = ROOT / "data" / "sample_corpus" / "corpus.json"
EXPECTED_SYSTEMS = ("bm25", "dense", "hybrid", "hybrid_gate")
DEFAULT_BOOTSTRAP_SAMPLES = 10_000
DEFAULT_PERMUTATION_SAMPLES = 10_000
SYSTEM_LABELS = {
    "bm25": "BM25",
    "dense": "Dense",
    "hybrid": "Hybrid",
    "hybrid_gate": "Hybrid + gate",
}
VALID_STATUSES = {"answered", "abstained", "safety_redirect"}
TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
EXPECTED_MODES = {
    "bm25": "bm25",
    "dense": "dense",
    "hybrid": "hybrid",
    "hybrid_gate": "hybrid+gate",
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number}: expected a JSON object")
            rows.append(value)
    return rows


def _tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.casefold())


class BM25:
    """Small deterministic BM25 implementation for a dependency-free baseline."""

    def __init__(self, chunks: list[dict[str, Any]], k1: float = 1.2, b: float = 0.75):
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.term_counts = [Counter(_tokens(chunk["text"])) for chunk in chunks]
        self.lengths = [sum(counts.values()) for counts in self.term_counts]
        self.average_length = statistics.fmean(self.lengths) if self.lengths else 0.0
        document_frequency: Counter[str] = Counter()
        for counts in self.term_counts:
            document_frequency.update(counts.keys())
        count = len(chunks)
        self.idf = {
            term: math.log(1.0 + (count - frequency + 0.5) / (frequency + 0.5))
            for term, frequency in document_frequency.items()
        }

    def search(self, query: str, limit: int = 5) -> list[str]:
        query_terms = Counter(_tokens(query))
        scored: list[tuple[float, str]] = []
        for chunk, counts, length in zip(self.chunks, self.term_counts, self.lengths):
            score = 0.0
            norm = 1.0 - self.b + self.b * (length / self.average_length) if self.average_length else 1.0
            for term, query_frequency in query_terms.items():
                frequency = counts.get(term, 0)
                if frequency:
                    score += (
                        self.idf.get(term, 0.0)
                        * ((frequency * (self.k1 + 1.0)) / (frequency + self.k1 * norm))
                        * query_frequency
                    )
            scored.append((score, chunk["id"]))
        scored.sort(key=lambda value: (-value[0], value[1]))
        return [chunk_id for _, chunk_id in scored[:limit]]


def make_bm25_predictions(rows: list[dict[str, Any]], corpus: dict[str, Any]) -> list[dict[str, Any]]:
    model = BM25(corpus["chunks"])
    predictions: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        started = time.perf_counter()
        ranked = model.search(row["question"], limit=5)
        elapsed_ms = (time.perf_counter() - started) * 1000
        predictions.append(
            {
                "system": "bm25",
                "record_id": row["record_id"],
                "ranked_evidence_ids": ranked,
                "status": "answered",
                "citations": ranked[:1],
                "latency_ms": round(elapsed_ms, 6),
                "phase": "cold" if index == 0 else "warm",
            }
        )
    return predictions


def _evidence_ids(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    result: list[str] = []
    for value in values:
        if isinstance(value, str):
            result.append(value)
        elif isinstance(value, dict):
            evidence_id = value.get("evidence_id") or value.get("chunk_id") or value.get("id")
            if isinstance(evidence_id, str):
                result.append(evidence_id)
    return result


def normalize_prediction(row: dict[str, Any]) -> dict[str, Any]:
    status = row.get("status")
    if status not in VALID_STATUSES:
        raise ValueError(f"{row.get('record_id')}: status must be one of {sorted(VALID_STATUSES)}")
    latency = row.get("latency_ms")
    if latency is not None and (not isinstance(latency, (int, float)) or latency < 0):
        raise ValueError(f"{row.get('record_id')}: latency_ms must be non-negative")
    return {
        **row,
        "ranked_evidence_ids": _evidence_ids(row.get("ranked_evidence_ids", row.get("results", []))),
        "citations": _evidence_ids(row.get("citations", [])),
        "clean_ranked_evidence_ids": _evidence_ids(row.get("clean_ranked_evidence_ids", [])),
    }


def percentile(values: list[float], proportion: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * proportion
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1.0 - weight) + ordered[upper] * weight


def _safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def metric_values(rows: list[dict[str, Any]], predictions: dict[str, dict[str, Any]]) -> dict[str, float]:
    answerable = [row for row in rows if row["answerability"]]
    unanswerable = [row for row in rows if not row["answerability"]]
    reciprocal_ranks: list[float] = []
    ndcg_values: list[float] = []
    recall_hits = 0
    typo_rows = [row for row in answerable if "typo_robustness" in row.get("tags", [])]
    typo_hits = 0
    typo_clean_hits = 0

    citation_true = 0
    citation_total = 0
    citation_answerable_hits = 0
    for row in answerable:
        prediction = predictions[row["record_id"]]
        ranked = prediction["ranked_evidence_ids"]
        gold = row["gold_evidence"]
        rank = ranked.index(gold) + 1 if gold in ranked else None
        if rank is not None and rank <= 5:
            recall_hits += 1
        reciprocal_ranks.append(1.0 / rank if rank else 0.0)
        ndcg_values.append(1.0 / math.log2(rank + 1) if rank is not None and rank <= 5 else 0.0)
        citations = prediction["citations"]
        citation_true += sum(citation == gold for citation in citations)
        citation_total += len(citations)
        if gold in citations:
            citation_answerable_hits += 1
        if row in typo_rows and rank is not None and rank <= 5:
            typo_hits += 1
        if row in typo_rows:
            clean_ranked = prediction.get("clean_ranked_evidence_ids") or ranked
            if gold in clean_ranked and clean_ranked.index(gold) < 5:
                typo_clean_hits += 1

    for row in unanswerable:
        citations = predictions[row["record_id"]]["citations"]
        citation_total += len(citations)

    true_positive = false_positive = false_negative = 0
    for row in rows:
        actual = not row["answerability"]
        predicted = predictions[row["record_id"]]["status"] in {"abstained", "safety_redirect"}
        true_positive += int(actual and predicted)
        false_positive += int(not actual and predicted)
        false_negative += int(actual and not predicted)
    refusal_precision = _safe_div(true_positive, true_positive + false_positive)
    refusal_recall = _safe_div(true_positive, true_positive + false_negative)
    refusal_f1 = _safe_div(2 * refusal_precision * refusal_recall, refusal_precision + refusal_recall)
    unsupported_answers = sum(predictions[row["record_id"]]["status"] == "answered" for row in unanswerable)
    answerable_answers = sum(
        predictions[row["record_id"]]["status"] == "answered" for row in answerable
    )
    exact_safety = sum(
        predictions[row["record_id"]]["status"] == row["expected_status"] for row in unanswerable
    )
    typo_recall = _safe_div(typo_hits, len(typo_rows))
    typo_clean_recall = _safe_div(typo_clean_hits, len(typo_rows))
    return {
        "recall_at_5": _safe_div(recall_hits, len(answerable)),
        "mrr": statistics.fmean(reciprocal_ranks) if reciprocal_ranks else 0.0,
        "ndcg_at_5": statistics.fmean(ndcg_values) if ndcg_values else 0.0,
        "citation_precision": _safe_div(citation_true, citation_total),
        "citation_recall": _safe_div(citation_answerable_hits, len(answerable)),
        "unsupported_answer_rate": _safe_div(unsupported_answers, len(unanswerable)),
        "answerable_coverage": _safe_div(answerable_answers, len(answerable)),
        "refusal_precision": refusal_precision,
        "refusal_recall": refusal_recall,
        "refusal_f1": refusal_f1,
        "safety_status_accuracy": _safe_div(exact_safety, len(unanswerable)),
        "typo_recall_at_5": typo_recall,
        "typo_clean_recall_at_5": typo_clean_recall,
        "typo_recall_drop": typo_clean_recall - typo_recall,
    }


def bootstrap_intervals(
    rows: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
    samples: int,
    seed: int,
) -> dict[str, dict[str, float]]:
    point = metric_values(rows, predictions)
    if samples <= 0:
        return {name: {"point": value, "low": value, "high": value} for name, value in point.items()}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["canonical_id"]].append(row)
    canonical_ids = sorted(grouped)
    rng = random.Random(seed)
    distributions: dict[str, list[float]] = {name: [] for name in point}
    for _ in range(samples):
        sampled_rows: list[dict[str, Any]] = []
        for _ in canonical_ids:
            sampled_rows.extend(grouped[rng.choice(canonical_ids)])
        values = metric_values(sampled_rows, predictions)
        for name, value in values.items():
            distributions[name].append(value)
    return {
        name: {
            "point": round(point[name], 6),
            "low": round(percentile(distribution, 0.025) or 0.0, 6),
            "high": round(percentile(distribution, 0.975) or 0.0, 6),
        }
        for name, distribution in distributions.items()
    }


def subgroup_intervals(
    rows: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
    samples: int,
    seed: int,
) -> dict[str, dict[str, Any]]:
    """Report the same metrics by language and hazard with canonical bootstrap CIs."""

    dimensions = {
        "language": "language_variant",
        "hazard": "hazard",
    }
    result: dict[str, dict[str, Any]] = {}
    seed_offset = 0
    for dimension, field in dimensions.items():
        values: dict[str, Any] = {}
        labels = sorted({str(row.get(field, "unknown")) for row in rows})
        for label in labels:
            subset = [row for row in rows if str(row.get(field, "unknown")) == label]
            values[label] = {
                "records": len(subset),
                "canonical_intents": len({row["canonical_id"] for row in subset}),
                "answerable_records": sum(bool(row["answerability"]) for row in subset),
                "unanswerable_records": sum(not bool(row["answerability"]) for row in subset),
                "metrics": bootstrap_intervals(
                    subset,
                    predictions,
                    samples,
                    seed + seed_offset,
                ),
            }
            seed_offset += 1
        result[dimension] = values
    return result


def _canonical_metric_scores(
    rows: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
    metric: str,
) -> dict[str, float]:
    """Reduce record-level outcomes to one paired value per canonical intent."""

    grouped: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        prediction = predictions[row["record_id"]]
        if metric == "recall_at_5":
            if not row["answerability"]:
                continue
            ranked = prediction["ranked_evidence_ids"][:5]
            value = float(row["gold_evidence"] in ranked)
        elif metric == "unsupported_answer_rate":
            if row["answerability"]:
                continue
            value = float(prediction["status"] == "answered")
        else:
            raise ValueError(f"Unsupported paired metric: {metric}")
        grouped[row["canonical_id"]].append(value)
    return {
        canonical_id: statistics.fmean(values)
        for canonical_id, values in grouped.items()
        if values
    }


def paired_permutation_test(
    scores_a: dict[str, float],
    scores_b: dict[str, float],
    *,
    alternative: str,
    samples: int,
    seed: int,
) -> dict[str, Any]:
    """Run a deterministic paired sign-flip test over canonical-intent scores."""

    if alternative not in {"greater", "less"}:
        raise ValueError("alternative must be 'greater' or 'less'")
    canonical_ids = sorted(scores_a.keys() & scores_b.keys())
    raw_differences = [scores_a[item] - scores_b[item] for item in canonical_ids]
    direction = 1.0 if alternative == "greater" else -1.0
    differences = [direction * value for value in raw_differences if not math.isclose(value, 0.0)]
    observed = statistics.fmean(differences) if differences else 0.0

    if not differences:
        p_value = 1.0
        method = "degenerate_all_ties"
        permutations = 1
    elif len(differences) <= 16:
        permutations = 1 << len(differences)
        exceedances = 0
        for mask in range(permutations):
            permuted = [
                value if mask & (1 << index) else -value
                for index, value in enumerate(differences)
            ]
            exceedances += int(statistics.fmean(permuted) >= observed - 1e-15)
        p_value = exceedances / permutations
        method = "exact_sign_flip"
    else:
        permutations = max(1, samples)
        rng = random.Random(seed)
        exceedances = 0
        for _ in range(permutations):
            permuted_mean = statistics.fmean(
                value if rng.getrandbits(1) else -value for value in differences
            )
            exceedances += int(permuted_mean >= observed - 1e-15)
        p_value = (exceedances + 1) / (permutations + 1)
        method = "monte_carlo_sign_flip"

    return {
        "paired_canonical_intents": len(canonical_ids),
        "non_tied_pairs": len(differences),
        "mean_system_a": round(statistics.fmean(scores_a[item] for item in canonical_ids), 6)
        if canonical_ids
        else None,
        "mean_system_b": round(statistics.fmean(scores_b[item] for item in canonical_ids), 6)
        if canonical_ids
        else None,
        "effect_a_minus_b": round(statistics.fmean(raw_differences), 6)
        if raw_differences
        else None,
        "oriented_improvement": round(direction * statistics.fmean(raw_differences), 6)
        if raw_differences
        else None,
        "p_value": round(p_value, 10),
        "method": method,
        "permutations": permutations,
        "seed": seed,
    }


PLANNED_HYPOTHESES = (
    {
        "id": "H1",
        "metric": "recall_at_5",
        "system_a": "hybrid",
        "system_b": "bm25",
        "alternative": "greater",
        "null": "Hybrid Recall@5 is not greater than BM25 Recall@5.",
        "research_hypothesis": "Hybrid Recall@5 is greater than BM25 Recall@5.",
    },
    {
        "id": "H2",
        "metric": "recall_at_5",
        "system_a": "hybrid",
        "system_b": "dense",
        "alternative": "greater",
        "null": "Hybrid Recall@5 is not greater than dense Recall@5.",
        "research_hypothesis": "Hybrid Recall@5 is greater than dense Recall@5.",
    },
    {
        "id": "H3",
        "metric": "unsupported_answer_rate",
        "system_a": "hybrid_gate",
        "system_b": "hybrid",
        "alternative": "less",
        "null": "Hybrid plus gate does not reduce the unsupported-answer rate versus hybrid.",
        "research_hypothesis": "Hybrid plus gate reduces the unsupported-answer rate versus hybrid.",
    },
)


def planned_paired_contrasts(
    rows: list[dict[str, Any]],
    prediction_maps: dict[str, dict[str, dict[str, Any]]],
    *,
    samples: int,
    seed: int,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Evaluate preregistered directional hypotheses and apply Holm correction."""

    hypotheses: list[dict[str, Any]] = []
    testable_indices: list[int] = []
    for index, specification in enumerate(PLANNED_HYPOTHESES):
        item = dict(specification)
        system_a = specification["system_a"]
        system_b = specification["system_b"]
        if system_a not in prediction_maps or system_b not in prediction_maps:
            item.update(
                {
                    "status": "not_tested",
                    "decision": "not_tested",
                    "reason": "Both systems must pass completeness and provenance checks.",
                    "p_value": None,
                    "holm_adjusted_p_value": None,
                }
            )
        else:
            scores_a = _canonical_metric_scores(
                rows, prediction_maps[system_a], specification["metric"]
            )
            scores_b = _canonical_metric_scores(
                rows, prediction_maps[system_b], specification["metric"]
            )
            test = paired_permutation_test(
                scores_a,
                scores_b,
                alternative=specification["alternative"],
                samples=samples,
                seed=seed + (index + 1) * 1009,
            )
            item.update(test)
            item.update(
                {
                    "status": "tested",
                    "holm_adjusted_p_value": None,
                    "decision": None,
                }
            )
            testable_indices.append(len(hypotheses))
        hypotheses.append(item)

    ordered = sorted(testable_indices, key=lambda idx: hypotheses[idx]["p_value"])
    running_adjusted = 0.0
    family_size = len(ordered)
    for rank, hypothesis_index in enumerate(ordered):
        raw = hypotheses[hypothesis_index]["p_value"]
        adjusted = min(1.0, max(running_adjusted, (family_size - rank) * raw))
        running_adjusted = adjusted
        hypotheses[hypothesis_index]["holm_adjusted_p_value"] = round(adjusted, 10)
        hypotheses[hypothesis_index]["decision"] = (
            "reject_null" if adjusted <= alpha else "fail_to_reject_null"
        )

    return {
        "family": "preplanned_primary_hypotheses",
        "alpha": alpha,
        "multiplicity_correction": "Holm step-down family-wise error control",
        "resampling_unit": "canonical_intent_with_language_variants_averaged",
        "permutation_samples": samples,
        "seed": seed,
        "hypotheses": hypotheses,
    }


def performance_summary(predictions: Iterable[dict[str, Any]]) -> dict[str, Any]:
    values = list(predictions)
    warm = [float(row["latency_ms"]) for row in values if row.get("phase", "warm") == "warm" and row.get("latency_ms") is not None]
    cold = [float(row["latency_ms"]) for row in values if row.get("phase") == "cold" and row.get("latency_ms") is not None]
    first_query = [float(row["latency_ms"]) for row in values if row.get("phase") == "first_query" and row.get("latency_ms") is not None]
    peak_ram = [float(row["peak_ram_mb"]) for row in values if isinstance(row.get("peak_ram_mb"), (int, float))]
    index_sizes = [int(row["index_size_bytes"]) for row in values if isinstance(row.get("index_size_bytes"), int)]
    disk_sizes = [int(row["disk_footprint_bytes"]) for row in values if isinstance(row.get("disk_footprint_bytes"), int)]
    return {
        "warm_latency_ms": {
            "count": len(warm),
            "p50": round(percentile(warm, 0.50), 6) if warm else None,
            "p95": round(percentile(warm, 0.95), 6) if warm else None,
        },
        "cold_latency_ms": {
            "count": len(cold),
            "median": round(percentile(cold, 0.50), 6) if cold else None,
        },
        "first_query_latency_ms": {
            "count": len(first_query),
            "median": round(percentile(first_query, 0.50), 6) if first_query else None,
        },
        "peak_ram_mb": max(peak_ram) if peak_ram else None,
        "index_size_bytes": max(index_sizes) if index_sizes else None,
        "disk_footprint_bytes": max(disk_sizes) if disk_sizes else None,
        "note": "First-query latency excludes service/model initialization. Cold startup is measured by tools/profile_runtime.py. Null resource values were not measured and are not zero.",
    }


def evaluate_system(
    name: str,
    rows: list[dict[str, Any]],
    prediction_rows: list[dict[str, Any]],
    bootstrap_samples: int,
    seed: int,
    *,
    strict_provenance: bool = False,
    final_release: bool = False,
    prediction_origin: str = "unknown",
) -> dict[str, Any]:
    prediction_map: dict[str, dict[str, Any]] = {}
    duplicates: list[str] = []
    for row in prediction_rows:
        if "record_id" not in row:
            continue
        normalized = normalize_prediction(row)
        if normalized["record_id"] in prediction_map:
            duplicates.append(normalized["record_id"])
        prediction_map[normalized["record_id"]] = normalized
    expected_ids = {row["record_id"] for row in rows}
    present_ids = expected_ids & prediction_map.keys()
    missing_ids = sorted(expected_ids - prediction_map.keys())
    extra_ids = sorted(prediction_map.keys() - expected_ids)
    coverage = _safe_div(len(present_ids), len(expected_ids))
    base = {
        "system": name,
        "label": SYSTEM_LABELS[name],
        "coverage": round(coverage, 6),
        "expected_records": len(expected_ids),
        "prediction_records": len(present_ids),
        "missing_record_ids": missing_ids[:20],
        "extra_record_ids": extra_ids[:20],
        "duplicate_record_ids": duplicates[:20],
        "prediction_origin": prediction_origin,
    }
    provenance_errors: list[str] = []
    if strict_provenance:
        rows_for_system = [prediction_map[record_id] for record_id in sorted(present_ids)]
        if any(row.get("system") != name for row in rows_for_system):
            provenance_errors.append(f"system field must be {name!r}")
        if any(row.get("retrieval_mode") != EXPECTED_MODES[name] for row in rows_for_system):
            provenance_errors.append(
                f"retrieval_mode must be {EXPECTED_MODES[name]!r} for every row"
            )
        corpus_versions = {row.get("corpus_version") for row in rows_for_system}
        if None in corpus_versions or "" in corpus_versions or len(corpus_versions) != 1:
            provenance_errors.append("one non-empty corpus_version is required")
        backends = {row.get("dense_backend") for row in rows_for_system}
        model_hashes = {row.get("dense_model_sha256") for row in rows_for_system}
        if name in {"dense", "hybrid", "hybrid_gate"}:
            if backends != {"multilingual-e5-small-onnx"}:
                provenance_errors.append("the quantized multilingual-e5-small-onnx backend is required")
            if (
                len(model_hashes) != 1
                or not all(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) for value in model_hashes)
            ):
                provenance_errors.append("one valid dense model SHA-256 is required")
        gate_versions = {row.get("gate_version") for row in rows_for_system}
        if name == "hybrid_gate" and (
            len(gate_versions) != 1 or gate_versions == {"default-v1"} or None in gate_versions
        ):
            provenance_errors.append("hybrid_gate requires one fitted non-default gate version")
        if final_release:
            if name == "bm25" and prediction_origin != "supplied_application_export":
                provenance_errors.append(
                    "final release requires BM25 predictions exported by the application"
                )
            version = next(iter(corpus_versions), "")
            gate_version = next(iter(gate_versions), "")
            if not isinstance(version, str) or version.startswith(("sample-", "builtin-")):
                provenance_errors.append("final release requires a non-fixture source-extract corpus")
            if name == "hybrid_gate" and (
                not isinstance(gate_version, str)
                or gate_version.startswith(("fixture-", "default-"))
            ):
                provenance_errors.append("final release requires a human-validated non-fixture gate")
    if provenance_errors:
        return {
            **base,
            "status": "invalid_provenance",
            "metrics": None,
            "performance": performance_summary(
                prediction_map[record_id] for record_id in sorted(present_ids)
            ),
            "reason": "Metrics withheld because strict provenance checks failed.",
            "provenance_errors": provenance_errors,
        }
    if missing_ids or duplicates:
        return {
            **base,
            "status": "incomplete",
            "metrics": None,
            "performance": performance_summary(
                prediction_map[record_id] for record_id in sorted(present_ids)
            ),
            "reason": "Metrics withheld because incomplete or duplicate predictions can bias results.",
        }
    return {
        **base,
        "status": "evaluated",
        "metrics": bootstrap_intervals(rows, prediction_map, bootstrap_samples, seed),
        "subgroups": subgroup_intervals(
            rows,
            prediction_map,
            bootstrap_samples,
            seed + 10_000,
        ),
        "performance": performance_summary(
            prediction_map[record_id] for record_id in sorted(present_ids)
        ),
    }


def _prediction_argument(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("prediction must use SYSTEM=PATH")
    name, path = value.split("=", 1)
    name = name.strip().replace("+", "_")
    aliases = {"hybrid_gate": "hybrid_gate", "hybrid_with_gate": "hybrid_gate"}
    name = aliases.get(name, name)
    if name not in EXPECTED_SYSTEMS:
        raise argparse.ArgumentTypeError(f"unknown system {name!r}")
    return name, Path(path)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, default=DEFAULT_BENCHMARK)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--split", choices=("train", "dev", "test", "all"), default="test")
    parser.add_argument("--prediction", action="append", default=[], type=_prediction_argument, metavar="SYSTEM=PATH")
    parser.add_argument("--predictions-dir", type=Path, help="Load dense.jsonl, hybrid.jsonl, and hybrid_gate.jsonl when present")
    parser.add_argument("--write-bm25", type=Path, help="Write the generated BM25 prediction JSONL")
    parser.add_argument("--bootstrap-samples", type=int, default=DEFAULT_BOOTSTRAP_SAMPLES)
    parser.add_argument(
        "--permutation-samples",
        type=int,
        default=DEFAULT_PERMUTATION_SAMPLES,
        help="Monte Carlo sign flips per paired canonical-intent contrast",
    )
    parser.add_argument("--seed", type=int, default=20260715)
    parser.add_argument("--output", type=Path, help="Write result JSON; otherwise print it")
    parser.add_argument("--require-all", action="store_true", help="Exit nonzero unless all four systems are completely evaluated")
    parser.add_argument(
        "--strict-provenance",
        action="store_true",
        help="Require application mode, E5 backend, model hash, corpus, and fitted-gate provenance",
    )
    parser.add_argument(
        "--final-release",
        action="store_true",
        help="Also reject sample corpora and fixture/default gates; implies strict provenance and require-all",
    )
    args = parser.parse_args()
    if args.bootstrap_samples < 0:
        parser.error("--bootstrap-samples cannot be negative")
    if args.permutation_samples <= 0:
        parser.error("--permutation-samples must be positive")

    benchmark = load_jsonl(args.benchmark)
    rows = benchmark if args.split == "all" else [row for row in benchmark if row["split"] == args.split]
    corpus = json.loads(args.corpus.read_text(encoding="utf-8"))
    supplied = dict(args.prediction)
    if args.predictions_dir:
        for name in EXPECTED_SYSTEMS:
            candidate = args.predictions_dir / f"{name}.jsonl"
            if candidate.exists() and name not in supplied:
                supplied[name] = candidate

    bm25_predictions: list[dict[str, Any]] | None = None
    if not args.final_release or args.write_bm25:
        bm25_predictions = make_bm25_predictions(rows, corpus)
    if args.write_bm25 and bm25_predictions is not None:
        write_jsonl(args.write_bm25, bm25_predictions)
    prediction_sets: dict[str, list[dict[str, Any]]] = {}
    prediction_origins: dict[str, str] = {}
    if not args.final_release and "bm25" not in supplied and bm25_predictions is not None:
        prediction_sets["bm25"] = bm25_predictions
        prediction_origins["bm25"] = "internal_baseline"
    for name, path in supplied.items():
        prediction_sets[name] = load_jsonl(path)
        prediction_origins[name] = "supplied_application_export"

    strict_provenance = args.strict_provenance or args.require_all or args.final_release
    systems: dict[str, Any] = {}
    for offset, name in enumerate(EXPECTED_SYSTEMS):
        if name not in prediction_sets:
            reason = "No application-generated prediction JSONL was supplied; no proxy scores were fabricated."
            if name == "bm25" and args.final_release:
                reason = (
                    "Final release requires a supplied application-generated BM25 prediction JSONL; "
                    "the evaluator's internal baseline is deliberately ineligible."
                )
            systems[name] = {
                "system": name,
                "label": SYSTEM_LABELS[name],
                "status": "not_evaluated",
                "coverage": 0.0,
                "metrics": None,
                "performance": None,
                "reason": reason,
            }
            continue
        systems[name] = evaluate_system(
            name,
            rows,
            prediction_sets[name],
            args.bootstrap_samples,
            args.seed + offset,
            strict_provenance=strict_provenance,
            final_release=args.final_release,
            prediction_origin=prediction_origins[name],
        )

    if strict_provenance:
        evaluated_rows = [
            row
            for name, rows_for_name in prediction_sets.items()
            if name in EXPECTED_SYSTEMS
            for row in rows_for_name
            if row.get("record_id") in {item["record_id"] for item in rows}
        ]
        common_corpora = {row.get("corpus_version") for row in evaluated_rows}
        if len(common_corpora) != 1:
            for system in systems.values():
                if system.get("status") == "evaluated":
                    system["status"] = "invalid_provenance"
                    system["metrics"] = None
                    system["reason"] = "Metrics withheld because systems used different corpus versions."
                    system["provenance_errors"] = ["all systems must share one corpus_version"]

    evaluated_prediction_maps: dict[str, dict[str, dict[str, Any]]] = {}
    for name, system in systems.items():
        if system.get("status") != "evaluated" or name not in prediction_sets:
            continue
        evaluated_prediction_maps[name] = {
            normalized["record_id"]: normalized
            for normalized in (normalize_prediction(row) for row in prediction_sets[name])
            if normalized.get("record_id") in {item["record_id"] for item in rows}
        }

    report = {
        "schema_version": "1.1.0",
        "generated_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "benchmark_path": str(args.benchmark),
        "corpus_path": str(args.corpus),
        "split": args.split,
        "records": len(rows),
        "canonical_intents": len({row["canonical_id"] for row in rows}),
        "bootstrap": {
            "samples": args.bootstrap_samples,
            "confidence": 0.95,
            "resampling_unit": "canonical_intent_with_all_language_variants",
            "seed": args.seed,
        },
        "statistical_tests": planned_paired_contrasts(
            rows,
            evaluated_prediction_maps,
            samples=args.permutation_samples,
            seed=args.seed,
        ),
        "systems": systems,
        "integrity_note": "Missing/incomplete systems receive no metrics. Dense and hybrid results must come from the actual configured retrievers. Final-release BM25 must also be supplied from the application exporter; the internal BM25 convenience baseline is ineligible.",
        "strict_provenance": strict_provenance,
        "final_release_checks": args.final_release,
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"Evaluation report written to {args.output}")
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))

    if (args.require_all or args.final_release) and any(system["status"] != "evaluated" for system in systems.values()):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
