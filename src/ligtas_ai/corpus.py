"""Load page-aware corpus fixtures without requiring network access."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Iterable

from .models import CorpusChunk, SourceDocument
from .text import split_sentences


@dataclass(slots=True)
class CorpusBundle:
    documents: list[SourceDocument]
    chunks: list[CorpusChunk]
    version: str
    origin: str


def _as_tags(value: Any) -> tuple[str, ...]:
    if isinstance(value, str):
        value = re.split(r"[,;|]", value)
    if not isinstance(value, (list, tuple, set)):
        return ()
    return tuple(sorted({str(item).strip().lower() for item in value if str(item).strip()}))


def _pick(record: dict[str, Any], *names: str, default: Any = "") -> Any:
    for name in names:
        if name in record and record[name] not in (None, ""):
            return record[name]
    return default


def _stable_id(prefix: str, value: str) -> str:
    return f"{prefix}-{hashlib.sha256(value.encode('utf-8')).hexdigest()[:12]}"


def _source_from_record(record: dict[str, Any]) -> SourceDocument:
    title = str(_pick(record, "title", "document_title", "name", default="Untitled source"))
    agency = str(_pick(record, "agency", "publisher", "organization", default="Official source"))
    url = str(_pick(record, "url", "source_url", "web_url"))
    source_id = str(_pick(record, "id", "source_id", "document_id"))
    if not source_id:
        source_id = _stable_id("source", f"{agency}|{title}|{url}")
    return SourceDocument(
        id=source_id,
        agency=agency,
        title=title,
        url=url,
        published_date=str(_pick(record, "published_date", "publication_date", "date_published")),
        accessed_date=str(_pick(record, "accessed_date", "date_accessed", "retrieved_date")),
        license=str(
            _pick(
                record,
                "license",
                "rights",
                default="Official public information; verify source terms",
            )
        ),
        checksum=str(_pick(record, "checksum", "sha256")),
        checksum_status=str(_pick(record, "checksum_status", default="unverified")),
        hazard_tags=_as_tags(_pick(record, "hazard_tags", "hazards", "tags", default=[])),
    )


def _chunk_from_record(record: dict[str, Any], source: SourceDocument, ordinal: int) -> CorpusChunk:
    text = str(_pick(record, "text", "content", "excerpt", "passage")).strip()
    page = str(_pick(record, "page", "page_number", "page_label", default="N/A"))
    section = str(_pick(record, "section", "heading", "section_title", default="General guidance"))
    chunk_id = str(_pick(record, "id", "chunk_id", "evidence_id"))
    if not chunk_id:
        chunk_id = _stable_id("chunk", f"{source.id}|{page}|{section}|{ordinal}|{text}")
    return CorpusChunk(
        id=chunk_id,
        document_id=source.id,
        page=page,
        section=section,
        text=text,
        hazard_tags=_as_tags(
            _pick(record, "hazard_tags", "hazards", "tags", default=source.hazard_tags)
        ),
        text_type=str(_pick(record, "text_type", "evidence_type", default="source_extract")),
    )


def _chunk_long_text(
    text: str,
    source: SourceDocument,
    *,
    page: str = "N/A",
    section: str = "General guidance",
    start_ordinal: int = 0,
    min_words: int = 120,
    target_words: int = 180,
    max_words: int = 220,
) -> list[CorpusChunk]:
    """Create 120-220 word sentence-aware chunks with one-sentence overlap."""

    text = " ".join(text.split())
    if not text:
        return []
    sentences = split_sentences(text) or [text]
    units: list[str] = []
    for sentence in sentences:
        words = sentence.split()
        if len(words) <= max_words:
            units.append(sentence)
        else:
            units.extend(
                " ".join(words[start:start + max_words])
                for start in range(0, len(words), max_words)
            )
    groups: list[list[str]] = []
    current: list[str] = []
    current_words = 0
    for sentence in units:
        sentence_words = len(sentence.split())
        if current and current_words >= min_words and current_words + sentence_words > target_words:
            groups.append(current)
            current = current[-1:]
            current_words = sum(len(item.split()) for item in current)
        if current and current_words + sentence_words > max_words:
            groups.append(current)
            current = []
            current_words = 0
        current.append(sentence)
        current_words += sentence_words
    if current and (not groups or current != groups[-1][-1:]):
        groups.append(current)

    chunks: list[CorpusChunk] = []
    for offset, group in enumerate(groups):
        value = " ".join(group)
        chunks.append(
            _chunk_from_record(
                {"text": value, "page": page, "section": section},
                source,
                start_ordinal + offset,
            )
        )
    return chunks


def _heading_sections(value: str, fallback: str) -> list[tuple[str, str]]:
    """Extract conservative heading/body sections from page-like plain text."""

    sections: list[tuple[str, str]] = []
    heading = fallback
    buffer: list[str] = []
    for raw_line in value.splitlines():
        line = " ".join(raw_line.split())
        if not line:
            continue
        is_heading = (
            (line.isupper() and 3 <= len(line) <= 120)
            or bool(re.match(r"^(?:\d+(?:\.\d+)*|[IVXLC]+)[.)]?\s+[A-Z][^.!?]{2,100}$", line))
            or bool(re.match(r"^#{1,6}\s+", line))
        )
        if is_heading:
            if buffer:
                sections.append((heading, " ".join(buffer)))
                buffer = []
            heading = line.lstrip("# ")
        else:
            buffer.append(line)
    if buffer:
        sections.append((heading, " ".join(buffer)))
    return sections or [(fallback, " ".join(value.split()))]


class _EvidenceHTMLParser(HTMLParser):
    """Collect visible paragraph/list text with its current heading path."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[tuple[str, str]] = []
        self._headings = [""] * 6
        self._capture_tag: str | None = None
        self._capture_level: int | None = None
        self._buffer: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "noscript", "svg", "nav", "footer", "form"}:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in {"p", "li", "td", "blockquote"} or re.fullmatch(r"h[1-6]", tag):
            self._capture_tag = tag
            self._capture_level = int(tag[1]) if tag.startswith("h") else None
            self._buffer = []
        elif tag == "br" and self._capture_tag:
            self._buffer.append(" ")

    def handle_data(self, data: str) -> None:
        if not self._skip_depth and self._capture_tag:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style", "noscript", "svg", "nav", "footer", "form"}:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth or tag != self._capture_tag:
            return
        text = " ".join("".join(self._buffer).split())
        if self._capture_level is not None:
            level = self._capture_level - 1
            self._headings[level] = text
            for index in range(level + 1, len(self._headings)):
                self._headings[index] = ""
        elif len(text) >= 12:
            path = " > ".join(value for value in self._headings if value) or "Web page"
            self.blocks.append((path, text))
        self._capture_tag = None
        self._capture_level = None
        self._buffer = []


def _read_local_document(path: Path, source: SourceDocument) -> list[CorpusChunk]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader  # type: ignore[import-not-found]
        except ImportError:
            return []
        chunks: list[CorpusChunk] = []
        reader = PdfReader(str(path))
        for page_number, page in enumerate(reader.pages, start=1):
            value = page.extract_text() or ""
            for section, section_text in _heading_sections(value, f"Page {page_number}"):
                chunks.extend(
                    _chunk_long_text(
                        section_text,
                        source,
                        page=str(page_number),
                        section=section,
                        start_ordinal=len(chunks),
                    )
                )
        return chunks

    if suffix in {".html", ".htm"}:
        parser = _EvidenceHTMLParser()
        parser.feed(path.read_text(encoding="utf-8-sig", errors="replace"))
        grouped: list[tuple[str, list[str]]] = []
        for section, block in parser.blocks:
            if grouped and grouped[-1][0] == section:
                grouped[-1][1].append(block)
            else:
                grouped.append((section, [block]))
        chunks: list[CorpusChunk] = []
        for section, blocks in grouped:
            chunks.extend(
                _chunk_long_text(
                    " ".join(blocks),
                    source,
                    page="Web page",
                    section=section,
                    start_ordinal=len(chunks),
                )
            )
        return chunks

    if suffix in {".json", ".jsonl"}:
        if suffix == ".jsonl":
            records = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
        else:
            payload = json.loads(path.read_text(encoding="utf-8-sig"))
            records = payload if isinstance(payload, list) else payload.get("chunks", payload.get("pages", []))
        return [
            _chunk_from_record(item, source, ordinal)
            for ordinal, item in enumerate(records)
            if isinstance(item, dict) and str(_pick(item, "text", "content", "excerpt")).strip()
        ]

    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    chunks: list[CorpusChunk] = []
    heading = "General guidance"
    for page_number, page_text in enumerate(raw.split("\f"), start=1):
        buffer: list[str] = []
        for line in page_text.splitlines():
            stripped = line.strip()
            is_heading = bool(re.match(r"^#{1,6}\s+", stripped)) or (
                stripped.isupper() and 3 <= len(stripped) <= 100
            )
            if is_heading:
                if buffer:
                    chunks.extend(
                        _chunk_long_text(
                            " ".join(buffer),
                            source,
                            page=str(page_number),
                            section=heading,
                            start_ordinal=len(chunks),
                        )
                    )
                    buffer = []
                heading = stripped.lstrip("# ").strip()
            elif stripped:
                buffer.append(stripped)
        if buffer:
            chunks.extend(
                _chunk_long_text(
                    " ".join(buffer),
                    source,
                    page=str(page_number),
                    section=heading,
                    start_ordinal=len(chunks),
                )
            )
    return chunks


def _records_from_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            row = json.loads(line)
            if isinstance(row, dict):
                rows.append(row)
    return rows


def _load_path(path: Path) -> CorpusBundle | None:
    if path.suffix.lower() == ".jsonl":
        rows = _records_from_jsonl(path)
        payload: dict[str, Any] = {"chunks": rows}
    else:
        loaded = json.loads(path.read_text(encoding="utf-8-sig"))
        payload = loaded if isinstance(loaded, dict) else {"documents": loaded}

    document_rows = payload.get("documents", payload.get("sources", payload.get("corpus", [])))
    chunk_rows = payload.get("chunks", payload.get("passages", payload.get("evidence", [])))
    if not isinstance(document_rows, list):
        document_rows = []
    if not isinstance(chunk_rows, list):
        chunk_rows = []

    documents: dict[str, SourceDocument] = {}
    chunks: list[CorpusChunk] = []
    base_dir = path.parent

    for record in document_rows:
        if not isinstance(record, dict):
            continue
        source = _source_from_record(record)
        documents[source.id] = source
        embedded = record.get("chunks", record.get("pages", []))
        if isinstance(embedded, list):
            for ordinal, item in enumerate(embedded):
                if isinstance(item, str):
                    item = {"text": item, "page": ordinal + 1}
                if isinstance(item, dict) and str(_pick(item, "text", "content", "excerpt")).strip():
                    chunks.append(_chunk_from_record(item, source, len(chunks)))
        direct_text = str(_pick(record, "text", "content"))
        if direct_text:
            chunks.extend(_chunk_long_text(direct_text, source, start_ordinal=len(chunks)))
        local_name = str(_pick(record, "local_path", "file", "text_path", "pdf_path"))
        if local_name:
            local_path = (base_dir / local_name).resolve()
            if not local_path.is_file():
                project_relative = (Path(__file__).resolve().parents[2] / local_name).resolve()
                if project_relative.is_file():
                    local_path = project_relative
            if local_path.is_file():
                if not source.checksum:
                    source.checksum = hashlib.sha256(local_path.read_bytes()).hexdigest()
                chunks.extend(_read_local_document(local_path, source))

    for ordinal, record in enumerate(chunk_rows):
        if not isinstance(record, dict):
            continue
        source_id = str(_pick(record, "document_id", "source_id", "source"))
        source = documents.get(source_id)
        if source is None:
            source = _source_from_record(record)
            if source_id:
                source.id = source_id
            documents[source.id] = source
        if str(_pick(record, "text", "content", "excerpt", "passage")).strip():
            chunks.append(_chunk_from_record(record, source, ordinal))

    # A source-only manifest can point to a sibling extracted chunks file.
    if documents and not chunks:
        for sibling_name in ("chunks.jsonl", "passages.jsonl", "evidence.jsonl"):
            sibling = base_dir / sibling_name
            if sibling.is_file() and sibling != path:
                for ordinal, record in enumerate(_records_from_jsonl(sibling)):
                    source_id = str(_pick(record, "document_id", "source_id", "source"))
                    source = documents.get(source_id)
                    if source and str(_pick(record, "text", "content", "excerpt", "passage")).strip():
                        chunks.append(_chunk_from_record(record, source, ordinal))

    chunks = [chunk for chunk in chunks if chunk.document_id in documents and chunk.text.strip()]
    if not documents or not chunks:
        return None
    version = str(payload.get("corpus_version", payload.get("version", "")))
    if not version:
        digest = hashlib.sha256("|".join(sorted(chunk.id for chunk in chunks)).encode()).hexdigest()[:12]
        version = f"local-{digest}"
    return CorpusBundle(list(documents.values()), chunks, version, str(path))


def _candidate_paths(data_dir: Path) -> Iterable[Path]:
    relative_names = (
        "processed/corpus.json",
        "processed/chunks.jsonl",
        "sample_corpus/corpus.json",
        "sample_corpus/manifest.json",
        "sample_corpus/chunks.jsonl",
        "sources/manifest.verified.json",
        "sources/manifest.json",
        "corpus/corpus.json",
        "corpus/manifest.json",
        "corpus/chunks.jsonl",
        "source_manifest.json",
        "sources.json",
        "manifest.json",
        "corpus.json",
        "chunks.jsonl",
    )
    seen: set[Path] = set()
    for name in relative_names:
        candidate = data_dir / name
        if candidate not in seen:
            seen.add(candidate)
            yield candidate


def load_corpus(data_dir: Path, *, allow_builtin: bool = True) -> CorpusBundle:
    """Load the first valid local corpus, falling back to a tiny offline fixture."""

    for candidate in _candidate_paths(data_dir):
        if candidate.is_file():
            try:
                bundle = _load_path(candidate)
            except (OSError, ValueError, json.JSONDecodeError):
                continue
            if bundle is not None:
                return bundle
    if allow_builtin:
        return builtin_sample_corpus()
    raise FileNotFoundError(f"No valid corpus manifest or chunks found below {data_dir}")


def builtin_sample_corpus() -> CorpusBundle:
    """Small deterministic fixture used for tests and first offline startup.

    It is deliberately labelled as a sample. Production evaluation must ingest
    the checksum-pinned research corpus instead.
    """

    rows = [
        {
            "id": "pagasa-flood-sample",
            "agency": "DOST-PAGASA",
            "title": "Floods: Learning Tools (demo paraphrase)",
            "url": "https://www.pagasa.dost.gov.ph/learning-tools/floods",
            "hazards": ["flood"],
            "section": "Flood safety",
            "text": "Before a flood, know the flood warning system in your community and prepare emergency supplies. During flooding, avoid walking or driving through moving water and follow evacuation instructions from local authorities.",
        },
        {
            "id": "pagasa-typhoon-sample",
            "agency": "DOST-PAGASA",
            "title": "Tropical Cyclone Preparedness (demo paraphrase)",
            "url": "https://www.pagasa.dost.gov.ph/information/about-tropical-cyclone",
            "hazards": ["typhoon"],
            "section": "Before a tropical cyclone",
            "text": "Monitor official PAGASA tropical cyclone bulletins. Secure loose outdoor objects, prepare a family emergency kit, and evacuate when instructed by local authorities.",
        },
        {
            "id": "phivolcs-earthquake-sample",
            "agency": "DOST-PHIVOLCS",
            "title": "Earthquake Preparedness (demo paraphrase)",
            "url": "https://www.phivolcs.dost.gov.ph/index.php/earthquake/earthquake-preparedness",
            "hazards": ["earthquake"],
            "section": "During an earthquake",
            "text": "When strong shaking starts, Drop, Cover, and Hold On. Stay away from glass, windows, and objects that may fall; after the shaking, expect aftershocks and check for hazards.",
        },
        {
            "id": "phivolcs-tsunami-sample",
            "agency": "DOST-PHIVOLCS",
            "title": "Tsunami Preparedness (demo paraphrase)",
            "url": "https://www.phivolcs.dost.gov.ph/index.php/tsunami/introduction-to-tsunami",
            "hazards": ["tsunami"],
            "section": "Natural warning signs",
            "text": "Strong coastal ground shaking, a sudden change in sea level, or an unusual roaring sound can be natural tsunami warning signs. Move immediately to higher ground or farther inland and follow official instructions.",
        },
        {
            "id": "phivolcs-volcano-sample",
            "agency": "DOST-PHIVOLCS",
            "title": "Volcano and Ashfall Preparedness (demo paraphrase)",
            "url": "https://www.phivolcs.dost.gov.ph/index.php/volcano-hazard/volcano-preparedness",
            "hazards": ["volcano", "ashfall"],
            "section": "During ashfall",
            "text": "Follow PHIVOLCS bulletins and local evacuation orders. During ashfall, stay indoors when possible, close doors and windows, and protect the nose and mouth from ash.",
        },
        {
            "id": "mgb-landslide-sample",
            "agency": "DENR-MGB",
            "title": "Landslide Preparedness (demo paraphrase)",
            "url": "https://www.mgb.gov.ph/",
            "hazards": ["landslide"],
            "section": "Warning signs",
            "text": "New ground cracks, tilting trees, and unusual movement of soil may indicate slope instability. Leave the threatened area when advised and report warning signs to local authorities.",
        },
        {
            "id": "ndrrmc-family-plan-sample",
            "agency": "NDRRMC",
            "title": "Family Disaster Preparedness (demo paraphrase)",
            "url": "https://ndrrmc.gov.ph/",
            "hazards": ["general preparedness"],
            "section": "Emergency planning",
            "text": "Make a family communication and evacuation plan before an emergency. Keep water, non-perishable food, a flashlight, a battery-powered radio, essential medicines, and important contact information in an emergency kit.",
        },
    ]
    documents: list[SourceDocument] = []
    chunks: list[CorpusChunk] = []
    for ordinal, row in enumerate(rows):
        source = _source_from_record(
            {
                **row,
                "accessed_date": "2026-07-15",
                "license": "Researcher-authored demo paraphrase; verify against linked official source",
            }
        )
        source.checksum = hashlib.sha256(row["text"].encode("utf-8")).hexdigest()
        documents.append(source)
        chunks.append(
            _chunk_from_record(
                {
                    "id": f"{source.id}-p1-c1",
                    "text": row["text"],
                    "page": "Web page",
                    "section": row["section"],
                    "hazards": row["hazards"],
                    "text_type": "researcher_authored_paraphrase",
                },
                source,
                ordinal,
            )
        )
    return CorpusBundle(documents, chunks, "builtin-sample-v1", "package fallback")
