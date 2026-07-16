# LIGTAS-AI Developer Manual

**Audience:** Researcher, adviser, replicators, and maintainers  
**Principle:** Reproducibility, provenance, and safety invariants take precedence over feature count

## 1. System overview

LIGTAS-AI is a local FastAPI application with server-rendered Jinja templates, vanilla JavaScript, SQLite metadata/FTS5 storage, and optional ONNX Runtime dense inference. The request path is:

1. validate question and requested language;
2. apply deterministic safety routing;
3. normalize the query without translating it;
4. retrieve BM25 and dense candidates;
5. fuse ranks with RRF when hybrid mode is active;
6. compute answerability features and gate;
7. extract at most two source sentences;
8. validate citation fields; and
9. return one of `answered`, `abstained`, or `safety_redirect`.

No generative model writes the answer. Network access is not part of query serving.

## 2. Logical modules

The exact filenames may evolve, but the release should preserve these boundaries:

- **configuration:** paths, versions, retrieval mode, thresholds, feature flags;
- **corpus ingestion:** manifest validation, source parsing, normalization, chunking;
- **storage:** source/chunk metadata, FTS5 index, dense-vector mapping;
- **retrieval:** BM25, dense cosine search, deterministic RRF;
- **selective response:** safety rules, feature extraction, logistic probability, threshold;
- **evidence:** sentence selection, proposition/citation serialization, invariant checks;
- **web:** API schemas, routes, Jinja views, static assets;
- **evaluation:** benchmark validation, locked runs, metrics, bootstrap, resource profiling; and
- **tests:** unit fixtures, sample corpus integration, safety suite, offline smoke checks.

Research code must not import UI state to calculate metrics. The application and evaluator share retrieval primitives and pinned configuration.

## 3. Public HTTP interfaces

### `POST /api/query`

Request:

```json
{
  "question": "Ano ang dapat ihanda bago ang baha?",
  "language": "auto"
}
```

`language` is exactly `auto`, `en`, `fil`, or `taglish`. Reject an empty or whitespace-only question with HTTP 422. Enforce a documented maximum length to limit accidental large inputs; return validation detail without echoing sensitive text into logs.

Response shape:

```json
{
  "status": "answered",
  "answer": "[one or two source sentences]",
  "detected_language": "fil",
  "citations": [
    {
      "source_id": "pagasa_example",
      "agency": "PAGASA",
      "title": "[official title]",
      "page_or_section": "[exact location]",
      "excerpt": "[supporting source text]",
      "url": "https://official.example/",
      "published_or_updated_at": null,
      "acquired_at": "[ISO date]"
    }
  ],
  "evidence_support": 0.0,
  "retrieval_mode": "hybrid_gated",
  "latency_ms": 0.0
}
```

The values above illustrate shape only. Do not use placeholder text/numbers in a running response.

Invariants:

- `status` is one of the three documented values.
- `answered` has nonempty `answer` and at least one complete citation.
- `abstained` and `safety_redirect` cannot contain an ordinary evidence answer.
- `evidence_support` is a documented gate probability or support score in `[0,1]`, not a fabricated “accuracy.”
- `latency_ms` measures server processing under a documented clock boundary.

### `GET /api/sources`

Returns non-sensitive corpus metadata only: source ID, agency, title, official URL, dates, hazard/language tags, index status, and corpus version. Do not expose local paths, checksums of private files if that creates a rights concern, or reviewer data.

### `GET /api/health`

Returns application version, corpus/index version, active retrieval mode, model identity/status, offline readiness, and component checks. It must not claim `offline_ready: true` when the active mode requires a remote call.

Recommended HTTP status behavior:

- 200 for a valid query regardless of response state;
- 422 for schema/input validation;
- 503 when a required index/model for configured mode is unavailable and no declared fallback is active; and
- 500 for unexpected errors with a request correlation ID that does not encode the query.

## 4. Data and storage invariants

- Raw acquired documents live outside version control.
- The source manifest is version controlled and contains stable IDs/checksums.
- Generated SQLite/vector indexes live outside version control and are reproducible.
- A chunk belongs to one source and one PDF page or web heading path.
- Normalized sentence text used in an answer is recoverable from the indexed chunk.
- Source and chunk IDs are deterministic across rebuilds with identical input/configuration.
- Migrations are explicit and the health endpoint reports schema compatibility.

Do not log query bodies, precise client IPs, reviewer identities, local Windows usernames, or full filesystem paths.

## 5. Corpus ingestion lifecycle

1. Add candidate metadata to the manifest with `include: false` or `hold` equivalent.
2. Acquire the official item into the ignored raw-data location.
3. Calculate checksum; record dates and rights note.
4. Render/inspect and decide inclusion.
5. Parse page/heading blocks; normalize whitespace without rewriting content.
6. Segment sentences; create page-bounded chunks and stable IDs.
7. Validate references and spot-check against originals.
8. Build FTS5 and dense artifacts.
9. Produce a freeze manifest with counts/checksums.

Changing a source, parser, tokenizer, chunker, model, or index configuration invalidates prior evaluation unless the change is proven byte-identical to evaluated inputs.

## 6. Retrieval implementation notes

### BM25/FTS5

SQLite FTS5 may return lower numeric `bm25()` values for better matches depending on expression/order. Tests must encode the actual ordering and prevent an accidental reverse rank. Parameter changes, column weighting, and tokenizers are configuration and require rerun.

### Dense E5

Pin tokenizer and ONNX artifacts. Apply `query: ` and `passage: ` prefixes. Use attention-mask-aware pooling and L2 normalization when those operations are not part of the exported graph. Batch ingestion for efficiency, but keep query serving batch size one on the target laptop. A model failure may activate only a declared, visible lexical fallback.

### RRF

Use one-based ranks, `k=60`, equal weights, and top-50 branch lists. Raw branch scores never enter the RRF formula. Freeze deterministic tie-breaking and unit-test hand-calculated examples.

### Gate

Load scaler coefficients, logistic coefficients, feature order, and threshold from one versioned model artifact. Validate feature names/order at startup. Safety rules run first. An unavailable gate cannot silently default to “answer all.”

## 7. Evidence and citation invariants

The evidence selector can copy at most two complete normalized sentences. It may normalize whitespace but may not paraphrase, translate, merge clauses, change imperative strength, or remove negation. A response validator confirms:

- every answer sentence maps to a source sentence ID;
- all citation fields are present;
- the excerpt includes the mapped sentence;
- the source belongs to the active corpus version; and
- locations use rendered page label/heading suitable for a human, not just an internal row ID.

If validation fails, return `abstained` with a technical limitation and log a non-sensitive error code.

## 8. Language handling

Language detection is advisory metadata; explicit user selection controls display/query processing. Do not translate queries through a cloud service. Preserve Filipino diacritics and Unicode. Token normalization must not strip negation or collapse materially different words. Taglish detection is expected to be imperfect and must not determine safety eligibility.

All fixed user-facing safety messages are human reviewed in each supported style. Do not generate them dynamically.

## 9. Testing strategy

### Unit

- manifest required fields, dates, IDs, and checksums;
- parser page/heading preservation and chunk boundaries;
- FTS5 order and deterministic tie breaks;
- pooling/normalization and dense similarity fixtures;
- hand-computed RRF;
- gate feature order, threshold boundary, missing scores;
- safety routing in English, Filipino, and Taglish;
- answer/citation invariants; and
- metric calculations on toy rankings.

### Integration

- ingest the small permitted sample corpus and query every response state;
- verify `/api/query`, `/api/sources`, and `/api/health` schemas;
- start with missing/corrupt indexes and assert explicit failure/fallback;
- confirm request text is absent from captured logs;
- run with network disabled; and
- direct HTTP smoke test startup/shutdown.

### Locked research

Locked test commands are separate from ordinary verification, require a freeze manifest, and write a timestamped immutable run directory. They never overwrite a prior run.

## 10. Security and privacy

- Bind to `127.0.0.1` by default, not all network interfaces.
- Do not enable debug mode in the defense release.
- Escape displayed excerpts and questions; do not render source HTML unsanitized.
- Validate URLs against manifest data; user input cannot choose local file paths.
- Set conservative request-length and time limits.
- Keep secrets out of the project; normal offline mode requires none.
- Use dependency scanning/updates only when the laptop can safely support them and rerun verification after changes.

## 11. Configuration and release discipline

At release, record:

- Git commit and tag;
- Python and dependency lock versions;
- application, schema, corpus, benchmark, model, gate, and configuration versions;
- all relevant checksums;
- active retrieval mode and threshold;
- known test failures/limitations; and
- the exact commands used to reproduce the verified build.

Keep the GitHub repository private until adviser/defense approval. Never commit raw source PDFs, generated indexes, model binaries, reviewer identities, consent forms, virtual environments, or result files containing prohibited data.

## 12. Maintenance decision table

| Change | Required action |
|---|---|
| CSS/text-only change with no response semantics | UI/accessibility tests; retain experiment linkage if retrieval build is identical |
| Source metadata correction only | Validate location/manifest; patch dataset version |
| Source text or corpus membership change | Rebuild indexes; new corpus version; rerun all evaluation |
| Chunking/tokenizer/model/quantization change | New configuration/model version; rerun all evaluation |
| Gate coefficients/threshold/features change | New gate version; new untouched holdout or label result exploratory |
| Safety-rule change | Rerun full safety and near-negative suites; document reason |
| Dependency security update | Full verification and resource smoke profile; new release tag |

## 13. Developer handoff checklist

- [ ] Public schemas match this manual and generated API schema.
- [ ] Architecture/data-flow diagrams match actual modules.
- [ ] Sample corpus installation is lawful and offline verification passes.
- [ ] Query bodies and personal data are absent from logs.
- [ ] All response-state/citation invariants are tested.
- [ ] Model/index failure behavior is visible and safe.
- [ ] Research configuration is frozen and linked to results.
- [ ] User manual and installation commands match the tagged build.
