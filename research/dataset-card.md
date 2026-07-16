# LIGTAS-AI benchmark dataset card

## Dataset summary

LIGTAS-AI is a planned multilingual retrieval and selective-answering benchmark for static Philippine disaster-preparedness information. Version `sample-2026-07-15` is a development fixture with 120 canonical intents and three language variants per intent (English, Filipino, and Taglish), for 360 records. It contains 100 answerable canonical questions and 20 unsupported, live-information, prediction, medical, dispatch, or unrelated questions.

This version has **not** completed human review. Both reviewer slots are null and marked `pending` in every record. It must not be represented as validated research data.

## Intended uses

- Compare lexical, multilingual dense, reciprocal-rank-fusion hybrid, and gated hybrid retrieval under a locked protocol.
- Measure cross-language retrieval, evidence citation, abstention, typo robustness, latency, memory, and storage on low-resource hardware.
- Exercise the offline web application's safety boundary and citation interface.

It is not intended for live weather, evacuation routing, structural assessment, hazard prediction, medical diagnosis, emergency dispatch, or automatic decisions about personal safety.

## Composition

| Unit | Count |
|---|---:|
| Canonical intents | 120 |
| Answerable canonical intents | 100 |
| Unsupported canonical intents | 20 |
| Language variants | 3 |
| Total records | 360 |
| Sample evidence chunks | 25 |
| Intentional typo canonical intents | 12 |

Canonical split counts are 72 train, 24 development, and 24 test. All language variants of an intent share its split, preventing translation-pair leakage. The answerable allocation is 60/20/20 and the unsupported allocation is 12/4/4.

## Construction and provenance

Questions were authored for the project from a source manifest of Philippine government resources. The bundled 25-chunk corpus consists entirely of clearly marked `researcher_authored_paraphrase` fixtures tied to agency, URL, document, and page or section metadata. It is not a transcription of official wording and is not the final research corpus.

The final corpus workflow must acquire approved static resources into an ignored directory, record SHA-256 checksums and file sizes, verify page/section locations, preserve rights notes, and freeze a version before test evaluation. Full PDFs are never committed to Git.

## Language and review

The current English, Filipino, and Taglish variants are draft researcher-authored items. Two independent bilingual adult reviewers are planned to assess naturalness, answerability, and evidence support. Reviewers must work independently before adjudication. Disagreements are rewritten and re-reviewed or excluded; they are never silently converted to agreement.

Reviewer identities are replaced by random codes. Public research data contain decisions and non-identifying ratings only. Recruitment may begin only after adviser and institutional ethics/waiver approval.

## Known limitations

- The development corpus is small and paraphrased, which can overestimate retrieval performance compared with heterogeneous PDFs.
- Filipino and Taglish vary by region, age, and context; two reviewers cannot establish nationwide representativeness.
- Static sources become stale, and government web pages can change without a version identifier.
- Typos are researcher-created and do not model all real user errors.
- No result should be generalized beyond the frozen corpus, benchmark, model configuration, and measured device.

## Licensing and access

The benchmark questions and project-authored annotations may be released under the repository license after institutional approval. Official-source text, images, PDFs, and maps remain subject to their agencies' terms. The manifest records rights status but does not grant redistribution permission. Geoportal/map downloads and other restricted materials must not be bundled without explicit permission.

## Versioning

Any question wording, gold evidence, split, source file, reviewer adjudication, or model-selection change requires a new dataset version. The locked test set may not be used for threshold tuning. Report all exclusions and preserve the pre-adjudication audit trail in restricted research storage.

