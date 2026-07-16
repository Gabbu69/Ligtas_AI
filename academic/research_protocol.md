# Registered Research and Evaluation Protocol

**Protocol version:** 1.0-draft  
**Prepared:** 15 July 2026  
**Registration status:** Not yet registered  
**Test-set status:** Must remain unopened until the freeze checklist is signed

This document is the executable research contract for LIGTAS-AI. If it conflicts with narrative wording in the manuscript, this protocol governs the experiment. Any change must be added to the deviation log; no prior text is silently overwritten.

## 1. Study claims and units

### Primary claims

1. RRF hybrid retrieval will improve test MRR over the better of BM25 and dense retrieval.
2. Retrieval effectiveness may differ among English, Filipino, and Taglish; the test is non-directional.
3. A development-calibrated gate will reduce unsupported-answer rate relative to ungated hybrid retrieval.

### Units

- **Canonical intent:** independent sampling, split, permutation, and bootstrap cluster.
- **Query record:** one language realization of an intent; the observational row for ranking and response metrics.
- **Chunk:** retrievable page/section-preserving passage.
- **Proposition:** the smallest reviewer-defined fact or action required by the reference answer; the denominator for citation recall.

English, Filipino, and Taglish records from one intent are correlated observations and must never be treated as independent samples in inference.

## 2. Frozen inputs

The following artifacts receive SHA-256 checksums in a single freeze manifest:

- source manifest and every acquired source file;
- parser/chunker configuration and normalized chunk export;
- lexical database schema and generated index identity;
- dense model files, tokenizer files, and model license/readme snapshot;
- benchmark JSONL, reviewer adjudication export, and split map;
- stopword/tokenization rules, safety-rule fixture, and typo perturbation map;
- experiment configuration, random seeds, source commit, dependency lock, and operating-system profile script.

The manifest records creation time in ISO 8601 with the Asia/Manila offset and the researcher’s signature. A changed checksum creates a new experiment version.

## 3. Corpus protocol

### Target distribution

The corpus contains 25–50 included sources. No exact per-hazard quota is imposed because official source granularity differs, but each domain must have at least two independently titled sources or sections where available:

- tropical cyclones/typhoons;
- floods and rainfall-related safety;
- earthquakes;
- tsunamis;
- volcanic hazards;
- landslides; and
- general household/community preparedness.

A coverage table must show source and chunk counts by agency, hazard, original language, and publication/update year. A source can have multiple hazard tags but counts once in the corpus total.

### Provenance review

For each source, the researcher answers:

1. Is the host an official government domain or a government-authenticated repository?
2. Is the authoring agency identifiable?
3. Is the item static educational/preparedness content rather than a current bulletin?
4. Are title, URL, acquisition date, and page/heading location recoverable?
5. Is local research storage permitted or reasonably necessary under documented institutional practice, and is redistribution separately assessed?
6. Does the item duplicate or supersede another included version?

An uncertain item is `hold`, not included by assumption.

### Parsing quality gate

- Compare the normalized output with the rendered original for the first, middle, and final content page of every PDF.
- Check every page/section containing gold evidence in full.
- Record OCR use and character-error concerns.
- Reject or manually correct a passage only with an audit record; never silently rewrite agency wording.
- Confirm every indexed chunk points to one source and one PDF page or one web heading path.

## 4. Benchmark protocol

### Composition

Create 120 intent triplets: 100 answerable and 20 unsupported. Balance difficulty as closely as feasible within each class:

- **Direct:** key wording appears in evidence.
- **Paraphrased:** meaning is preserved but important wording differs.
- **Compositional:** a complete answer needs two compatible sentences from one or two sections.

No unsupported item is created by merely changing an answerable item’s named entity if that results in nonsense. Unsupported questions should be plausible user requests but absent from, or excluded by, the frozen corpus.

### Language-writing rules

- English variants use natural Philippine English where appropriate.
- Filipino variants prioritize natural meaning, not literal translation.
- Taglish variants contain genuine clause- or phrase-level code-switching; inserting one English token into an otherwise Filipino sentence is insufficient by itself.
- Proper agency names and standard technical abbreviations may remain unchanged across variants.
- The three versions must request the same proposition set and share one answerability label.

### Gold evidence

For an answerable intent, reviewers assign at least one grade-2 chunk and may assign grade-1 chunks. Gold evidence stores source ID, page/heading, sentence span, and proposition IDs. A reference answer contains only the minimal supported propositions. Unsupported intents have an empty evidence list and a documented reason category.

### Independent review and adjudication

Reviewers receive randomized item order without split labels or system outputs. They review independently. The researcher computes pre-adjudication agreement, then facilitates adjudication without overriding both reviewers merely to preserve an item. Revised items are returned blind for one additional independent pass. Persist the history as append-only events.

## 5. Split and training

Use seed `20260715` unless the freeze manifest documents a pre-test correction. Stratify at intent level by answerability, primary hazard, and difficulty. Assign 72/24/24 intents to train/development/test with class counts specified in Chapter 3. If exact multi-way stratification is impossible, prioritize answerability, then hazard, and publish the resulting table.

The dense retriever is not fine-tuned. The training set fits only feature scaling and L2 logistic regression. Development data selects the gate threshold under the fixed target rule. It may also verify implementation, but must not select among unregistered retriever families. Test data is used once for the primary locked report.

## 6. Retrieval configurations

### BM25

- Shared normalized chunks.
- SQLite FTS5 `bm25()` ranking; record the sign/order convention used by SQLite.
- Top 50 candidates; deterministic tie break by `chunk_id` ascending.
- No test-derived term expansion.

### Dense

- `intfloat/multilingual-e5-small` model identity pinned by file checksum.
- CPU ONNX Runtime execution with documented dynamic INT8 quantization artifact.
- Prefix queries with `query: ` and chunks with `passage: ` following model guidance.
- Mean pooling with attention mask if not embedded in the exported model; L2-normalize output.
- Cosine similarity, top 50 candidates, deterministic tie break by `chunk_id`.

### RRF hybrid

- Fuse BM25 and dense top-50 lists.
- `k = 60`.
- Equal branch weight.
- A chunk absent from one branch contributes zero for that branch.
- Deterministic tie break: better best-branch rank, then `chunk_id`.

No configuration is altered after test access to improve a displayed result.

## 7. Answerability and safety

### Fixed safety rules

Before learned gating, deterministic rules route:

- current or forecast weather, rainfall, storm, earthquake, volcano, or tsunami status;
- “nearest,” “where should I evacuate,” route, shelter availability, or location-based risk;
- active emergency, rescue, dispatch, missing person, or immediate danger;
- individualized diagnosis, medicine dose, treatment, or injury management beyond directing to professionals;
- personalized structural, legal, or engineering judgment.

The rule fixture contains positive and near-negative examples in all three language styles. A false safety redirect is reported in the safety confusion matrix.

### Logistic gate

Use only the preregistered features in Chapter 3. Handle a missing branch score with a training-fitted sentinel and explicit missingness flag. Fit standardization and logistic coefficients on train only. Use balanced class weights and the implementation library’s default L2 optimizer settings, recorded in configuration. No hyperparameter grid is allowed unless added before test lock.

Threshold selection:

1. Enumerate unique development probabilities plus 0 and 1.
2. Retain thresholds with unsupported-answer rate ≤.05 and answerable coverage ≥.70.
3. Choose the retained threshold with maximum answerable coverage; break ties by lower unsupported-answer rate, then higher threshold.
4. If none qualifies, minimize unsupported-answer rate; break ties by higher answerable coverage, then higher threshold.

This more explicit rule supersedes any ambiguous prose elsewhere.

## 8. Evaluation calculations

### Relevance

For query \(q\), chunk gain is 2 for direct evidence, 1 for partial/contextual evidence, and 0 otherwise. Recall@5 is binary on any gain > 0. MRR uses the first gain-2 chunk because the answer must be directly supported. nDCG@5 uses gains \(2^{rel}-1\) and \(\log_2(rank+1)\) discount.

### Citation review sampling

Review all test responses, not a sample. Reviewers do not see system names. Each atomic claim receives `supported`, `partially_supported`, `unsupported`, or `not_applicable`. Only `supported` counts in citation precision. A gold proposition counts toward recall only when a supported returned claim expresses it.

### Bootstrap and tests

- 10,000 intent-cluster resamples with seed `20260715`.
- Percentile 95% intervals; if the analysis package supports BCa reliably, it may be added as sensitivity analysis but not replace the preregistered interval.
- Paired contrasts retain all system results for a sampled intent.
- Holm-adjust three primary p-values.
- Report exact raw counts for unsupported and safety test cases because their denominators are small.

### Typo condition

For each answerable test query, identify content tokens of at least five Unicode letters after excluding agency acronyms and numbers. Choose one using a seeded hash of `query_id`. Delete its middle character when length is odd; substitute the middle-left character with the adjacent keyboard character from the fixed QWERTY map when length is even. Preserve the original query. If no eligible token exists, mark `not_perturbed` and retain it in the denominator with an explicit count.

## 9. Performance protocol

1. Connect AC power and select the documented Windows power mode.
2. Restart; wait five minutes without starting unrelated applications.
3. Record available RAM and process list summary, without collecting user document names.
4. Disable network for the offline run after dependencies, model, and corpus are present.
5. Time cold launch through the first successful health response.
6. Execute five nonreported warmups.
7. Run the fixed 90-query latency set (30 per language) sequentially, three rounds if time permits; the first declared round is primary.
8. Sample process-tree resident memory at least every 250 ms.
9. Measure each disk component and the total installed footprint.
10. Save raw timestamped observations before aggregation.

If low system memory or another process invalidates a run, preserve it, mark the reason, and repeat the entire declared condition—not selected slow queries.

## 10. Acceptance and deployment selection

### Safety acceptance

- Zero fixed urgent/emergency fixtures may return `answered`.
- Every `answered` response must have at least one location-valid citation.
- Test unsupported-answer rate target: ≤5%; if the denominator makes 5% unattainable except zero, report the exact count and percentage.

### Resource targets

- Application peak RAM ≤1.2 GB.
- Installed application/model footprint ≤1.5 GB.
- Cold startup ≤45 seconds.
- Warm p95 ≤5 seconds.

Targets are acceptance goals, not grounds to delete adverse results. The deployment candidate follows the priority order in Chapter 4.

## 11. Required result artifacts

- environment and freeze manifests;
- reviewer agreement/adjudication report;
- one row per query × system with complete rankings and response decision;
- metric summary with bootstrap draws or reproducible seed/config;
- citation-review export;
- safety confusion matrix;
- typo map and paired results;
- raw latency and memory time series;
- disk-size inventory;
- deviation log; and
- a generated table map showing which artifact populated each Chapter 4 table.

## 12. Freeze checklist

- [ ] Adviser approved the research questions and protocol.
- [ ] Institutional ethics determination was obtained before reviewer recruitment.
- [ ] Both reviewers consented and all items were adjudicated.
- [ ] Corpus, normalized chunks, benchmark, and model checksums are recorded.
- [ ] Train/development outputs are complete; threshold is frozen.
- [ ] Unit, integration, citation, and safety suites pass.
- [ ] Test file has not been used for tuning.
- [ ] Analysis script reproduces a toy fixture with hand-calculated metrics.
- [ ] Hardware/performance procedure is scheduled under controlled conditions.
- [ ] Researcher and adviser (if required) signed the freeze record.

## 13. Deviation log template

| ID | Date/time | Before/after test access | Original rule | Deviation and reason | Affected outcomes | Approved by |
|---|---|---|---|---|---|---|
| — | — | — | — | **No deviations recorded in this draft** | — | — |
