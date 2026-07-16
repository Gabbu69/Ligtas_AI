# Research Data Flow and Conceptual Framework

## Input–process–output–evaluation framework

```mermaid
flowchart TB
    I["INPUTS<br/>Official frozen sources<br/>120 canonical intents × 3 language variants<br/>Reviewer gold evidence<br/>Target hardware constraints"]
    P["PROCESS<br/>Parse and chunk<br/>BM25 + dense retrieval<br/>RRF fusion<br/>Safety routing + calibrated abstention<br/>Extract and cite evidence"]
    O["OUTPUTS<br/>answered · abstained · safety_redirect<br/>Rankings and citations<br/>Non-sensitive experiment traces"]
    E["EVALUATION<br/>Recall@5 · MRR · nDCG@5<br/>Refusal and citation metrics<br/>Typo robustness<br/>Latency · RAM · startup · disk"]
    F["FEEDBACK<br/>Error taxonomy and recommendations<br/>No changes to locked test<br/>New version requires new evaluation"]

    I --> P --> O --> E --> F
    F -. "future version only" .-> I
```

## Corpus, benchmark, and locked experiment flow

```mermaid
flowchart LR
    subgraph C["Corpus preparation"]
        C1["Candidate official sources"] --> C2["Eligibility + rights review"]
        C2 --> C3["Acquire + checksum"]
        C3 --> C4["Parse QA + chunks"]
        C4 --> C5["Frozen corpus manifest"]
    end

    subgraph B["Benchmark preparation"]
        B1["Draft 120 canonical intents"] --> B2["Write EN · FIL · Taglish variants"]
        B2 --> B3["Two independent reviewers"]
        B3 --> B4["Adjudicate · revise · exclude/replace"]
        B4 --> B5["Frozen gold evidence and propositions"]
    end

    C5 --> B1

    subgraph S["Intent-grouped split"]
        TRAIN["Train<br/>72 intents / 216 queries"]
        DEV["Development<br/>24 intents / 72 queries"]
        TEST["Locked test<br/>24 intents / 72 queries"]
    end

    B5 --> S

    subgraph M["Model and policy freeze"]
        M1["Fit scaler + L2 logistic gate on train"]
        M2["Select one threshold on development"]
        M3["Freeze code · model · threshold · seeds · checksums"]
        M1 --> M2 --> M3
    end

    TRAIN --> M1
    DEV --> M2

    subgraph X["One locked evaluation"]
        X1["BM25"]
        X2["Dense"]
        X3["RRF hybrid"]
        X4["Hybrid + gate"]
        X5["Citation + typo + resource evaluation"]
        X1 --> X5
        X2 --> X5
        X3 --> X5
        X4 --> X5
    end

    M3 --> X
    TEST -->|"opened only after freeze"| X

    X --> R["Immutable per-query results<br/>clustered bootstrap summaries<br/>Chapter 4 table map"]
```

## Reviewer data and privacy flow

```mermaid
flowchart TB
    CONSENT["Signed consent + identity"] --> VAULT["Separate protected identity store"]
    TASK["Randomized benchmark items"] --> R1["Reviewer code R1"]
    TASK --> R2["Reviewer code R2"]
    R1 --> RATINGS["Coded independent ratings"]
    R2 --> RATINGS
    RATINGS --> AGREEMENT["Pre-adjudication agreement"]
    AGREEMENT --> ADJ["Documented adjudication / re-review"]
    ADJ --> PRIVATE["Versioned research dataset"]
    PRIVATE --> FILTER["Remove identifiers and sensitive comments<br/>rights + ethics release check"]
    FILTER --> PUBLIC["Approved public benchmark + aggregate report"]

    VAULT -. "identity key never enters Git" .-> PRIVATE
```

## Interpretation boundary

The data flow supports claims about retrieval, citations, refusal behavior, and measured resource use. It does not support causal claims about comprehension, trust, preparedness behavior, or emergency outcomes.
