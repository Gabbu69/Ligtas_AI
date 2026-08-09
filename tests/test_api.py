import html
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ligtas_ai.api import create_app
from ligtas_ai.config import Settings
from ligtas_ai.corpus import builtin_sample_corpus
from ligtas_ai.service import LigtasService


@pytest.fixture()
def client(tmp_path: Path):
    settings = Settings(
        data_dir=tmp_path,
        index_path=tmp_path / "index.db",
        web_dir=Path(__file__).resolve().parents[1] / "web",
        top_k=5,
        answer_threshold=0.42,
    )
    service = LigtasService(settings, corpus=builtin_sample_corpus())
    with TestClient(create_app(settings, service=service)) as test_client:
        yield test_client


def test_health_and_sources_are_offline_and_nonempty(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    health = response.json()
    assert health["offline_ready"] is True
    assert health["corpus_version"] == "builtin-sample-v1"
    assert health["source_count"] >= 7
    assert health["dense_backend"] == "hashing-fallback"
    assert health["runtime_profile"] == "local"
    assert "no-store" in response.headers["cache-control"]

    sources = client.get("/api/sources").json()
    assert sources["count"] == len(sources["sources"])
    assert all(source["url"].startswith("https://") for source in sources["sources"])


def test_supported_query_returns_only_exact_cited_evidence(client: TestClient) -> None:
    response = client.post(
        "/api/query",
        json={"question": "What should I do during an earthquake?", "language": "en"},
    )
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "answered"
    assert result["retrieval_mode"] == "hybrid"
    assert 1 <= len(result["citations"]) <= 2
    assert all(citation["excerpt"] in result["answer"] for citation in result["citations"])
    assert all(citation["agency"] and citation["page"] and citation["section"] for citation in result["citations"])
    assert result["system_context"] == {
        "corpus_version": "builtin-sample-v1",
        "corpus_date": "2026-07-15",
        "evidence_status": "research_fixture",
        "dense_backend": "hashing-fallback",
        "gate_version": "default-v1",
        "gate_status": "built_in_conservative_default",
        "gate_calibrated": False,
    }


def test_unsupported_query_abstains_without_citation(client: TestClient) -> None:
    response = client.post(
        "/api/query",
        json={"question": "How do I compile a graphics driver?", "language": "auto"},
    )
    result = response.json()
    assert result["status"] == "abstained"
    assert result["citations"] == []
    assert result["evidence_support"] < 0.42


def test_query_schema_rejects_blank_overlong_and_extra_fields(client: TestClient) -> None:
    assert client.post("/api/query", json={"question": "  ", "language": "auto"}).status_code == 422
    assert client.post("/api/query", json={"question": "x" * 501, "language": "auto"}).status_code == 422
    assert client.post("/api/query", json={"question": "flood", "language": "auto", "user_id": "x"}).status_code == 422


def test_home_renders_accessible_offline_interface(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "LIGTAS-AI" in response.text
    assert "skip-link" in response.text
    assert "No question text is stored" in response.text
    assert response.text.index('id="ask"') < response.text.index('id="overview"')
    assert 'id="research-results"' in response.text
    assert 'id="plan"' in response.text
    assert 'id="readiness-progress"' in response.text
    assert response.text.count("data-readiness-item") == 16
    assert "Checklist progress contains no names or contact details" in response.text
    assert 'name="evacuation-center"' in response.text
    assert 'src="http://testserver/static/shell.js"' in response.text


def test_planner_assets_include_local_progress_and_print_mode(client: TestClient) -> None:
    script = client.get("/static/app.js").text
    styles = client.get("/static/styles.css").text
    assert 'const readinessStorageKey = "ligtas-readiness-v1"' in script
    assert 'printPlanButton.addEventListener("click", () => window.print())' in script
    assert "window.localStorage.setItem(readinessStorageKey" in script
    assert "@media print" in styles
    assert "main > section:not(.planner-section)" in styles


def test_command_center_is_read_only_and_exposes_bounded_diagnostics(
    client: TestClient,
) -> None:
    page = client.get("/command-center")
    assert page.status_code == 200
    assert "Command Center" in page.text
    assert "Read-only diagnostics" in page.text
    assert "Research fixture, not final official evidence" in page.text
    assert "Refresh diagnostics" in page.text
    assert 'aria-current="page"' in page.text
    assert 'src="http://testserver/static/shell.js"' in page.text

    response = client.get("/api/command-center")
    assert response.status_code == 200
    assert "no-store" in response.headers["cache-control"]
    diagnostics = response.json()
    assert diagnostics["readiness"] == "ready"
    assert diagnostics["operating_mode"] == "demo"
    assert diagnostics["index"]["status"] == "ready"
    assert diagnostics["index"]["compatible"] is True
    assert diagnostics["index"]["fts5_available"] is True
    assert diagnostics["runtime"]["runtime_profile"] == "local"
    assert diagnostics["corpus"]["hazard_coverage"] == sorted(
        diagnostics["corpus"]["hazard_coverage"]
    )
    assert ":\\" not in diagnostics["corpus"]["origin"]
    assert not diagnostics["corpus"]["origin"].startswith("/")


def test_research_results_are_typed_and_pending_without_artifact(client: TestClient) -> None:
    response = client.get("/api/results")
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "pending"
    assert result["systems"] == []
    assert result["strict_provenance"] is False
    assert result["final_release_checks"] is False


def test_visible_sample_questions_return_grounded_answers(client: TestClient) -> None:
    home = client.get("/").text
    placeholder = re.search(r'<textarea[^>]+placeholder="([^"]+)"', home)
    card_questions = re.findall(r'data-question="([^"]+)"', home)
    assert placeholder is not None
    assert len(card_questions) == 7

    questions = [html.unescape(placeholder.group(1)), *map(html.unescape, card_questions)]
    for question in questions:
        result = client.post(
            "/api/query",
            json={"question": question, "language": "auto"},
        ).json()
        assert result["status"] == "answered", question
        assert result["citations"], question
