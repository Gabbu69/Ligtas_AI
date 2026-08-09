# LIGTAS-AI

**Localized Information Grounding and Trustworthy Abstention System — AI**

An offline, citation-grounded English-Filipino-Taglish disaster-preparedness research system designed for resource-constrained Windows computers.

> **Safety boundary:** LIGTAS-AI is limited to static educational preparedness information. It is not a live warning service, evacuation router, emergency dispatcher, hazard predictor, or medical adviser. For an active emergency in the Philippines, call **911** and follow current government and local-authority advisories.

> **Current corpus status:** the bundled 25-passage corpus is a clearly labeled researcher-authored paraphrase fixture for software tests and demonstrations. It links to official agencies but is **not exact agency wording and is not the final thesis corpus**. The source-extract corpus, bilingual review, and locked final evaluation remain gated research steps; the interface and health endpoint disclose this status.

## Why this is a thesis, not just a chatbot

LIGTAS-AI evaluates whether selective hybrid retrieval can improve multilingual access to official preparedness guidance while refusing questions that its corpus cannot support. The research package includes:

- a 360-query English, Filipino, and Taglish benchmark grouped by 120 canonical intents;
- page- and section-aware evidence with agency, source date, and URL metadata;
- lexical BM25, compact dense retrieval, reciprocal-rank fusion, and abstention configurations;
- citation, refusal, retrieval, typo-robustness, latency, memory, and footprint measurements;
- a private browser-local household readiness checklist and printable emergency-plan sheet;
- reviewer consent, validation, ethics, dataset-card, and reproducibility materials.

Human validation is intentionally marked **pending** until two independent bilingual adult reviewers complete the approved protocol. The repository never presents unreviewed labels or preliminary experiments as final thesis findings.

## Design

```mermaid
flowchart LR
    A[Official preparedness sources] --> B[Manifest and page-aware ingestion]
    B --> C[SQLite FTS5 / BM25]
    B --> D[Quantized multilingual E5 embeddings]
    C --> E[Reciprocal-rank fusion]
    D --> E
    E --> F[Answerability gate]
    F -->|supported| G[Bounded evidence answer + traceable citations]
    F -->|unsupported or unsafe| H[Abstention or official-channel redirect]
```

The application uses FastAPI, Jinja, vanilla JavaScript, and SQLite. It requires no account, paid API, Docker, CUDA, Node frontend, or database server. A deterministic lightweight dense fallback keeps sample mode and CI usable without downloading a neural model; research runs identify the active backend explicitly.

## Quick start on Windows

From the project directory:

```bat
setup.cmd
run.cmd
```

Then open `http://127.0.0.1:8000`. The one-time setup installs the lightweight application, test tools, and PDF parser, then builds the included sample index. Dense ONNX research mode is optional so the default remains practical on a 4 GB machine:

```bat
setup.cmd --dense
```

The dense command installs CPU-only ONNX dependencies and downloads a checksum-pinned 118 MB quantized model. No model weights are committed to Git.

Run the complete local verification suite with:

```bat
verify.cmd
```

The verification command records a small, non-sensitive status summary for the
read-only Command Center at `http://127.0.0.1:8000/command-center`. This page
shows the active corpus, index compatibility, retrieval backend, answerability
gate, runtime, disk availability, and latest verification result. It does not
poll, expose absolute paths, or provide administrative actions.

For a final defense build, copy `defense-config.cmd.example` to the git-ignored
`defense-config.cmd`, enter the frozen corpus version, and run:

```bat
defense.cmd
```

The defense launcher enables strict research mode and refuses to start while
fixture evidence, fallback embeddings, preliminary calibration, incomplete
locked results, or identity/institution placeholders remain active.

## API contract

### `POST /api/query`

```json
{
  "question": "Ano ang dapat ihanda bago dumating ang bagyo?",
  "language": "auto"
}
```

The response status is strictly one of `answered`, `abstained`, or `safety_redirect`. An `answered` response always carries at least one citation with an evidence ID and an explicit `evidence_type`, so a demo paraphrase cannot be mistaken for a source extract. Every response also includes `system_context` with the corpus version/date, evidence status, dense backend, and gate calibration state used for that answer.

### Other endpoints

- `GET /api/sources` - non-sensitive corpus metadata
- `GET /api/health` - retrieval backend, gate, evidence status, index, corpus, and offline-readiness state
- `GET /api/command-center` - bounded read-only runtime, corpus, index, gate, and verification diagnostics
- `GET /api/results` - typed pending, partial, or ready locked-evaluation summary
- `/command-center` - accessible on-demand system snapshot
- `/#research` - study design and evaluation-status dashboard

## Hosted demonstration

The repository also supports a Vercel-hosted demonstration through the root
`app.py` entrypoint. Vercel uses temporary function storage for the generated
SQLite index, so the index can be rebuilt on a cold start and is not treated as
persistent research state. The hosted page is labeled **Hosted demo** and uses
the bundled research fixture; it is not the offline deployment or the final
official source corpus.

```powershell
npx vercel@58.9.0
npx vercel@58.9.0 --prod
```

The deployed engine does not call a cloud language model or third-party API to
answer questions. Internet access is still required to reach the hosted site;
use `setup.cmd` and `run.cmd` for the actual offline Windows installation.

## Repository map

- `src/ligtas_ai/` - ingestion, retrieval, gating, API, and benchmark-export code
- `web/` - accessible responsive interface
- `data/sources/` - 35-entry official-source register, rights notes, acquisition report, and verified-manifest copy
- `data/sample_corpus/` - small cited corpus used by tests and the offline demo
- `data/benchmark/` - canonical definitions and generated locked benchmark
- `scripts/` - benchmark generation, source acquisition, gate fitting, validation, and evaluation
- `research/` - evaluation protocol, reviewer materials, dataset card, calibrated model record, and results
- `academic/` - five-chapter source, literature matrix, manuals, diagrams, and defense content
- `artifacts/` - final editable manuscript and defense deck
- `tests/` - unit, API, safety, manifest, and benchmark validation

## Research integrity

- Test grouping is by canonical intent, so translated variants cannot leak across splits.
- The test split is locked before tuning.
- Dense, hybrid, and gated results must come from explicit prediction files; missing systems fail rather than receiving fabricated scores.
- Empirical tables are populated only from stored machine-readable results; placeholder tables remain visibly pending.
- Raw government documents, model weights, reviewer identities, and consent records are not committed.
- Negative or inconclusive results remain valid findings and are reported honestly.

## Safety and privacy

The application has no user accounts, location collection, analytics, background message logging, or personal-data requirement. It rejects requests for live forecasts, safe-route decisions, emergency dispatch, and unsupported medical guidance. Corpus version and source dates remain visible so users can recognize stale material.

See [SECURITY.md](SECURITY.md) and the research ethics package under `research/` for the full boundary.

## Academic status

This repository is a defense-ready **prototype and research package**, not a completed human-subject study. Final source-extract curation, two-reviewer validation, locked-test claims, student identity, institutional template details, adviser information, and approval signatures must be supplied or approved by the student and institution. The manuscript distinguishes completed engineering work, preliminary fixture evaluation, and pending human review.

## License and source rights

Application code is released under the [MIT License](LICENSE). Benchmark questions and thesis text require the separate licenses stated in their dataset and artifact documentation. Official source documents remain with their respective Philippine government agencies and are downloaded from their original URLs rather than redistributed here.
