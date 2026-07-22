from ligtas_ai.models import CorpusChunk, RetrievalHit, SourceDocument
from ligtas_ai.service import LigtasService


def _hit(
    evidence_id: str,
    hazard: str,
    text: str,
    *,
    score: float,
) -> RetrievalHit:
    return RetrievalHit(
        chunk=CorpusChunk(
            id=evidence_id,
            document_id=f"{evidence_id}-source",
            page="1",
            section=f"{hazard} guidance",
            text=text,
            hazard_tags=(hazard,),
        ),
        source=SourceDocument(
            id=f"{evidence_id}-source",
            agency="Official agency",
            title=f"{hazard} guide",
            url="https://example.gov.ph/guide",
            hazard_tags=(hazard,),
        ),
        score=score,
    )


def test_explicit_hazard_answer_does_not_mix_unrelated_evidence() -> None:
    flood = _hit(
        "flood-1",
        "flood",
        "After a flood, use a flashlight because leaking fuel may be present.",
        score=0.96,
    )
    earthquake = _hit(
        "earthquake-1",
        "earthquake",
        (
            "During an earthquake, Drop, Cover, and Hold On until shaking stops. "
            "Stay away from glass and objects that may fall."
        ),
        score=0.94,
    )

    answer, citations = LigtasService._evidence_answer(
        "Ano ang dapat gawin habang may lindol?",
        [flood, earthquake],
        "fil",
    )

    assert "Drop, Cover" in answer
    assert "flashlight" not in answer
    assert [citation.evidence_id for citation in citations] == ["earthquake-1"]


def test_explicit_hazard_without_matching_evidence_returns_no_answer() -> None:
    flood = _hit(
        "flood-1",
        "flood",
        "Before a flood, prepare emergency supplies and follow official advice.",
        score=0.9,
    )

    answer, citations = LigtasService._evidence_answer(
        "What should I do during an earthquake?",
        [flood],
        "en",
    )

    assert answer == ""
    assert citations == []
