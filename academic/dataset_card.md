# Dataset Card: LIGTAS-AI Corpus and Multilingual Benchmark

**Status:** Planned/in construction; no final counts are claimed  
**Version:** 0.1 protocol  
**Languages:** English, Filipino, Taglish; source documents may be English or Filipino  
**Domain:** Static disaster-preparedness information in the Philippines  
**License:** Per-source; benchmark release subject to reviewer consent, institutional approval, and source rights

## Dataset summary

LIGTAS-AI has two related datasets:

1. a provenance-controlled corpus of 25–50 static official documents or web resources; and
2. a benchmark of 120 canonical information needs, each written in English, Filipino, and Taglish, for 360 query records.

The benchmark is designed to compare retrieval and selective-answering configurations. It is not a collection of real emergency conversations and must not be presented as representative of all Filipinos.

## Intended uses

- evaluate lexical, dense, and hybrid retrieval over the frozen corpus;
- evaluate abstention on corpus-unsupported questions;
- assess citation support and exact source locations;
- compare language variants while preserving intent grouping;
- profile an offline system on resource-constrained hardware; and
- support reproducible undergraduate thesis research.

## Out-of-scope uses

- training or evaluating live warning, prediction, dispatch, evacuation, diagnosis, or treatment systems;
- inferring individual risk or location;
- ranking people, communities, or language groups;
- claiming nationwide language coverage;
- replacing current instructions from PAGASA, PHIVOLCS, NDRRMC/OCD, local government, or emergency services; and
- evaluating generative fluency, because the target system is extractive.

## Corpus record schema

| Field | Type | Required | Meaning |
|---|---|---:|---|
| `source_id` | string | Yes | Stable project identifier, not derived from a local path |
| `agency` | string | Yes | Issuing government agency |
| `title` | string | Yes | Source title as published |
| `canonical_url` | URI | Yes | Official retrieval location |
| `acquired_at` | ISO 8601 date/time | Yes | Snapshot acquisition time with offset |
| `published_at` | date/null | Yes | Publication date if stated |
| `updated_at` | date/null | Yes | Official update date if stated |
| `hazards` | string array | Yes | Controlled hazard tags |
| `language` | enum | Yes | `en`, `fil`, `mixed`, or `other` |
| `media_type` | enum | Yes | `pdf` or `html` in v1 |
| `sha256` | string | Yes | Acquired file/normalized snapshot checksum |
| `rights_note` | string | Yes | Copyright/license/redistribution assessment |
| `include` | boolean | Yes | Final eligibility decision |
| `exclusion_reason` | string/null | Yes | Required when excluded |
| `page_or_section_count` | integer | Yes | Auditable source extent |
| `corpus_version` | string | Yes | Freeze version |

## Chunk schema

Each chunk contains `chunk_id`, `source_id`, ordinal position, exact PDF page number or web heading path, displayed page label when different, heading hierarchy, normalized text, sentence offsets, character offsets into the normalized source, token/word counts, hazard tags, language, and parser version. A chunk does not cross a PDF page.

## Benchmark JSONL schema

Every JSONL row is one language variant and includes:

| Field | Type | Meaning |
|---|---|---|
| `query_id` | string | Unique variant identifier |
| `canonical_intent_id` | string | Shared by three language variants |
| `language_variant` | enum | `en`, `fil`, or `taglish` |
| `hazard` | enum | Primary stratification label |
| `secondary_hazards` | array | Optional additional labels |
| `question` | string | Reviewed natural-language query |
| `answerability` | boolean | Whether frozen corpus directly supports an answer |
| `unsupported_reason` | enum/null | `absent`, `live`, `location`, `medical`, `emergency`, or `other_scope` |
| `gold_evidence` | array | Source/chunk/page/sentence/relevance/proposition records |
| `reference_answer` | string/null | Minimal evidence-bounded answer |
| `required_propositions` | array | Units used for citation recall |
| `difficulty` | enum | `direct`, `paraphrased`, or `compositional` |
| `reviewer_decisions` | array | Pseudonymous independent judgments and timestamps |
| `adjudication_status` | enum | `agreed`, `revised_agreed`, or `excluded` |
| `locked_split` | enum | `train`, `development`, or `test` |
| `record_version` | integer | Append-only revision number |

Example shape (illustrative values, not an actual benchmark item):

```json
{
  "query_id": "example_only",
  "canonical_intent_id": "example_only",
  "language_variant": "taglish",
  "hazard": "flood",
  "question": "[REVIEWED QUESTION GOES HERE]",
  "answerability": true,
  "unsupported_reason": null,
  "gold_evidence": [
    {
      "source_id": "[SOURCE]",
      "chunk_id": "[CHUNK]",
      "page_or_section": "[LOCATION]",
      "sentence_ids": ["[SENTENCE]"],
      "relevance": 2,
      "proposition_ids": ["p1"]
    }
  ],
  "reference_answer": "[EVIDENCE-BOUNDED ANSWER]",
  "required_propositions": [{"id": "p1", "text": "[PROPOSITION]"}],
  "difficulty": "paraphrased",
  "reviewer_decisions": [],
  "adjudication_status": "agreed",
  "locked_split": "train",
  "record_version": 1
}
```

## Collection and creation process

Official sources are acquired manually or by reproducible scripts after eligibility review. Checksums verify exact snapshots. The researcher drafts intent triplets from coverage analysis of the frozen corpus and from predefined unsupported categories. Reviewers validate independently; unresolved items are revised once or excluded and replaced. The benchmark is split only after review, with all three language variants grouped.

No query is copied from a private user conversation. No source is scraped from social media. No reviewer identity appears in the research dataset.

## Quality controls

- official-domain and provenance check for every source;
- visual parse comparison for every source and full verification of gold pages/sections;
- independent bilingual review of every query triplet;
- agreement statistics before adjudication;
- exact source-location and proposition validation;
- intent-grouped split and frozen checksum;
- duplicate and near-duplicate intent review;
- language-specific distribution and length summaries; and
- machine validation of required fields, enum values, IDs, and cross-references.

## Known and anticipated biases

- **Agency selection:** Government sources reflect agency mandates and official communication choices; other community knowledge is not represented.
- **Language coverage:** Filipino and Taglish do not represent Cebuano, Ilocano, Hiligaynon, Waray, or other Philippine languages.
- **Researcher drafting:** Synthetic questions may reflect the researcher’s vocabulary and expectations.
- **Reviewer sample:** Two bilingual adults cannot represent national language variation.
- **Hazard balance:** Equal benchmark quotas, if used, would not represent real-world hazard frequency.
- **Document language:** A corpus dominated by English may structurally favor English lexical search.
- **Freshness:** A frozen corpus ages; retrieval correctness does not imply current operational validity.
- **Class balance:** The planned 16.7% unsupported-intent share is an experimental design choice, not an estimate of real user traffic.

Mitigation consists of transparent distributions, independent review, language-disaggregated results, error examples, frozen provenance, and narrow claims—not a claim that bias has been removed.

## Privacy and ethics

The corpus is public official material. The benchmark is researcher-authored and reviewer-validated. Reviewer consent and identity mapping are stored outside the repository. Public records use random reviewer codes and contain no signatures, email addresses, demographic combinations, or free-text comments that could identify a reviewer. Institutional ethics determination precedes review activity.

## Maintenance and versioning

Use semantic dataset versions:

- patch: metadata correction with identical normalized evidence;
- minor: added sources/intents without changing existing records;
- major: changed source text, relevance labels, split membership, or schema.

Any minor or major change requires a new evaluation. Never overwrite a released checksum. Mark superseded versions and retain their result linkage.

## Access and licensing

The manifest, checksums, and benchmark may be released subject to institutional approval. Raw official files remain outside Git. Where source redistribution is unclear, release only URL, checksum, metadata, permitted excerpt, and reacquisition instructions. The model has its own license and is not bundled into the Git repository.

## Accountability and contact

Dataset author: **[RESEARCHER NAME AND INSTITUTIONAL CONTACT]**  
Adviser/data steward: **[ADVISER NAME AND CONTACT]**  
Issue process: GitHub issue for public metadata problems; private institutional email for ethical or sensitive concerns.

Replace placeholders before release and define a response window that the research team can actually meet.
