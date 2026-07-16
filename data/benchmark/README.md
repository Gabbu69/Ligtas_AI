# LIGTAS-AI multilingual benchmark

The generated benchmark contains 120 canonical questions: 100 answerable from the bundled sample evidence and 20 deliberately unsupported or safety-boundary questions. Each has English, Filipino, and Taglish wording, producing 360 records.

All three language variants of a canonical intent are locked to the same split. Canonical split counts are 72 train, 24 development, and 24 test; within those totals the answerable allocation is 60/20/20 and the unsupported allocation is 12/4/4. Twelve answerable canonical items contain one intentional typo for robustness analysis.

Reviewer fields are deliberately empty and marked `pending`. The dataset must not be described as bilingual-human-validated until two eligible reviewers complete the approved protocol and the adjudicated release is frozen under a new version.

Regenerate and validate:

```powershell
python scripts/generate_benchmark.py
python scripts/validate_benchmark.py
```

`reference_answer` is an English evidence anchor, not a target for generative-answer scoring. The primary study evaluates retrieval, citation linkage, and selective refusal.

