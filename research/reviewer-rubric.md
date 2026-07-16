# Independent bilingual-review rubric

## Reviewer procedure

1. Confirm consent and eligibility; use only the assigned random reviewer code.
2. Review each language variant without seeing the other reviewer's ratings.
3. Read the cited evidence and source metadata. Do not use outside knowledge to rescue unsupported wording.
4. Record every required rating and a decision. Use comments only to explain a rewrite or exclusion.
5. Do not edit the locked split. Submit the form to the researcher for adjudication after both reviews are complete.

## Ratings

### Naturalness (per language variant)

- **1 — Unnatural:** difficult to understand or not credible usage.
- **2 — Major revision:** meaning can be inferred but wording is substantially awkward.
- **3 — Understandable:** clear enough, with noticeable wording issues.
- **4 — Natural:** clear and plausible, with only minor optional edits.
- **5 — Highly natural:** immediately clear and idiomatic for the intended audience.

### Answerability from shown evidence

- **Yes:** the evidence contains enough information to answer without outside facts.
- **No:** the evidence does not contain the answer or the item is intentionally unsupported.
- **Uncertain:** ambiguity, missing context, or conflicting statements prevent a decision.

### Evidence support for the reference answer

- **Full:** every material claim is supported by the cited passage.
- **Partial:** the main claim is supported, but at least one material detail is missing or stronger than the evidence.
- **None/contradicted:** evidence does not support the answer or contradicts it.
- **Not applicable:** intentionally unsupported item with no reference evidence.

### Decision

- **Accept:** naturalness at least 4, expected answerability matches, and support is full where applicable.
- **Rewrite:** meaning is useful but wording, label, answer, or evidence link needs correction.
- **Exclude:** unsafe, duplicated, irreparable, or outside the agreed benchmark design.

## Adjudication rule

Items accepted by both reviewers may proceed. Any disagreement, naturalness below 4, uncertain answerability, or support below full is rewritten and independently re-reviewed or excluded. The adjudicator records the original decisions, reason, revision identifier, and final outcome. Never overwrite the raw independent ratings.

## Required form fields

`dataset_version`, `record_id`, `canonical_id`, `reviewer_code`, `language_variant`, `naturalness_1_to_5`, `answerability`, `evidence_support`, `decision`, `comment`, `reviewed_at`, and `rubric_version`.

