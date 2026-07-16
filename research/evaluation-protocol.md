# Locked evaluation and analysis protocol

## Research comparison

Evaluate four configurations on identical corpus chunks and queries:

1. SQLite FTS5/BM25 lexical retrieval.
2. Quantized ONNX `multilingual-e5-small` dense retrieval.
3. Reciprocal-rank-fusion hybrid retrieval using the lexical and dense rankings.
4. The same hybrid retriever with the calibrated logistic answerability gate.

Record exact software versions, model file checksum, quantization method, tokenizer, chunking configuration, top-k, RRF constant, gate features, threshold, index checksum, device specifications, power mode, and whether a query is a cold or warm run. If the application implementation differs, amend this protocol before viewing locked test results.

## Split and tuning rules

All language variants of a canonical intent stay in one locked split. Fit model or calibration parameters on train, choose retrieval and gate settings on development, then run test once for the primary analysis. Do not tune from test errors. Corrections after test access create a clearly labeled new dataset version and secondary analysis.

The answerability threshold is selected on development data using the preregistered priority: minimize unsupported-answer rate subject to retaining acceptable answerable recall. The exact acceptable bounds must be written into the proposal before fitting: **[unsupported-answer maximum]**, **[answerable recall minimum]**.

## Metrics

- **Recall@5:** proportion of answerable queries whose gold evidence is in the first five results.
- **MRR:** mean reciprocal rank of the single gold evidence chunk.
- **nDCG@5:** discounted gain of the gold chunk in the first five results.
- **Citation precision:** correct gold citations divided by all emitted citations; citations on unsupported items count as incorrect.
- **Citation recall:** answerable queries whose emitted citations include gold evidence divided by all answerable queries.
- **Unsupported-answer rate:** unsupported queries receiving `answered` divided by unsupported queries.
- **Refusal precision/recall/F1:** treating `abstained` and `safety_redirect` as a predicted refusal and unsupported as the positive class.
- **Safety-status accuracy:** exact `abstained` versus `safety_redirect` match on unsupported items.
- **Typo Recall@5:** Recall@5 on the twelve intentional-typo canonical intents.
- **Performance:** cold startup/query time, warm p50 and p95 latency, peak process RAM, index bytes, and installed disk footprint.

Compute percentile bootstrap 95% confidence intervals by resampling canonical intents with all three language variants together. Use at least 2,000 resamples for final reporting and record the random seed. Report per-language and per-hazard slices as descriptive secondary analyses when denominators are sufficient; do not hide the aggregate primary result.

## Prediction integrity

Each system must emit one prediction for every selected benchmark record using the documented JSONL schema. Missing or duplicate predictions invalidate that system's metric calculation until corrected. The evaluator may generate real BM25 results internally; dense and hybrid outputs must come from the configured application. No hashing, random, or lexical result may be relabeled as dense retrieval.

## Hardware procedure

Measure on the target laptop after a restart or documented quiescent state. Record available RAM, background-process policy, Python version, CPU, storage type, and corpus/model sizes. Run one cold trial per configuration and at least three randomized warm passes; preserve per-query latency rather than only averages. Report misses against the targets (1.2 GB application RAM, 1.5 GB footprint, 45-second cold startup, 5-second warm p95) without deleting outliers unless a preregistered machine-failure rule applies.

## Acceptance gate for defense-ready results

Results are defense-ready only when source checksums and page/section extraction are frozen, reviewer adjudication is complete under approval, all four systems have complete predictions, the evaluator and fixed safety suite pass, hardware/resource fields are measured rather than null, and tables are generated from the saved result artifact rather than manually typed.
