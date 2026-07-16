"""SQLite BM25, optional ONNX embeddings, hashing fallback, and RRF fusion."""

from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
import sys
import threading
from array import array
from collections import Counter
from pathlib import Path
from typing import Protocol, Sequence

from .corpus import CorpusBundle
from .models import CorpusChunk, RetrievalHit, SourceDocument
from .text import normalize_text, token_coverage, tokens


class TextEncoder(Protocol):
    name: str
    model_sha256: str

    def encode(self, values: Sequence[str]) -> list[list[float]]: ...


class HashingEncoder:
    """Small deterministic semantic-ish encoder for tests and offline fallback.

    Canonical multilingual concepts and hashed token/character n-grams provide
    useful similarity without downloading a model. It is a documented fallback,
    never presented as the experimental E5 system.
    """

    name = "hashing-fallback"
    model_sha256 = hashlib.sha256(b"LIGTAS-AI deterministic hashing fallback v1").hexdigest()

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    @staticmethod
    def _hash(feature: str) -> tuple[int, float]:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "little")
        return value, 1.0 if value & 1 else -1.0

    def _features(self, value: str) -> Counter[str]:
        words = tokens(value)
        features: Counter[str] = Counter(f"w:{word}" for word in words)
        features.update(f"b:{left}_{right}" for left, right in zip(words, words[1:]))
        # Character n-grams help with inflections and small misspellings while
        # keeping computation bounded on the target 4 GB machine.
        for word in words:
            padded = f"^{word}$"
            features.update(f"c:{padded[index:index + 3]}" for index in range(max(0, len(padded) - 2)))
        return features

    def encode(self, values: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for value in values:
            vector = [0.0] * self.dimensions
            for feature, count in self._features(value).items():
                hashed, sign = self._hash(feature)
                weight = (1.0 + math.log(count)) * sign
                vector[hashed % self.dimensions] += weight
            norm = math.sqrt(sum(item * item for item in vector)) or 1.0
            vectors.append([item / norm for item in vector])
        return vectors


class OnnxE5Encoder:
    """Optional quantized multilingual-e5 ONNX encoder loaded only on request."""

    name = "multilingual-e5-small-onnx"

    def __init__(self, model_dir: Path, max_length: int = 256) -> None:
        import numpy as np  # type: ignore[import-not-found]
        import onnxruntime as ort  # type: ignore[import-not-found]
        from tokenizers import Tokenizer  # type: ignore[import-not-found]

        model_candidates = (
            model_dir / "model_quantized.onnx",
            model_dir / "model_int8.onnx",
            model_dir / "model.int8.onnx",
            model_dir / "model.onnx",
        )
        model_path = next((path for path in model_candidates if path.is_file()), None)
        tokenizer_path = model_dir / "tokenizer.json"
        if model_path is None or not tokenizer_path.is_file():
            raise FileNotFoundError("ONNX model and tokenizer.json were not found")
        digest = hashlib.sha256()
        with model_path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        self.model_sha256 = digest.hexdigest()
        self._np = np
        self._session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        self._tokenizer = Tokenizer.from_file(str(tokenizer_path))
        self._tokenizer.enable_truncation(max_length=max_length)
        pad_token = next(
            (token for token in ("<pad>", "[PAD]", "<PAD>") if self._tokenizer.token_to_id(token) is not None),
            "[PAD]",
        )
        pad_id = self._tokenizer.token_to_id(pad_token)
        self._tokenizer.enable_padding(
            pad_id=pad_id if pad_id is not None else 0,
            pad_token=pad_token,
        )
        self._input_names = {item.name for item in self._session.get_inputs()}

    def encode(self, values: Sequence[str]) -> list[list[float]]:
        if not values:
            return []
        np = self._np
        encodings = self._tokenizer.encode_batch(list(values))
        ids = np.asarray([item.ids for item in encodings], dtype=np.int64)
        mask = np.asarray([item.attention_mask for item in encodings], dtype=np.int64)
        inputs = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self._input_names:
            inputs["token_type_ids"] = np.zeros_like(ids)
        outputs = self._session.run(None, {key: value for key, value in inputs.items() if key in self._input_names})
        hidden = outputs[0]
        if hidden.ndim == 3:
            expanded = mask[..., None]
            pooled = (hidden * expanded).sum(axis=1) / np.clip(expanded.sum(axis=1), 1, None)
        else:
            pooled = hidden
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        pooled = pooled / np.clip(norms, 1e-12, None)
        return pooled.astype(np.float32).tolist()


def create_dense_encoder(model_dir: Path | None) -> TextEncoder:
    if model_dir and model_dir.is_dir():
        try:
            return OnnxE5Encoder(model_dir)
        except (ImportError, OSError, RuntimeError, ValueError):
            pass
    return HashingEncoder()


def cosine(left: Sequence[float], right: Sequence[float]) -> float:
    return sum(a * b for a, b in zip(left, right))


class SQLiteBM25Index:
    """Persistent FTS5 index, rebuilt when the pinned corpus version changes."""

    def __init__(self, path: Path, corpus: CorpusBundle) -> None:
        self.path = path
        self.corpus = corpus
        self._lock = threading.RLock()
        self._connection = self._open_resilient()
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(self.path), check_same_thread=False, timeout=10)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=DELETE")
            connection.execute("PRAGMA synchronous=NORMAL")
            return connection
        except Exception:
            # A malformed database can fail while applying the first PRAGMA.
            # Close that partially initialized handle so Windows releases the
            # file before the resilient-open path replaces the corrupt index.
            connection.close()
            raise

    def _open_resilient(self) -> sqlite3.Connection:
        connection: sqlite3.Connection | None = None
        try:
            connection = self._connect()
            result = connection.execute("PRAGMA quick_check").fetchone()
            if result is None or str(result[0]).lower() != "ok":
                raise sqlite3.DatabaseError("SQLite quick_check did not return ok")
            return connection
        except sqlite3.DatabaseError:
            if connection is not None:
                connection.close()
            for suffix in ("", "-journal", "-shm", "-wal"):
                candidate = self.path.with_name(self.path.name + suffix)
                try:
                    candidate.unlink(missing_ok=True)
                except OSError as exc:
                    raise sqlite3.DatabaseError(
                        f"Could not replace corrupt SQLite index: {candidate}"
                    ) from exc
            return self._connect()

    def _initialize(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            agency TEXT NOT NULL,
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            published_date TEXT NOT NULL,
            accessed_date TEXT NOT NULL,
            license TEXT NOT NULL,
            checksum TEXT NOT NULL,
            checksum_status TEXT NOT NULL DEFAULT 'unverified',
            hazard_tags TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chunks (
            id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL REFERENCES documents(id),
            page TEXT NOT NULL,
            section TEXT NOT NULL,
            text TEXT NOT NULL,
            hazard_tags TEXT NOT NULL,
            text_type TEXT NOT NULL DEFAULT 'source_extract'
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
            chunk_id UNINDEXED,
            text,
            section,
            hazard_tags,
            tokenize='unicode61 remove_diacritics 2'
        );
        """
        with self._lock, self._connection:
            self._connection.executescript(schema)
            document_columns = {
                row[1] for row in self._connection.execute("PRAGMA table_info(documents)")
            }
            if "checksum_status" not in document_columns:
                self._connection.execute(
                    "ALTER TABLE documents ADD COLUMN checksum_status TEXT NOT NULL DEFAULT 'unverified'"
                )
            chunk_columns = {
                row[1] for row in self._connection.execute("PRAGMA table_info(chunks)").fetchall()
            }
            if "text_type" not in chunk_columns:
                self._connection.execute(
                    "ALTER TABLE chunks ADD COLUMN text_type TEXT NOT NULL DEFAULT 'source_extract'"
                )
            current = self._connection.execute(
                "SELECT value FROM metadata WHERE key='corpus_version'"
            ).fetchone()
            current_fingerprint = self._connection.execute(
                "SELECT value FROM metadata WHERE key='corpus_fingerprint'"
            ).fetchone()
            count = self._connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            fts_count = self._connection.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0]
            expected_fingerprint = self._corpus_fingerprint(self.corpus)
            if (
                current is None
                or current[0] != self.corpus.version
                or current_fingerprint is None
                or current_fingerprint[0] != expected_fingerprint
                or count != len(self.corpus.chunks)
                or fts_count != len(self.corpus.chunks)
            ):
                self._rebuild()

    @staticmethod
    def _corpus_fingerprint(corpus: CorpusBundle) -> str:
        """Bind an FTS index to exact content, locations, and evidence type."""

        digest = hashlib.sha256()
        digest.update(corpus.version.encode("utf-8"))
        for chunk in corpus.chunks:
            for value in (
                chunk.id,
                chunk.document_id,
                chunk.page,
                chunk.section,
                chunk.text,
                chunk.text_type,
            ):
                digest.update(str(value).encode("utf-8"))
                digest.update(b"\0")
        return digest.hexdigest()

    def _rebuild(self) -> None:
        self._connection.execute("DELETE FROM chunks_fts")
        self._connection.execute("DELETE FROM chunks")
        self._connection.execute("DELETE FROM documents")
        self._connection.executemany(
            """INSERT INTO documents
            (id, agency, title, url, published_date, accessed_date, license, checksum, checksum_status, hazard_tags)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    source.id,
                    source.agency,
                    source.title,
                    source.url,
                    source.published_date,
                    source.accessed_date,
                    source.license,
                    source.checksum,
                    source.checksum_status,
                    json.dumps(source.hazard_tags, ensure_ascii=False),
                )
                for source in self.corpus.documents
            ],
        )
        self._connection.executemany(
            "INSERT INTO chunks (id, document_id, page, section, text, hazard_tags, text_type) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    chunk.id,
                    chunk.document_id,
                    chunk.page,
                    chunk.section,
                    chunk.text,
                    json.dumps(chunk.hazard_tags, ensure_ascii=False),
                    chunk.text_type,
                )
                for chunk in self.corpus.chunks
            ],
        )
        self._connection.executemany(
            "INSERT INTO chunks_fts (chunk_id, text, section, hazard_tags) VALUES (?, ?, ?, ?)",
            [
                (chunk.id, chunk.text, chunk.section, " ".join(chunk.hazard_tags))
                for chunk in self.corpus.chunks
            ],
        )
        self._connection.execute(
            "INSERT OR REPLACE INTO metadata (key, value) VALUES ('corpus_version', ?)",
            (self.corpus.version,),
        )
        self._connection.execute(
            "INSERT OR REPLACE INTO metadata (key, value) VALUES ('corpus_fingerprint', ?)",
            (self._corpus_fingerprint(self.corpus),),
        )

    @staticmethod
    def _fts_query(question: str) -> str:
        # The registered BM25 baseline is deliberately plain lexical retrieval.
        # Hand-written cross-language aliases are not injected into this branch;
        # multilingual bridging is tested by the dense and hybrid conditions.
        terms = tokens(question, canonical=False)
        unique = list(dict.fromkeys(term for term in terms if term))[:30]
        return " OR ".join(f'"{term.replace(chr(34), chr(34) * 2)}"' for term in unique)

    def search(self, question: str, limit: int = 10) -> list[RetrievalHit]:
        query = self._fts_query(question)
        if not query:
            return []
        sql = """
        SELECT
            c.id AS chunk_id, c.document_id, c.page, c.section, c.text,
            c.hazard_tags AS chunk_hazards, c.text_type,
            d.agency, d.title, d.url, d.published_date, d.accessed_date,
            d.license, d.checksum, d.checksum_status, d.hazard_tags AS source_hazards,
            bm25(chunks_fts, 0.0, 1.0, 0.35, 0.25) AS bm25_value
        FROM chunks_fts
        JOIN chunks c ON c.id = chunks_fts.chunk_id
        JOIN documents d ON d.id = c.document_id
        WHERE chunks_fts MATCH ?
        ORDER BY bm25_value
        LIMIT ?
        """
        with self._lock:
            rows = self._connection.execute(sql, (query, limit)).fetchall()
        hits: list[RetrievalHit] = []
        for rank, row in enumerate(rows, start=1):
            chunk = CorpusChunk(
                id=row["chunk_id"],
                document_id=row["document_id"],
                page=row["page"],
                section=row["section"],
                text=row["text"],
                hazard_tags=tuple(json.loads(row["chunk_hazards"])),
                text_type=row["text_type"],
            )
            source = SourceDocument(
                id=row["document_id"],
                agency=row["agency"],
                title=row["title"],
                url=row["url"],
                published_date=row["published_date"],
                accessed_date=row["accessed_date"],
                license=row["license"],
                checksum=row["checksum"],
                checksum_status=row["checksum_status"],
                hazard_tags=tuple(json.loads(row["source_hazards"])),
            )
            coverage = token_coverage(
                question,
                f"{chunk.section} {chunk.text} {' '.join(chunk.hazard_tags)}",
                canonical=False,
            )
            hits.append(
                RetrievalHit(
                    chunk=chunk,
                    source=source,
                    score=coverage,
                    lexical_score=coverage,
                    lexical_rank=rank,
                )
            )
        return hits

    def close(self) -> None:
        with self._lock:
            self._connection.close()


class DenseIndex:
    def __init__(
        self,
        corpus: CorpusBundle,
        encoder: TextEncoder,
        cache_path: Path | None = None,
        batch_size: int = 16,
    ) -> None:
        self.corpus = corpus
        self.encoder = encoder
        self._documents = {source.id: source for source in corpus.documents}
        passages = [
            f"passage: {chunk.section}. {' '.join(chunk.hazard_tags)}. {chunk.text}"
            for chunk in corpus.chunks
        ]
        self._fingerprint = self._corpus_fingerprint(corpus)
        self._cache_path = cache_path
        cached = self._load_cache() if cache_path else None
        if cached is not None:
            self._vectors = cached
            return
        # Bounded batches avoid materializing the transformer's hidden states
        # for an entire multi-document corpus on a 4 GB machine.
        self._vectors: list[Sequence[float]] = []
        for start in range(0, len(passages), max(1, batch_size)):
            self._vectors.extend(
                array("f", vector)
                for vector in encoder.encode(passages[start:start + batch_size])
            )
        if cache_path:
            self._save_cache()

    @staticmethod
    def _corpus_fingerprint(corpus: CorpusBundle) -> str:
        digest = hashlib.sha256()
        digest.update(corpus.version.encode("utf-8"))
        for chunk in corpus.chunks:
            digest.update(chunk.id.encode("utf-8"))
            digest.update(b"\0")
            digest.update(chunk.text.encode("utf-8"))
            digest.update(b"\0")
        return digest.hexdigest()

    @property
    def _metadata_path(self) -> Path:
        assert self._cache_path is not None
        return self._cache_path.with_suffix(self._cache_path.suffix + ".json")

    @staticmethod
    def _file_sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()

    def _load_cache(self) -> list[Sequence[float]] | None:
        assert self._cache_path is not None
        if not self._cache_path.is_file() or not self._metadata_path.is_file():
            return None
        try:
            metadata = json.loads(self._metadata_path.read_text(encoding="utf-8"))
            dimension = int(metadata["dimension"])
            expected_count = len(self.corpus.chunks)
            if (
                metadata.get("corpus_fingerprint") != self._fingerprint
                or metadata.get("encoder") != self.encoder.name
                or metadata.get("model_sha256") != self.encoder.model_sha256
                or int(metadata.get("count", -1)) != expected_count
                or dimension <= 0
                or self._cache_path.stat().st_size != expected_count * dimension * 4
                or metadata.get("sha256") != self._file_sha256(self._cache_path)
            ):
                return None
            values = array("f")
            with self._cache_path.open("rb") as handle:
                values.fromfile(handle, expected_count * dimension)
            if sys.byteorder != "little":
                values.byteswap()
            return [
                values[index:index + dimension]
                for index in range(0, len(values), dimension)
            ]
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, EOFError):
            return None

    def _save_cache(self) -> None:
        assert self._cache_path is not None
        if not self._vectors:
            return
        dimension = len(self._vectors[0])
        if dimension <= 0 or any(len(vector) != dimension for vector in self._vectors):
            return
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._cache_path.with_suffix(self._cache_path.suffix + ".part")
        with temporary.open("wb") as handle:
            for vector in self._vectors:
                packed = array("f", vector)
                if sys.byteorder != "little":
                    packed.byteswap()
                packed.tofile(handle)
        os.replace(temporary, self._cache_path)
        metadata = {
            "schema_version": "1.0.0",
            "corpus_fingerprint": self._fingerprint,
            "encoder": self.encoder.name,
            "model_sha256": self.encoder.model_sha256,
            "count": len(self._vectors),
            "dimension": dimension,
            "sha256": self._file_sha256(self._cache_path),
        }
        temporary_metadata = self._metadata_path.with_suffix(
            self._metadata_path.suffix + ".part"
        )
        temporary_metadata.write_text(
            json.dumps(metadata, sort_keys=True) + "\n", encoding="utf-8"
        )
        os.replace(temporary_metadata, self._metadata_path)

    def search(self, question: str, limit: int = 10) -> list[RetrievalHit]:
        query_vector = self.encoder.encode([f"query: {question}"])[0]
        scored = [
            (max(0.0, cosine(query_vector, vector)), chunk)
            for vector, chunk in zip(self._vectors, self.corpus.chunks)
        ]
        scored.sort(key=lambda item: (-item[0], item[1].id))
        return [
            RetrievalHit(
                chunk=chunk,
                source=self._documents[chunk.document_id],
                score=score,
                dense_score=score,
                dense_rank=rank,
            )
            for rank, (score, chunk) in enumerate(scored[:limit], start=1)
        ]


class HybridRetriever:
    """Expose BM25, dense, and reciprocal-rank-fused retrieval modes."""

    def __init__(self, corpus: CorpusBundle, index_path: Path, model_dir: Path | None = None) -> None:
        self.corpus = corpus
        self.bm25 = SQLiteBM25Index(index_path, corpus)
        self.encoder = create_dense_encoder(model_dir)
        dense_cache = index_path.with_name(f"{index_path.stem}-dense.bin")
        self.dense = DenseIndex(corpus, self.encoder, dense_cache)

    @property
    def dense_backend(self) -> str:
        return self.encoder.name

    @property
    def dense_model_sha256(self) -> str:
        return self.encoder.model_sha256

    def search(self, question: str, *, mode: str = "hybrid", limit: int = 5) -> list[RetrievalHit]:
        if mode == "bm25":
            return self.bm25.search(question, limit)[:limit]
        if mode == "dense":
            return self.dense.search(question, limit)[:limit]

        # Preregistered hybrid candidate depth: top 50 from each branch before
        # reciprocal-rank fusion, independent of the displayed top-k.
        pool_size = 50
        lexical = self.bm25.search(question, pool_size)
        dense = self.dense.search(question, pool_size)
        merged: dict[str, RetrievalHit] = {}
        rrf_scores: dict[str, float] = {}
        constant = 60.0
        maximum = 2.0 / (constant + 1.0)

        for hit in lexical:
            merged[hit.chunk.id] = hit
            rrf_scores[hit.chunk.id] = rrf_scores.get(hit.chunk.id, 0.0) + 1.0 / (
                constant + (hit.lexical_rank or pool_size)
            )
        for hit in dense:
            existing = merged.get(hit.chunk.id)
            if existing:
                existing.dense_rank = hit.dense_rank
                existing.dense_score = hit.dense_score
            else:
                merged[hit.chunk.id] = hit
            rrf_scores[hit.chunk.id] = rrf_scores.get(hit.chunk.id, 0.0) + 1.0 / (
                constant + (hit.dense_rank or pool_size)
            )

        for chunk_id, hit in merged.items():
            hit.score = min(1.0, rrf_scores[chunk_id] / maximum)
        return sorted(
            merged.values(),
            key=lambda item: (-item.score, item.chunk.id),
        )[:limit]

    def close(self) -> None:
        self.bm25.close()
