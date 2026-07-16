# Sample corpus integrity notice

The bundled sample corpus is a deterministic software-test fixture. Every chunk is a **researcher-authored paraphrase** tied to an official source and section; none is represented as an exact quotation from an agency.

Use it for application smoke tests, citation wiring, benchmark validation, and development demonstrations. Do not use it as the final thesis corpus or as evidence that the official source has been independently transcribed and reviewed. The final corpus must be acquired under the source-curation protocol, hashed, page/section checked, and frozen before the locked test evaluation.

Files:

- `corpus.json`: loader-ready source and chunk records.
- `documents.jsonl`: the same chunks in a flat analysis format.

Regenerate both files with `python scripts/generate_benchmark.py`.

