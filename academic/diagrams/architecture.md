# LIGTAS-AI Technical Architecture

The diagram is source for the manuscript and defense deck. Reconcile component labels with the tagged implementation before export.

```mermaid
flowchart LR
    subgraph OFFICIAL["Official source boundary"]
        PAGASA["PAGASA static learning materials"]
        PHIVOLCS["PHIVOLCS static preparedness materials"]
        NDRRMC["NDRRMC / OCD plans and preparedness materials"]
    end

    subgraph BUILD["One-time corpus and index build"]
        MANIFEST["Provenance manifest<br/>URL · dates · rights · SHA-256"]
        PARSER["Page / heading-aware parser"]
        CHUNKS["Normalized sentence-bounded chunks<br/>stable source and location IDs"]
        FTS["SQLite metadata + FTS5 / BM25"]
        EMBED["Quantized multilingual-e5-small<br/>ONNX CPU passage embeddings"]
        VECTORS["Local normalized vector index"]
    end

    subgraph LOCAL["Local offline query boundary"]
        UI["Accessible Jinja + vanilla JS interface"]
        API["FastAPI request validation"]
        SAFETY["Deterministic safety / scope router"]
        QUERY["Language-aware query normalization"]
        BM25["BM25 top-50"]
        DENSE["Dense cosine top-50"]
        RRF["Reciprocal-rank fusion<br/>k = 60"]
        GATE["Standardized features +<br/>calibrated logistic gate"]
        EVIDENCE["Extract ≤2 mapped source sentences"]
        VALIDATE["Citation and response invariant validator"]
        ANSWER["answered<br/>answer + exact citations"]
        ABSTAIN["abstained<br/>insufficient indexed evidence"]
        REDIRECT["safety_redirect<br/>current official / emergency channels"]
    end

    PAGASA --> MANIFEST
    PHIVOLCS --> MANIFEST
    NDRRMC --> MANIFEST
    MANIFEST --> PARSER --> CHUNKS
    CHUNKS --> FTS
    CHUNKS --> EMBED --> VECTORS

    UI --> API --> SAFETY
    SAFETY -->|"excluded, live, urgent, individualized"| REDIRECT
    SAFETY -->|"ordinary static question"| QUERY
    QUERY --> BM25
    QUERY --> DENSE
    FTS -. "local index" .-> BM25
    VECTORS -. "local vectors/model" .-> DENSE
    BM25 --> RRF
    DENSE --> RRF
    RRF --> GATE
    GATE -->|"below frozen threshold"| ABSTAIN
    GATE -->|"supported"| EVIDENCE --> VALIDATE
    VALIDATE -->|"complete, mapped citations"| ANSWER
    VALIDATE -->|"invariant failure"| ABSTAIN

    ANSWER --> UI
    ABSTAIN --> UI
    REDIRECT --> UI
```

## Architectural invariants

1. Current official services are never ingested as live query dependencies.
2. Safety routing precedes learned gating.
3. Sparse and dense branches use the same frozen chunks.
4. RRF consumes ordinal ranks, not raw score addition.
5. The gate cannot override a safety redirect.
6. Every answer sentence maps to one indexed sentence and exact source location.
7. Citation-validation failure yields abstention, not an uncited answer.
8. The serving path remains within the local boundary after setup.

## Deployment note

External official URLs are displayed for provenance and later freshness checks. They may not resolve while offline and are not called to construct an answer. The UI must make that distinction visible.
