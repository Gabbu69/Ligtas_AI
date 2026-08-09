"""Internal and API data models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


Language = Literal["auto", "en", "fil", "taglish"]
ResultStatus = Literal["answered", "abstained", "safety_redirect"]


@dataclass(slots=True)
class SourceDocument:
    id: str
    agency: str
    title: str
    url: str
    published_date: str = ""
    accessed_date: str = ""
    license: str = "Official public information; verify source terms"
    checksum: str = ""
    checksum_status: str = "unverified"
    hazard_tags: tuple[str, ...] = field(default_factory=tuple)


@dataclass(slots=True)
class CorpusChunk:
    id: str
    document_id: str
    page: str
    section: str
    text: str
    hazard_tags: tuple[str, ...] = field(default_factory=tuple)
    text_type: str = "source_extract"


@dataclass(slots=True)
class RetrievalHit:
    chunk: CorpusChunk
    source: SourceDocument
    score: float
    lexical_score: float = 0.0
    dense_score: float = 0.0
    lexical_rank: int | None = None
    dense_rank: int | None = None


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=2, max_length=500)
    language: Language = "auto"

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("question cannot be blank")
        return value


class CitationResponse(BaseModel):
    evidence_id: str
    source_id: str
    agency: str
    title: str
    page: str
    section: str
    url: str
    excerpt: str
    published_date: str = ""
    accessed_date: str = ""
    checksum: str = ""
    checksum_status: str = "unverified"
    hazard_tags: list[str] = Field(default_factory=list)
    evidence_type: str = "source_extract"


class SystemContextResponse(BaseModel):
    corpus_version: str
    corpus_date: str
    evidence_status: Literal["source_extracts", "research_fixture"]
    dense_backend: str
    gate_version: str
    gate_status: str
    gate_calibrated: bool


class QueryResponse(BaseModel):
    status: ResultStatus
    answer: str
    detected_language: Literal["en", "fil", "taglish"]
    citations: list[CitationResponse]
    evidence_support: float = Field(ge=0.0, le=1.0)
    retrieval_mode: Literal["bm25", "dense", "hybrid", "safety"]
    latency_ms: float = Field(ge=0.0)
    system_context: SystemContextResponse


class SourceResponse(BaseModel):
    id: str
    agency: str
    title: str
    url: str
    published_date: str = ""
    accessed_date: str = ""
    license: str = ""
    checksum: str = ""
    checksum_status: str = "unverified"
    hazard_tags: list[str] = Field(default_factory=list)


class SourcesResponse(BaseModel):
    corpus_version: str
    count: int
    sources: list[SourceResponse]


class HealthResponse(BaseModel):
    status: Literal["ready", "degraded"]
    offline_ready: bool
    corpus_version: str
    source_count: int
    chunk_count: int
    retrieval_mode: str
    dense_backend: str
    dense_model_sha256: str
    gate_version: str
    gate_compatible: bool
    gate_status: str
    answer_threshold: float
    evidence_status: Literal["source_extracts", "research_fixture"]
    corpus_origin: str
    corpus_date: str
    strict_research: bool
    index_path: str
    runtime_profile: Literal["local", "hosted_demo"]


class CorpusDiagnosticsResponse(BaseModel):
    version: str
    origin: str
    date: str
    source_count: int
    passage_count: int
    hazard_coverage: list[str] = Field(default_factory=list)
    evidence_status: Literal["source_extracts", "research_fixture"]


class IndexDiagnosticsResponse(BaseModel):
    status: Literal["ready", "missing", "incompatible", "unreadable"]
    compatible: bool
    indexed_passages: int
    size_bytes: int
    modified_at_utc: str | None = None
    fts5_available: bool


class RetrievalDiagnosticsResponse(BaseModel):
    mode: str
    top_k: int
    dense_backend: str
    dense_status: Literal["active", "deterministic_fallback"]
    model_sha256: str


class GateDiagnosticsResponse(BaseModel):
    version: str
    status: str
    compatible: bool
    threshold: float
    strict_research: bool


class RuntimeDiagnosticsResponse(BaseModel):
    application_version: str
    runtime_profile: Literal["local", "hosted_demo"]
    python_version: str
    sqlite_version: str
    available_disk_bytes: int


class VerificationDiagnosticsResponse(BaseModel):
    status: Literal["passed", "failed", "running", "not_recorded", "invalid"]
    verified_at_utc: str | None = None
    stage: str | None = None
    tests_passed: int | None = None
    checks: dict[str, str] = Field(default_factory=dict)
    message: str


class CommandCenterResponse(BaseModel):
    generated_at_utc: str
    readiness: Literal["ready", "degraded"]
    operating_mode: Literal["demo", "standard_offline", "strict_research"]
    backup_count: int
    corpus: CorpusDiagnosticsResponse
    index: IndexDiagnosticsResponse
    retrieval: RetrievalDiagnosticsResponse
    gate: GateDiagnosticsResponse
    runtime: RuntimeDiagnosticsResponse
    verification: VerificationDiagnosticsResponse


class MetricIntervalResponse(BaseModel):
    point: int | float
    low: int | float | None = None
    high: int | float | None = None


class LatencySummaryResponse(BaseModel):
    count: int | float | None = None
    p50: int | float | None = None
    p95: int | float | None = None
    median: int | float | None = None


class PerformanceSummaryResponse(BaseModel):
    warm_latency_ms: LatencySummaryResponse
    cold_latency_ms: LatencySummaryResponse
    first_query_latency_ms: LatencySummaryResponse
    peak_ram_mb: int | float | None = None
    index_size_bytes: int | float | None = None
    disk_footprint_bytes: int | float | None = None


class ResearchSystemResponse(BaseModel):
    id: Literal["bm25", "dense", "hybrid", "hybrid_gate"]
    label: str
    status: str
    coverage: int | float | None = None
    metrics: dict[str, MetricIntervalResponse] = Field(default_factory=dict)
    performance: PerformanceSummaryResponse | None = None
    reason: str | None = None


class ResearchResultsResponse(BaseModel):
    status: Literal["pending", "partial", "ready"]
    message: str
    generated_at_utc: str | None = None
    split: str | None = None
    records: int | float | None = None
    canonical_intents: int | float | None = None
    strict_provenance: bool = False
    final_release_checks: bool = False
    systems: list[ResearchSystemResponse] = Field(default_factory=list)
