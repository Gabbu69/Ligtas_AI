"""Application service: safety routing, retrieval, refusal, and evidence answers."""

from __future__ import annotations

import time
from dataclasses import dataclass

from .answerability import AnswerabilityGate, AnswerabilityResult
from .config import Settings
from .corpus import CorpusBundle, load_corpus
from .diagnostics import collect_command_center
from .language import detect_language
from .models import (
    CitationResponse,
    CommandCenterResponse,
    HealthResponse,
    QueryRequest,
    QueryResponse,
    RetrievalHit,
    SourceResponse,
    SourcesResponse,
    SystemContextResponse,
)
from .retrieval import HybridRetriever
from .safety import classify_safety, safety_message
from .text import explicit_hazard_tags, split_sentences, token_coverage


ABSTENTIONS = {
    "en": "I don't have enough support in the verified offline sources to answer that safely. Try asking about general disaster preparedness, or check a current official agency advisory.",
    "fil": "Kulang ang suporta sa beripikadong offline sources para masagot ko ito nang ligtas. Subukang magtanong tungkol sa pangkalahatang disaster preparedness o tingnan ang kasalukuyang opisyal na abiso.",
    "taglish": "I don't have enough support sa verified offline sources para sagutin ito safely. Try asking about general disaster preparedness or check a current official advisory.",
}

INTRODUCTIONS = {
    "en": "The verified offline sources state:",
    "fil": "Ayon sa beripikadong offline sources:",
    "taglish": "Based sa verified offline sources:",
}

PARAPHRASE_INTRODUCTIONS = {
    "en": "The offline research fixture indicates (paraphrased; verify the official source):",
    "fil": "Ayon sa offline research fixture (paraphrase ito; beripikahin sa opisyal na source):",
    "taglish": "Based sa offline research fixture (paraphrased; verify the official source):",
}


@dataclass(slots=True)
class QueryTrace:
    response: QueryResponse
    ranked_evidence_ids: list[str]
    answerability: AnswerabilityResult | None


class LigtasService:
    def __init__(
        self,
        settings: Settings,
        *,
        corpus: CorpusBundle | None = None,
        retriever: HybridRetriever | None = None,
    ) -> None:
        self.settings = settings
        self.corpus = corpus or load_corpus(
            settings.data_dir,
            allow_builtin=not settings.strict_research,
        )
        self.retriever = retriever or HybridRetriever(
            self.corpus, settings.index_path, settings.model_dir
        )
        self.gate = AnswerabilityGate(
            settings.answerability_model, settings.answer_threshold
        )
        self.gate.validate_context(
            corpus_version=self.corpus.version,
            dense_backend=self.retriever.dense_backend,
            dense_model_sha256=self.retriever.dense_model_sha256,
            require_final=settings.strict_research,
        )
        if settings.strict_research:
            self._validate_strict_research_context()

    def _validate_strict_research_context(self) -> None:
        """Reject every development fallback in a final research run."""

        errors: list[str] = []
        if self.settings.expected_corpus_version and (
            self.corpus.version != self.settings.expected_corpus_version
        ):
            errors.append("corpus version does not match LIGTAS_EXPECTED_CORPUS_VERSION")
        if self.corpus.version.startswith(("sample-", "builtin-")):
            errors.append("sample/builtin corpus is not allowed")
        if not all(chunk.text_type == "source_extract" for chunk in self.corpus.chunks):
            errors.append("every final chunk must be an exact source_extract")
        if not 25 <= len(self.corpus.documents) <= 50:
            errors.append("final corpus must contain 25-50 verified documents")
        observed_hazards: set[str] = set()
        for source in self.corpus.documents:
            for value in source.hazard_tags:
                hazard = value.strip().lower()
                if hazard.startswith("volcan"):
                    hazard = "volcano"
                elif hazard in {"general", "preparedness", "all_hazards"}:
                    hazard = "general_preparedness"
                observed_hazards.add(hazard)
        required_hazards = {
            "typhoon",
            "flood",
            "earthquake",
            "tsunami",
            "volcano",
            "landslide",
            "general_preparedness",
        }
        missing_hazards = sorted(required_hazards - observed_hazards)
        if missing_hazards:
            errors.append("missing final hazard coverage: " + ", ".join(missing_hazards))
        if self.retriever.dense_backend != "multilingual-e5-small-onnx":
            errors.append("quantized multilingual-e5-small ONNX is required")
        model_hash = self.retriever.dense_model_sha256
        if len(model_hash) != 64 or any(character not in "0123456789abcdef" for character in model_hash):
            errors.append("a valid dense model SHA-256 is required")
        if not self.gate.compatible:
            errors.append(self.gate.disabled_reason or "answerability gate is incompatible")
        if errors:
            self.retriever.close()
            raise RuntimeError("Strict research startup refused: " + "; ".join(errors))

    def retrieve(self, question: str, mode: str | None = None) -> list[RetrievalHit]:
        selected_mode = mode or self.settings.retrieval_mode
        if selected_mode == "hybrid+gate":
            selected_mode = "hybrid"
        return self.retriever.search(
            question,
            mode=selected_mode,
            limit=self.settings.top_k,
        )

    def system_context(self) -> SystemContextResponse:
        source_extracts = all(
            chunk.text_type == "source_extract" for chunk in self.corpus.chunks
        )
        return SystemContextResponse(
            corpus_version=self.corpus.version,
            corpus_date=self._corpus_date(),
            evidence_status="source_extracts" if source_extracts else "research_fixture",
            dense_backend=self.retriever.dense_backend,
            gate_version=self.gate.model_version,
            gate_status=(self.gate.disabled_reason or self.gate.calibration_status),
            gate_calibrated=(
                self.gate.compatible
                and self.gate.calibration_status == "final_human_validated"
            ),
        )

    def query(
        self,
        request: QueryRequest,
        *,
        mode: str | None = None,
        apply_gate: bool = True,
    ) -> QueryResponse:
        return self.query_with_trace(request, mode=mode, apply_gate=apply_gate).response

    def query_with_trace(
        self,
        request: QueryRequest,
        *,
        mode: str | None = None,
        apply_gate: bool = True,
    ) -> QueryTrace:
        started = time.perf_counter()
        detected = detect_language(request.question)
        answer_language = detected if request.language == "auto" else request.language
        decision = classify_safety(request.question)
        if decision:
            response = QueryResponse(
                status="safety_redirect",
                answer=safety_message(decision, answer_language),
                detected_language=detected,
                citations=[],
                evidence_support=0.0,
                retrieval_mode="safety",
                latency_ms=self._elapsed(started),
                system_context=self.system_context(),
            )
            return QueryTrace(response, [], None)

        selected_mode = mode or self.settings.retrieval_mode
        retrieval_mode = "hybrid" if selected_mode == "hybrid+gate" else selected_mode
        hits = self.retrieve(request.question, selected_mode)
        answerability = self.gate.evaluate(hits)
        ranked_ids = [hit.chunk.id for hit in hits]
        if not hits or (apply_gate and not answerability.answerable):
            response = QueryResponse(
                status="abstained",
                answer=ABSTENTIONS[answer_language],
                detected_language=detected,
                citations=[],
                evidence_support=answerability.probability,
                retrieval_mode=retrieval_mode,
                latency_ms=self._elapsed(started),
                system_context=self.system_context(),
            )
            return QueryTrace(response, ranked_ids, answerability)

        answer, citations = self._evidence_answer(request.question, hits, answer_language)
        if not citations:
            response = QueryResponse(
                status="abstained",
                answer=ABSTENTIONS[answer_language],
                detected_language=detected,
                citations=[],
                evidence_support=answerability.probability,
                retrieval_mode=retrieval_mode,
                latency_ms=self._elapsed(started),
                system_context=self.system_context(),
            )
        else:
            response = QueryResponse(
                status="answered",
                answer=answer,
                detected_language=detected,
                citations=citations,
                evidence_support=answerability.probability,
                retrieval_mode=retrieval_mode,
                latency_ms=self._elapsed(started),
                system_context=self.system_context(),
            )
        return QueryTrace(response, ranked_ids, answerability)

    @staticmethod
    def _elapsed(started: float) -> float:
        return round((time.perf_counter() - started) * 1000.0, 3)

    @staticmethod
    def _evidence_answer(
        question: str, hits: list[RetrievalHit], language: str
    ) -> tuple[str, list[CitationResponse]]:
        hazards = explicit_hazard_tags(question)
        if hazards:
            hits = [
                hit
                for hit in hits
                if hazards.intersection(hit.chunk.hazard_tags or hit.source.hazard_tags)
            ]
            if not hits:
                return "", []
        candidates: list[tuple[float, int, str, RetrievalHit]] = []
        for hit_index, hit in enumerate(hits[:3]):
            sentences = split_sentences(hit.chunk.text) or [hit.chunk.text.strip()]
            for sentence_index, sentence in enumerate(sentences):
                relevance = token_coverage(question, sentence) + (hit.score * 0.15)
                candidates.append((relevance, -(hit_index * 10 + sentence_index), sentence, hit))
        candidates.sort(key=lambda item: (-item[0], -item[1], item[2]))

        chosen: list[tuple[str, RetrievalHit]] = []
        seen: set[str] = set()
        seen_chunks: set[str] = set()
        for relevance, _, sentence, hit in candidates:
            normalized = " ".join(sentence.split())
            if (
                len(normalized) < 12
                or normalized.lower() in seen
                or hit.chunk.id in seen_chunks
            ):
                continue
            if chosen and hit.chunk.id != chosen[0][1].chunk.id and relevance < 0.25:
                continue
            seen.add(normalized.lower())
            seen_chunks.add(hit.chunk.id)
            chosen.append((normalized, hit))
            if len(chosen) == 2:
                break

        citations = [
            CitationResponse(
                evidence_id=hit.chunk.id,
                source_id=hit.source.id,
                agency=hit.source.agency,
                title=hit.source.title,
                page=hit.chunk.page,
                section=hit.chunk.section,
                url=hit.source.url,
                excerpt=sentence,
                published_date=hit.source.published_date,
                accessed_date=hit.source.accessed_date,
                checksum=hit.source.checksum,
                checksum_status=hit.source.checksum_status,
                hazard_tags=list(hit.chunk.hazard_tags or hit.source.hazard_tags),
                evidence_type=hit.chunk.text_type,
            )
            for sentence, hit in chosen
        ]
        bullets = "\n".join(f"- {sentence}" for sentence, _ in chosen)
        paraphrased = any(hit.chunk.text_type != "source_extract" for _, hit in chosen)
        introduction = PARAPHRASE_INTRODUCTIONS[language] if paraphrased else INTRODUCTIONS[language]
        return f"{introduction}\n{bullets}", citations

    def sources(self) -> SourcesResponse:
        sources = [
            SourceResponse(
                id=source.id,
                agency=source.agency,
                title=source.title,
                url=source.url,
                published_date=source.published_date,
                accessed_date=source.accessed_date,
                license=source.license,
                checksum=source.checksum,
                checksum_status=source.checksum_status,
                hazard_tags=list(source.hazard_tags),
            )
            for source in sorted(self.corpus.documents, key=lambda item: (item.agency, item.title))
        ]
        return SourcesResponse(
            corpus_version=self.corpus.version,
            count=len(sources),
            sources=sources,
        )

    def health(self) -> HealthResponse:
        ready = bool(self.corpus.documents and self.corpus.chunks)
        source_extracts = all(
            chunk.text_type == "source_extract" for chunk in self.corpus.chunks
        )
        healthy = ready and self.gate.compatible
        return HealthResponse(
            status="ready" if healthy else "degraded",
            offline_ready=healthy,
            corpus_version=self.corpus.version,
            source_count=len(self.corpus.documents),
            chunk_count=len(self.corpus.chunks),
            retrieval_mode=self.settings.retrieval_mode,
            dense_backend=self.retriever.dense_backend,
            dense_model_sha256=self.retriever.dense_model_sha256,
            gate_version=self.gate.model_version,
            gate_compatible=self.gate.compatible,
            gate_status=(self.gate.disabled_reason or self.gate.calibration_status),
            answer_threshold=self.gate.threshold,
            evidence_status="source_extracts" if source_extracts else "research_fixture",
            corpus_origin=self.corpus.origin,
            corpus_date=self._corpus_date(),
            strict_research=self.settings.strict_research,
            index_path=self.settings.index_path.name,
            runtime_profile=(
                "hosted_demo" if self.settings.runtime_profile == "hosted_demo" else "local"
            ),
        )

    def command_center(self) -> CommandCenterResponse:
        hazards = (
            tag
            for chunk in self.corpus.chunks
            for tag in (chunk.hazard_tags or self._source_hazards(chunk.document_id))
        )
        return collect_command_center(self.settings, self.health(), hazards)

    def _source_hazards(self, document_id: str) -> tuple[str, ...]:
        for source in self.corpus.documents:
            if source.id == document_id:
                return source.hazard_tags
        return ()

    def _corpus_date(self) -> str:
        return max(
            (source.accessed_date for source in self.corpus.documents if source.accessed_date),
            default="not-recorded",
        )

    def close(self) -> None:
        self.retriever.close()
