"""FastAPI entrypoint for the fully offline LIGTAS-AI web application."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import __version__
from .config import PROJECT_ROOT, Settings
from .models import (
    CommandCenterResponse,
    HealthResponse,
    QueryRequest,
    QueryResponse,
    ResearchResultsResponse,
    SourcesResponse,
)
from .service import LigtasService


RESULT_METRICS = (
    "recall_at_5",
    "mrr",
    "ndcg_at_5",
    "citation_precision",
    "citation_recall",
    "unsupported_answer_rate",
    "answerable_coverage",
    "refusal_precision",
    "refusal_recall",
    "refusal_f1",
    "safety_status_accuracy",
    "typo_recall_at_5",
    "typo_clean_recall_at_5",
    "typo_recall_drop",
)
EXPECTED_RESULT_SYSTEMS = ("bm25", "dense", "hybrid", "hybrid_gate")


def _format_bytes(value: int) -> str:
    amount = float(max(0, value))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if amount < 1024 or unit == "TB":
            return f"{amount:.0f} {unit}" if unit == "B" else f"{amount:.1f} {unit}"
        amount /= 1024
    return "0 B"


def _number(value: Any) -> int | float | None:
    """Keep only finite JSON numbers in the public research summary."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and (value != value or value in {float("inf"), float("-inf")}):
        return None
    return value


def _safe_interval(value: Any) -> dict[str, int | float | None] | None:
    if not isinstance(value, dict):
        return None
    point = _number(value.get("point"))
    if point is None:
        return None
    return {
        "point": point,
        "low": _number(value.get("low")),
        "high": _number(value.get("high")),
    }


def _safe_performance(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    warm = value.get("warm_latency_ms")
    cold = value.get("cold_latency_ms")
    first_query = value.get("first_query_latency_ms")
    return {
        "warm_latency_ms": {
            "count": _number(warm.get("count")) if isinstance(warm, dict) else None,
            "p50": _number(warm.get("p50")) if isinstance(warm, dict) else None,
            "p95": _number(warm.get("p95")) if isinstance(warm, dict) else None,
        },
        "cold_latency_ms": {
            "count": _number(cold.get("count")) if isinstance(cold, dict) else None,
            "median": _number(cold.get("median")) if isinstance(cold, dict) else None,
        },
        "first_query_latency_ms": {
            "count": _number(first_query.get("count")) if isinstance(first_query, dict) else None,
            "median": _number(first_query.get("median")) if isinstance(first_query, dict) else None,
        },
        "peak_ram_mb": _number(value.get("peak_ram_mb")),
        "index_size_bytes": _number(value.get("index_size_bytes")),
        "disk_footprint_bytes": _number(value.get("disk_footprint_bytes")),
    }


def _research_results_summary(path: Path) -> dict[str, Any]:
    """Return a deliberately small, presentation-safe view of an evaluation report."""

    pending = {
        "status": "pending",
        "message": (
            "Locked-test results are pending. No performance values are shown until "
            "an evaluation report exists and contains evaluated systems."
        ),
        "systems": [],
    }
    if not path.is_file():
        return pending
    try:
        if path.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("evaluation report is unexpectedly large")
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        return {
            **pending,
            "message": (
                "The local evaluation report is unavailable or invalid. Metrics remain "
                "hidden rather than replaced with placeholder values."
            ),
        }
    if not isinstance(report, dict):
        return pending

    raw_systems = report.get("systems")
    raw_systems = raw_systems if isinstance(raw_systems, dict) else {}
    systems: list[dict[str, Any]] = []
    evaluated = 0
    for system_id in EXPECTED_RESULT_SYSTEMS:
        raw = raw_systems.get(system_id)
        if not isinstance(raw, dict):
            continue
        system_status = raw.get("status")
        system_status = system_status if isinstance(system_status, str) else "not_evaluated"
        raw_metrics = raw.get("metrics")
        metrics = {
            name: interval
            for name in RESULT_METRICS
            if isinstance(raw_metrics, dict)
            and (interval := _safe_interval(raw_metrics.get(name))) is not None
        }
        if system_status == "evaluated" and metrics:
            evaluated += 1
        systems.append(
            {
                "id": system_id,
                "label": raw.get("label") if isinstance(raw.get("label"), str) else system_id,
                "status": system_status,
                "coverage": _number(raw.get("coverage")),
                "metrics": metrics,
                "performance": _safe_performance(raw.get("performance")),
                "reason": raw.get("reason") if isinstance(raw.get("reason"), str) else None,
            }
        )

    if not evaluated:
        return {
            **pending,
            "generated_at_utc": report.get("generated_at_utc"),
            "split": report.get("split"),
            "systems": systems,
        }
    return {
        "status": "ready" if evaluated == len(EXPECTED_RESULT_SYSTEMS) else "partial",
        "message": (
            "All four configurations have locked-evaluation metrics."
            if evaluated == len(EXPECTED_RESULT_SYSTEMS)
            else "Some configurations are evaluated; missing systems remain explicitly pending."
        ),
        "generated_at_utc": (
            report.get("generated_at_utc")
            if isinstance(report.get("generated_at_utc"), str)
            else None
        ),
        "split": report.get("split") if isinstance(report.get("split"), str) else None,
        "records": _number(report.get("records")),
        "canonical_intents": _number(report.get("canonical_intents")),
        "strict_provenance": bool(report.get("strict_provenance")),
        "final_release_checks": bool(report.get("final_release_checks")),
        "systems": systems,
    }


def create_app(
    settings: Settings | None = None,
    *,
    service: LigtasService | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    templates = Jinja2Templates(directory=str(settings.web_dir / "templates"))

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        active_service = service or LigtasService(settings)
        app.state.ligtas_service = active_service
        yield
        active_service.close()

    app = FastAPI(
        title="LIGTAS-AI",
        version=__version__,
        description="Offline citation-grounded disaster-preparedness retrieval",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.mount(
        "/static",
        StaticFiles(directory=str(settings.web_dir / "static"), check_dir=False),
        name="static",
    )

    @app.middleware("http")
    async def privacy_and_security_headers(request: Request, call_next):  # type: ignore[no-untyped-def]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def get_service(request: Request) -> LigtasService:
        return request.app.state.ligtas_service

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def home(request: Request) -> HTMLResponse:
        active = get_service(request)
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "health": active.health(),
                "sources": active.sources(),
                "version": __version__,
            },
        )

    @app.get("/research", include_in_schema=False)
    async def research_dashboard() -> RedirectResponse:
        return RedirectResponse(url="/#research", status_code=307)

    @app.get("/command-center", response_class=HTMLResponse, include_in_schema=False)
    async def command_center_page(request: Request) -> HTMLResponse:
        diagnostics = get_service(request).command_center()
        return templates.TemplateResponse(
            request=request,
            name="command_center.html",
            context={
                "diagnostics": diagnostics,
                "format_bytes": _format_bytes,
                "version": __version__,
            },
        )

    @app.post("/api/query", response_model=QueryResponse)
    async def query(payload: QueryRequest, request: Request) -> QueryResponse:
        return get_service(request).query(payload)

    @app.get("/api/sources", response_model=SourcesResponse)
    async def sources(request: Request) -> SourcesResponse:
        return get_service(request).sources()

    @app.get("/api/health", response_model=HealthResponse)
    async def health(request: Request) -> HealthResponse:
        return get_service(request).health()

    @app.get("/api/command-center", response_model=CommandCenterResponse)
    async def command_center(request: Request) -> CommandCenterResponse:
        return get_service(request).command_center()

    @app.get("/api/results", response_model=ResearchResultsResponse)
    async def research_results() -> dict[str, Any]:
        return _research_results_summary(
            PROJECT_ROOT / "research" / "results" / "evaluation-test.json"
        )

    return app


app = create_app()
