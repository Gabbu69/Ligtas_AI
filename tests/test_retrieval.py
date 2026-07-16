import sqlite3
from pathlib import Path

import pytest

from ligtas_ai.corpus import CorpusBundle
from ligtas_ai.models import CorpusChunk, SourceDocument
from ligtas_ai.retrieval import HashingEncoder, HybridRetriever


def sample_corpus() -> CorpusBundle:
    documents = [
        SourceDocument("eq", "PHIVOLCS", "Earthquake Guide", "https://example.gov/eq", hazard_tags=("earthquake",)),
        SourceDocument("flood", "PAGASA", "Flood Guide", "https://example.gov/flood", hazard_tags=("flood",)),
        SourceDocument("kit", "NDRRMC", "Family Preparedness", "https://example.gov/kit", hazard_tags=("general",)),
    ]
    chunks = [
        CorpusChunk("eq-p4-c1", "eq", "4", "During an earthquake", "During an earthquake, drop, cover, and hold on until the shaking stops.", ("earthquake",)),
        CorpusChunk("flood-p2-c1", "flood", "2", "Flood safety", "Before flooding, prepare supplies and never drive through moving flood water.", ("flood",)),
        CorpusChunk("kit-p7-c1", "kit", "7", "Emergency kit", "An emergency kit should contain water, food, a flashlight, a radio, and essential medicines.", ("general",)),
    ]
    return CorpusBundle(documents, chunks, "test-v1", "test fixture")


def test_hashing_encoder_is_deterministic() -> None:
    encoder = HashingEncoder(dimensions=64)
    first = encoder.encode(["paghahanda sa lindol"])[0]
    second = encoder.encode(["paghahanda sa lindol"])[0]
    assert first == second
    assert abs(sum(value * value for value in first) - 1.0) < 1e-6


def test_bm25_preserves_page_metadata_for_lexical_match(tmp_path: Path) -> None:
    retriever = HybridRetriever(sample_corpus(), tmp_path / "index.db")
    try:
        hits = retriever.search("What should I do during an earthquake?", mode="bm25")
        assert hits
        assert hits[0].chunk.id == "eq-p4-c1"
        assert hits[0].chunk.page == "4"
        assert hits[0].source.agency == "PHIVOLCS"
        assert hits[0].lexical_rank == 1
    finally:
        retriever.close()


def test_hybrid_hashing_fallback_supports_filipino_alias(tmp_path: Path) -> None:
    retriever = HybridRetriever(sample_corpus(), tmp_path / "index.db")
    try:
        hits = retriever.search("Ano ang gagawin habang may lindol?", mode="hybrid")
        assert hits
        assert hits[0].chunk.id == "eq-p4-c1"
        assert hits[0].dense_rank is not None
    finally:
        retriever.close()


def test_bm25_lexical_score_does_not_credit_alias_expansion(tmp_path: Path) -> None:
    retriever = HybridRetriever(sample_corpus(), tmp_path / "index.db")
    try:
        hits = retriever.search("earthquake habang", mode="bm25")
        assert hits[0].chunk.id == "eq-p4-c1"
        assert hits[0].lexical_score == 0.5
    finally:
        retriever.close()


def test_dense_and_rrf_rank_relevant_evidence(tmp_path: Path) -> None:
    retriever = HybridRetriever(sample_corpus(), tmp_path / "index.db")
    try:
        dense = retriever.search("What belongs in an emergency kit?", mode="dense")
        hybrid = retriever.search("What belongs in an emergency kit?", mode="hybrid")
        assert dense[0].chunk.id == "kit-p7-c1"
        assert hybrid[0].chunk.id == "kit-p7-c1"
        assert hybrid[0].lexical_rank is not None
        assert hybrid[0].dense_rank is not None
        assert 0.0 <= hybrid[0].score <= 1.0
    finally:
        retriever.close()


def test_corrupt_generated_index_is_rebuilt(tmp_path: Path) -> None:
    index_path = tmp_path / "index.db"
    index_path.write_bytes(b"not a sqlite database")
    sidecars = [index_path.with_name(index_path.name + suffix) for suffix in ("-journal", "-shm", "-wal")]
    for sidecar in sidecars:
        sidecar.write_bytes(b"stale generated state")
    retriever = HybridRetriever(sample_corpus(), index_path)
    try:
        assert retriever.search("moving flood water", mode="bm25")[0].chunk.id == "flood-p2-c1"
        assert not any(sidecar.exists() for sidecar in sidecars)
    finally:
        retriever.close()


def test_incomplete_fts_index_is_rebuilt_on_reopen(tmp_path: Path) -> None:
    index_path = tmp_path / "index.db"
    retriever = HybridRetriever(sample_corpus(), index_path)
    retriever.close()

    with sqlite3.connect(index_path) as connection:
        connection.execute("DELETE FROM chunks_fts WHERE chunk_id = ?", ("flood-p2-c1",))
        assert connection.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        assert connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0] == 3
        assert connection.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0] == 2

    rebuilt = HybridRetriever(sample_corpus(), index_path)
    try:
        assert rebuilt.search("moving flood water", mode="bm25")[0].chunk.id == "flood-p2-c1"
    finally:
        rebuilt.close()


@pytest.mark.parametrize("mode", ["bm25", "hybrid"])
def test_operational_fts_failure_is_not_silently_treated_as_no_hits(
    tmp_path: Path, mode: str
) -> None:
    index_path = tmp_path / "index.db"
    retriever = HybridRetriever(sample_corpus(), index_path)
    try:
        with sqlite3.connect(index_path) as connection:
            connection.execute("DROP TABLE chunks_fts")
        with pytest.raises(sqlite3.OperationalError):
            retriever.search("moving flood water", mode=mode)
    finally:
        retriever.close()
