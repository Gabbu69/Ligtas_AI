#!/usr/bin/env python3
"""Fit the logistic answerability gate on train and select its dev threshold.

Safety-routed records are excluded because fixed rules handle them before the
learned gate.  The output records the corpus, dense backend, counts, and the
still-pending reviewer status so a fixture-calibrated model cannot be mistaken
for the final human-validated thesis model.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

from ligtas_ai.config import PROJECT_ROOT, Settings
from ligtas_ai.models import QueryRequest
from ligtas_ai.service import LigtasService


DEFAULT_BENCHMARK = PROJECT_ROOT / "data" / "benchmark" / "benchmark.jsonl"
DEFAULT_OUTPUT = PROJECT_ROOT / "research" / "models" / "answerability.json"
FEATURES = ("lexical_coverage", "dense_similarity", "branch_agreement", "rank_margin")


def load_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sigmoid(value: float) -> float:
    value = max(-30.0, min(30.0, value))
    return 1.0 / (1.0 + math.exp(-value))


def fit_normalization(
    examples: list[tuple[dict[str, float], int]],
) -> tuple[dict[str, float], dict[str, float]]:
    """Fit train-only z-score parameters with a safe unit scale."""

    means = {
        name: sum(features[name] for features, _ in examples) / len(examples)
        for name in FEATURES
    }
    scales: dict[str, float] = {}
    for name in FEATURES:
        variance = sum(
            (features[name] - means[name]) ** 2 for features, _ in examples
        ) / len(examples)
        scales[name] = max(math.sqrt(variance), 1e-9)
    return means, scales


def apply_normalization(
    examples: list[tuple[dict[str, float], int]],
    means: dict[str, float],
    scales: dict[str, float],
) -> list[tuple[dict[str, float], int]]:
    return [
        (
            {
                name: (features[name] - means[name]) / scales[name]
                for name in FEATURES
            },
            label,
        )
        for features, label in examples
    ]


def fit_logistic(
    examples: list[tuple[dict[str, float], int]],
    *,
    epochs: int = 2500,
    learning_rate: float = 0.08,
    l2: float = 0.02,
) -> dict[str, float]:
    if not examples or len({label for _, label in examples}) < 2:
        raise ValueError("training data must contain answerable and unsupported examples")
    positives = sum(label for _, label in examples)
    negatives = len(examples) - positives
    class_weight = {
        1: len(examples) / (2.0 * positives),
        0: len(examples) / (2.0 * negatives),
    }
    weights = {"intercept": 0.0, **{name: 0.0 for name in FEATURES}}
    for epoch in range(epochs):
        gradients = {name: 0.0 for name in weights}
        for feature_values, label in examples:
            logit = weights["intercept"] + sum(
                weights[name] * feature_values[name] for name in FEATURES
            )
            error = (sigmoid(logit) - label) * class_weight[label]
            gradients["intercept"] += error
            for name in FEATURES:
                gradients[name] += error * feature_values[name]
        step = learning_rate / math.sqrt(1.0 + epoch / 200.0)
        scale = 1.0 / len(examples)
        weights["intercept"] -= step * gradients["intercept"] * scale
        for name in FEATURES:
            regularized = gradients[name] * scale + l2 * weights[name]
            weights[name] -= step * regularized
    return {name: round(value, 10) for name, value in weights.items()}


def predict(weights: dict[str, float], features: dict[str, float]) -> float:
    return sigmoid(
        weights["intercept"] + sum(weights[name] * features[name] for name in FEATURES)
    )


def threshold_metrics(scored: list[tuple[float, int]], threshold: float) -> dict[str, float]:
    positives = sum(label for _, label in scored)
    negatives = len(scored) - positives
    true_positive = sum(score >= threshold and label == 1 for score, label in scored)
    false_positive = sum(score >= threshold and label == 0 for score, label in scored)
    return {
        "answerable_coverage": true_positive / positives if positives else 0.0,
        "unsupported_answer_rate": false_positive / negatives if negatives else 0.0,
    }


def select_threshold(scored: list[tuple[float, int]]) -> tuple[float, dict[str, float], str]:
    if not scored or len({label for _, label in scored}) < 2:
        threshold = 0.5
        return threshold, threshold_metrics(scored, threshold), "fixed_0.5_insufficient_dev_classes"
    candidates = sorted({0.0, 1.0, *(round(score, 6) for score, _ in scored)})
    evaluated = [(threshold, threshold_metrics(scored, threshold)) for threshold in candidates]
    feasible = [
        item
        for item in evaluated
        if item[1]["unsupported_answer_rate"] <= 0.05
        and item[1]["answerable_coverage"] >= 0.70
    ]
    if feasible:
        threshold, metrics = max(
            feasible,
            key=lambda item: (
                item[1]["answerable_coverage"],
                -item[1]["unsupported_answer_rate"],
                item[0],
            ),
        )
        return threshold, metrics, "dev_uar_le_0.05_and_coverage_ge_0.70"
    threshold, metrics = min(
        evaluated,
        key=lambda item: (
            item[1]["unsupported_answer_rate"],
            -item[1]["answerable_coverage"],
            -item[0],
        ),
    )
    return threshold, metrics, "dev_constraint_unattainable_minimize_uar_then_maximize_coverage"


def collect(
    service: LigtasService, rows: list[dict[str, Any]], split: str
) -> list[tuple[dict[str, float], int]]:
    examples: list[tuple[dict[str, float], int]] = []
    for row in rows:
        if row["split"] != split or row["expected_status"] == "safety_redirect":
            continue
        request = QueryRequest(question=row["question"], language=row["language_variant"])
        hits = service.retrieve(request.question, mode="hybrid")
        features = service.gate.evaluate(hits).features
        examples.append((features, int(bool(row["answerability"]))))
    return examples


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, default=DEFAULT_BENCHMARK)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--epochs", type=int, default=2500)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rows = load_rows(args.benchmark)
    service = LigtasService(Settings.from_env())
    try:
        train_raw = collect(service, rows, "train")
        dev_raw = collect(service, rows, "dev")
        means, scales = fit_normalization(train_raw)
        train = apply_normalization(train_raw, means, scales)
        dev = apply_normalization(dev_raw, means, scales)
        coefficients = fit_logistic(train, epochs=max(100, args.epochs))
        scored = [(predict(coefficients, features), label) for features, label in dev]
        threshold, dev_metrics, rule = select_threshold(scored)
        payload = {
            "schema_version": "1.0.0",
            "version": f"fixture-logistic-{time.strftime('%Y%m%d')}",
            "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "status": "preliminary_fixture_calibration_reviewers_pending",
            "corpus_version": service.corpus.version,
            "dense_backend": service.retriever.dense_backend,
            "dense_model_sha256": service.retriever.dense_model_sha256,
            "features": list(FEATURES),
            "normalization": {
                "method": "train_zscore",
                "means": {name: round(means[name], 10) for name in FEATURES},
                "scales": {name: round(scales[name], 10) for name in FEATURES},
            },
            "coefficients": coefficients,
            "threshold": round(threshold, 6),
            "threshold_rule": rule,
            "dev_metrics_at_threshold": {key: round(value, 6) for key, value in dev_metrics.items()},
            "training_records": len(train),
            "development_records": len(dev),
            "safety_redirect_records_excluded": True,
            "reviewer_status": "pending",
            "warning": "Re-fit after two-reviewer validation and corpus freeze; do not report this fixture calibration as a final thesis result.",
        }
    finally:
        service.close()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    print(f"Model written to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
