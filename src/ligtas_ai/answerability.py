"""Calibrated answerability gate with a versioned JSON coefficient format."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from .models import RetrievalHit


DEFAULT_COEFFICIENTS = {
    "intercept": -3.0,
    "lexical_coverage": 3.6,
    "dense_similarity": 2.0,
    "branch_agreement": 0.8,
    "rank_margin": 0.4,
}
FEATURE_NAMES = (
    "lexical_coverage",
    "dense_similarity",
    "branch_agreement",
    "rank_margin",
)


@dataclass(frozen=True, slots=True)
class AnswerabilityResult:
    probability: float
    threshold: float
    features: dict[str, float]

    @property
    def answerable(self) -> bool:
        return self.probability >= self.threshold


class AnswerabilityGate:
    """Logistic gate; learned coefficients can replace safe defaults."""

    def __init__(self, model_path: Path | None = None, threshold: float = 0.42) -> None:
        self.threshold = threshold
        self.coefficients = dict(DEFAULT_COEFFICIENTS)
        self.model_version = "default-v1"
        self.feature_names = FEATURE_NAMES
        self.feature_means = {name: 0.0 for name in FEATURE_NAMES}
        self.feature_scales = {name: 1.0 for name in FEATURE_NAMES}
        self.corpus_version: str | None = None
        self.dense_backend: str | None = None
        self.dense_model_sha256: str | None = None
        self.calibration_status = "built_in_conservative_default"
        self.compatible = True
        self.disabled_reason: str | None = None
        self.load_error: str | None = None
        self.loaded_artifact = False
        if model_path and model_path.is_file():
            self._load(model_path)

    def _load(self, path: Path) -> None:
        try:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
            feature_names = tuple(payload.get("features", FEATURE_NAMES))
            if feature_names != FEATURE_NAMES:
                raise ValueError(
                    "answerability artifact feature order/schema does not match runtime"
                )
            coefficients = payload.get("coefficients", payload)
            for name in DEFAULT_COEFFICIENTS:
                if name in coefficients:
                    self.coefficients[name] = float(coefficients[name])
            if any(name not in coefficients for name in DEFAULT_COEFFICIENTS):
                raise ValueError("answerability artifact is missing coefficients")
            normalization = payload.get("normalization", {})
            means = normalization.get("means", {})
            scales = normalization.get("scales", {})
            if normalization:
                for name in FEATURE_NAMES:
                    scale = float(scales[name])
                    if not math.isfinite(scale) or scale <= 0:
                        raise ValueError("answerability normalization scale must be positive")
                    self.feature_means[name] = float(means[name])
                    self.feature_scales[name] = scale
            if "threshold" in payload:
                self.threshold = max(0.0, min(1.0, float(payload["threshold"])))
            self.model_version = str(payload.get("version", path.stem))
            self.corpus_version = str(payload.get("corpus_version") or "") or None
            self.dense_backend = str(payload.get("dense_backend") or "") or None
            self.dense_model_sha256 = (
                str(payload.get("dense_model_sha256") or "") or None
            )
            self.calibration_status = str(payload.get("status") or "unspecified")
            self.loaded_artifact = True
        except (OSError, TypeError, ValueError, KeyError, json.JSONDecodeError) as exc:
            # Fail closed: an invalid artifact reverts to defaults but is marked
            # incompatible, so it cannot silently authorize ordinary answers.
            self.coefficients = dict(DEFAULT_COEFFICIENTS)
            self.model_version = "default-v1"
            self.compatible = False
            self.load_error = f"invalid answerability artifact: {type(exc).__name__}"
            self.disabled_reason = self.load_error

    def validate_context(
        self,
        *,
        corpus_version: str,
        dense_backend: str,
        dense_model_sha256: str,
        require_final: bool = False,
    ) -> bool:
        """Validate a fitted gate against its exact retrieval environment."""

        errors: list[str] = []
        if self.load_error:
            errors.append(self.load_error)
        if self.loaded_artifact:
            if self.corpus_version != corpus_version:
                errors.append("corpus version mismatch")
            if self.dense_backend != dense_backend:
                errors.append("dense backend mismatch")
            if self.dense_model_sha256 != dense_model_sha256:
                errors.append("dense model hash mismatch")
        elif require_final:
            errors.append("no fitted gate artifact")
        if require_final and self.calibration_status != "final_human_validated":
            errors.append("gate is not final_human_validated")
        self.compatible = not errors
        self.disabled_reason = "; ".join(errors) if errors else None
        return self.compatible

    def evaluate(self, hits: list[RetrievalHit]) -> AnswerabilityResult:
        if not self.compatible:
            return AnswerabilityResult(0.0, self.threshold, self._features(hits))
        if not hits:
            return AnswerabilityResult(0.0, self.threshold, self._features(hits))
        raw_features = self._features(hits)
        features = {
            name: (raw_features[name] - self.feature_means[name])
            / self.feature_scales[name]
            for name in FEATURE_NAMES
        }
        logit = self.coefficients["intercept"]
        for name, value in features.items():
            logit += self.coefficients.get(name, 0.0) * value
        probability = 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, logit))))
        # Expose raw bounded features in traces; normalization parameters remain
        # versioned in the model artifact for exact reproduction.
        return AnswerabilityResult(round(probability, 6), self.threshold, raw_features)

    @staticmethod
    def _features(hits: list[RetrievalHit]) -> dict[str, float]:
        top = hits[0] if hits else None
        next_score = hits[1].score if len(hits) > 1 else 0.0
        return {
            "lexical_coverage": max(0.0, min(1.0, top.lexical_score if top else 0.0)),
            "dense_similarity": max(0.0, min(1.0, top.dense_score if top else 0.0)),
            "branch_agreement": (
                1.0 if top and top.lexical_rank is not None and top.dense_rank is not None else 0.0
            ),
            "rank_margin": max(0.0, min(1.0, (top.score - next_score) if top else 0.0)),
        }
