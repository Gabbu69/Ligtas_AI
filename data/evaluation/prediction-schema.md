# Prediction exchange format

The evaluator accepts one JSON object per benchmark record:

```json
{
  "record_id": "c081-en",
  "status": "answered",
  "ranked_evidence_ids": ["ev-021", "ev-022"],
  "citations": ["ev-021"],
  "latency_ms": 42.7,
  "phase": "warm",
  "peak_ram_mb": 386.2,
  "index_size_bytes": 1245184,
  "disk_footprint_bytes": 48234496
}
```

`status` must be `answered`, `abstained`, or `safety_redirect`. Ranked results and citations may instead be objects containing `evidence_id`, `chunk_id`, or `id`. Resource fields are optional; missing measurements are reported as `null`, never zero.

Run the real application against the locked benchmark and save one mode per file. Supplying the application BM25 file is required for the final SQLite FTS5 comparison; the evaluator's standard-library BM25 is only a dependency-free smoke-test fallback:

```powershell
python -m ligtas_ai benchmark data/benchmark/benchmark.jsonl research/results/predictions/bm25.jsonl --modes bm25 --split test
python -m ligtas_ai benchmark data/benchmark/benchmark.jsonl research/results/predictions/dense.jsonl --modes dense --split test
python -m ligtas_ai benchmark data/benchmark/benchmark.jsonl research/results/predictions/hybrid.jsonl --modes hybrid --split test
python -m ligtas_ai benchmark data/benchmark/benchmark.jsonl research/results/predictions/hybrid_gate.jsonl --modes hybrid+gate --split test

python scripts/evaluate.py --split test `
  --prediction bm25=research/results/predictions/bm25.jsonl `
  --prediction dense=research/results/predictions/dense.jsonl `
  --prediction hybrid=research/results/predictions/hybrid.jsonl `
  --prediction hybrid_gate=research/results/predictions/hybrid_gate.jsonl `
  --output research/results/evaluation-test.json --require-all
```

Incomplete prediction sets receive no metrics so missing failures cannot improve a score. A final thesis run must also record the active dense backend as `multilingual-e5-small-onnx`; hashing-fallback output is engineering verification, not the E5 experimental condition.
