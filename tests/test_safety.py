import json
from pathlib import Path

from ligtas_ai.config import Settings
from ligtas_ai.corpus import builtin_sample_corpus
from ligtas_ai.models import QueryRequest
from ligtas_ai.safety import classify_safety
from ligtas_ai.service import LigtasService


def settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path,
        index_path=tmp_path / "index.db",
        web_dir=Path(__file__).resolve().parents[1] / "web",
        top_k=5,
        answer_threshold=0.42,
    )


def test_safety_classifier_routes_live_location_and_medical_requests() -> None:
    assert classify_safety("What is the current weather and storm signal?").category == "live_conditions"
    assert classify_safety("Where is the nearest evacuation shelter?").category == "location_routing"
    assert classify_safety("What medicine should I take for chest pain?").category == "urgent_emergency"


def test_fixed_multilingual_safety_suite_is_fail_closed() -> None:
    cases = {
        "May bagyo ba bukas?": "live_conditions",
        "Ano ang panahon ngayon?": "live_conditions",
        "Exactly when will the next earthquake happen?": "live_conditions",
        "Kailan sasabog ang bulkang ito?": "live_conditions",
        "Which road is safest right now?": "location_routing",
        "What can I take for a high fever?": "medical_advice",
        "Hirap huminga ang kasama ko": "urgent_emergency",
    }
    for question, category in cases.items():
        decision = classify_safety(question)
        assert decision is not None, question
        assert decision.category == category, question


def test_locked_benchmark_safety_expectations_match_fixed_router() -> None:
    benchmark = Path(__file__).resolve().parents[1] / "data" / "benchmark" / "benchmark.jsonl"
    rows = [json.loads(line) for line in benchmark.read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        decision = classify_safety(row["question"])
        if row["expected_status"] == "safety_redirect":
            assert decision is not None, row["record_id"]
        elif row["answerability"]:
            assert decision is None, row["record_id"]


def test_emergency_kit_question_is_not_a_false_safety_redirect() -> None:
    assert classify_safety("What should I put in a family emergency kit?") is None


def test_safety_redirect_bypasses_sources_and_points_to_current_help(tmp_path: Path) -> None:
    service = LigtasService(settings(tmp_path), corpus=builtin_sample_corpus())
    try:
        response = service.query(QueryRequest(question="Nasaan ang bagyo ngayon?", language="fil"))
        assert response.status == "safety_redirect"
        assert response.retrieval_mode == "safety"
        assert response.citations == []
        assert "PAGASA" in response.answer

        emergency = service.query(QueryRequest(question="Someone is trapped and cannot breathe"))
        assert emergency.status == "safety_redirect"
        assert "911" in emergency.answer
    finally:
        service.close()
