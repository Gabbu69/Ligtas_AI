# LIGTAS-AI Defense Deck Outline

**Length:** 17 slides  
**Target delivery:** 12–15 minutes plus demonstration and questions  
**Status:** Slides 13–15 contain result placeholders and must not be shown as findings until populated from the locked run

Design guidance: use a restrained high-contrast palette, one visual idea per slide, ≥28 pt body text, and source labels in the footer. Do not use animated “AI brain” imagery. The strongest visual identity is an evidence path from official source to cited response.

## Slide 1 — Title and one-sentence thesis

**On slide**

- *LIGTAS-AI*
- Selective Hybrid Retrieval for Citation-Grounded English–Filipino–Taglish Disaster Preparedness on Resource-Constrained Computers
- **[Researcher] · [Program] · [Institution] · [Adviser]**
- “Find official evidence—or clearly decline to answer.”

**Visual:** Three small query bubbles (English, Filipino, Taglish) converging on one cited official passage.

**Speaker notes (35 seconds)**

“Good [morning/afternoon]. LIGTAS-AI is not a generative emergency chatbot. It is an offline information-retrieval study. It asks whether a low-end computer can search static official preparedness documents across English, Filipino, and Taglish, return exact evidence, and abstain when evidence is insufficient.”

## Slide 2 — The actual problem

**On slide**

- Official preparedness knowledge exists, but is distributed across agencies and formats.
- Users may paraphrase, code-switch, misspell, or ask in another language.
- A plausible answer without evidence is unacceptable in a safety-adjacent domain.
- Cloud dependence and large models do not fit every student/user device.

**Visual:** User question → vocabulary/language gap → many official documents.

**Footer sources:** RA 10121; DOST HNRDA; PAGASA; PHIVOLCS.

**Speaker notes (50 seconds)**

“The thesis does not claim the government lacks information. PAGASA, PHIVOLCS, and NDRRMC publish authoritative material. The computer-science problem is finding the correct bounded passage when the question and document do not share exact wording. A second problem is knowing when not to answer.”

## Slide 3 — Research gap and novelty

**On slide**

| Known | Unresolved here |
|---|---|
| BM25 is a strong lexical baseline | How it performs on this official Philippine corpus |
| Multilingual E5 supports many languages | Whether it works for Filipino and natural Taglish here |
| RRF can fuse rankings | Whether sparse+dense complement each other here |
| Selective prediction supports abstention | Whether a small calibrated gate reduces unsupported answers here |

**Contribution:** reviewed multilingual benchmark + controlled comparison + cited offline prototype + hardware profile.

**Speaker notes (55 seconds)**

“I am not claiming to invent BM25, embeddings, RRF, or logistic regression. The novelty is their rigorously evaluated combination in a specific under-studied setting, plus a new 120-intent benchmark and evidence/refusal/resource evaluation.”

## Slide 4 — Objectives, questions, and hypotheses

**On slide**

- Compare BM25, dense E5, and RRF hybrid on Recall@5, MRR, nDCG@5.
- Compare English, Filipino, and Taglish variants.
- Test gated versus ungated hybrid on unsupported-answer rate.
- Measure citation support, typo robustness, latency, RAM, startup, and disk.

**Primary hypotheses:** hybrid MRR improvement; language effect; gated unsupported-answer reduction.

**Speaker notes (50 seconds)**

“The primary outcome is MRR for direct evidence. I also report Recall@5 and nDCG@5 because finding evidence and ranking the best evidence first are different. The language test is non-directional; I do not assume which variety will be easiest.”

## Slide 5 — Scope and safety boundary

**On slide**

**In scope:** static, general educational preparedness; seven hazard groupings; official frozen sources.

**Out of scope:**

- current forecasts or alerts;
- hazard prediction or individualized risk;
- evacuation routes or shelter availability;
- emergency dispatch;
- diagnosis or treatment.

**Three states:** `answered` · `abstained` · `safety_redirect`

**Visual:** Clear boundary box; current/urgent requests leave the box toward official live channels.

**Speaker notes (55 seconds)**

“This boundary is part of the system architecture, not a footnote. Safety redirects happen before learned answerability. The offline date remains visible. An answer must contain a citation; otherwise it cannot be an answered response.”

## Slide 6 — Conceptual framework

**On slide**

Inputs → Retrieval and selective evidence process → Observable response → Evaluation feedback

- Inputs: official documents, multilingual intents, reviewer labels, hardware constraints.
- Process: parse, sparse+dense retrieve, fuse, gate, extract, cite.
- Output: answer, abstention, or redirect.
- Evaluation: relevance, citation, refusal, robustness, efficiency.

**Visual:** Use the compact IPOE diagram from `diagrams/data_flow.md`.

**Speaker notes (45 seconds)**

“The conceptual point is that access quality has two parts: retrieving evidence and declining unsupported requests. More answers are not automatically better, so coverage and error are reported together.”

## Slide 7 — Technical architecture

**On slide**

- FastAPI + Jinja + vanilla JavaScript
- SQLite metadata + FTS5/BM25
- Quantized ONNX `multilingual-e5-small`, CPU only
- RRF with `k=60`
- L2 logistic gate
- Extractive answer: maximum two source sentences

**Visual:** Architecture diagram from `diagrams/architecture.md`, emphasizing local/offline boundary.

**Speaker notes (65 seconds)**

“Both retrieval branches see identical chunks. RRF uses ranks, not incompatible raw BM25 and cosine scores. The gate uses retrieval-strength and separation features. There is no generative language model, so every returned answer sentence maps directly to a source sentence.”

## Slide 8 — Official corpus and provenance

**On slide**

- 25–50 static items from eligible Philippine government sources.
- Hazards: typhoon, flood, earthquake, tsunami, volcano, landslide, general preparedness.
- Manifest: agency, title, URL, dates, tags, rights note, SHA-256.
- PDF chunks cannot cross pages; web chunks preserve heading paths.
- Raw PDFs and generated indexes excluded from Git.

**Status panel:** Final observed source/chunk counts: **PENDING CORPUS FREEZE**

**Speaker notes (50 seconds)**

“Authority, freshness, and retrieval relevance are separate. The manifest establishes provenance and version. The interface displays acquisition/update dates because a correctly retrieved frozen passage is not automatically current operational guidance.”

## Slide 9 — New multilingual benchmark

**On slide**

- 120 canonical intents: 100 answerable + 20 unsupported.
- English + Filipino + Taglish = 360 query records.
- Train/dev/test at intent level: 72/24/24 canonical intents.
- Difficulty: direct, paraphrased, compositional.
- Two independent bilingual adult reviewers; adjudicate/rewrite/exclude.

**Visual:** One intent card with three language variants kept together through the split.

**Speaker notes (65 seconds)**

“The canonical intent is the unit of splitting and statistics. Keeping all translations together prevents leakage and prevents me from pretending 360 queries are 360 independent ideas. Reviewers judge naturalness, equivalence, answerability, relevance, and proposition support before the test is opened.”

## Slide 10 — Experimental conditions

**On slide**

| Condition | Sparse | Dense | RRF | Gate |
|---|:---:|:---:|:---:|:---:|
| BM25 | ✓ |  |  |  |
| Dense |  | ✓ |  |  |
| Hybrid | ✓ | ✓ | ✓ |  |
| Hybrid + gate | ✓ | ✓ | ✓ | ✓ |

Fixed: same corpus/chunks, top 50 per branch, RRF `k=60`, deterministic ties.

**Speaker notes (50 seconds)**

“The comparison isolates the contribution of each branch and of abstention. The dense model is not fine-tuned on the test. The logistic gate is fitted on train; its threshold is chosen once on development data using a fixed unsupported-error and coverage rule.”

## Slide 11 — Evidence and refusal policy

**On slide**

```text
Urgent/live/location/medical? → safety_redirect
Otherwise retrieve → gate below threshold? → abstained
Otherwise select ≤2 exact sentences → validate citations → answered
```

Gate development target: unsupported-answer rate ≤5% and answerable coverage ≥70%; fixed fallback if unattainable.

**Speaker notes (60 seconds)**

“The threshold rule is set before test access. I will not tune until a desired number appears. Also, a safety redirect is not learned: urgent and excluded intents follow fixed reviewed rules. Citation serialization is an invariant, so technical citation failure becomes abstention.”

## Slide 12 — Metrics and analysis

**On slide**

- Retrieval: Recall@5, MRR, nDCG@5.
- Selective: unsupported-answer rate, answerable coverage, refusal precision/recall/F1.
- Evidence: location validity, citation precision/recall.
- Robustness: clean versus deterministic one-typo query.
- Efficiency: cold start, warm median/p95/max, peak RAM, index/model/disk.
- Inference: 10,000 canonical-intent-clustered bootstrap samples; Holm-adjusted primary tests.

**Speaker notes (60 seconds)**

“Clustering keeps the three language variants together in resampling. Raw counts are especially important for unsupported and safety cases because the test denominators are small. I will report confidence intervals and effect sizes, not just winners.”

## Slide 13 — Retrieval and language results

> **Do not present as a result until populated.**

**On slide**

- One grouped plot for MRR/Recall@5/nDCG@5 by system.
- One compact per-language hybrid plot with 95% intervals.
- Callout: hybrid-minus-best-baseline MRR difference, CI, adjusted p.
- Footer: corpus, benchmark, model, configuration, commit IDs.

**Current content:** `PENDING LOCKED EVALUATION — NO RESULT CLAIMED`

**Speaker notes template (75 seconds)**

“On the locked test, [system] produced [metric and CI]. The preregistered hybrid contrast was [difference, CI, adjusted p], so I [reject/do not reject] H01. The language analysis [did/did not] detect an omnibus difference. The important error pattern was [traceable category]. These findings apply only to the frozen corpus and benchmark.”

## Slide 14 — Refusal, safety, and citation results

> **Do not present as a result until populated.**

**On slide**

- Ungated versus gated unsupported-answer rate.
- Answerable coverage next to refusal F1—never one without the other.
- Safety routing confusion matrix.
- Citation precision/recall and dominant error type.

**Current content:** `PENDING LOCKED EVALUATION — NO RESULT CLAIMED`

**Speaker notes template (75 seconds)**

“The gate changed unsupported answers from [x/y] to [x/y] and answerable coverage from [x/y] to [x/y]. H03 was [decision]. The safety suite had [count] urgent cases incorrectly answered. Citation review found [values], with [error type] as the main limitation. If any urgent fixture was answered, I will state that the system is not deployment-ready.”

## Slide 15 — Resource feasibility and offline proof

> **Do not present as a result until populated.**

**On slide**

| Measure | Target | Observed |
|---|---:|---:|
| Peak RAM | ≤1.2 GB | **PENDING** |
| Installed footprint | ≤1.5 GB | **PENDING** |
| Cold start | ≤45 s | **PENDING** |
| Warm p95 | ≤5 s | **PENDING** |

Include actual CPU/RAM/OS, offline smoke timestamp, and active mode.

**Speaker notes template (60 seconds)**

“These are acceptance targets, not results I can assume. The actual target device was [profile]. Under the documented controlled run, [measurements]. [Targets] were missed; I preserve those misses because feasibility is part of the research question.”

## Slide 16 — Contributions, limitations, and responsible claim

**On slide**

**Contributions**

- reviewed 360-query multilingual benchmark;
- reproducible sparse/dense/hybrid/selective comparison;
- citation-grounded offline prototype;
- low-end hardware and failure analysis.

**Limits**

- small curated corpus/test set;
- two reviewers;
- static information only;
- three language styles, not national coverage;
- retrieval metrics do not measure real preparedness.

**Speaker notes (60 seconds)**

“The responsible claim is narrow: this study measures retrieval, evidence, refusal, and feasibility in one frozen setting. It does not show that people become safer, that the system understands disasters, or that it can replace government channels.”

## Slide 17 — Conclusion and transition to demo

**On slide before results exist**

- LIGTAS-AI makes the AI contribution testable: semantic retrieval, fusion, calibration, and abstention.
- It makes every ordinary answer inspectable through exact evidence.
- The final conclusion depends on the locked results, including negative findings.
- **Demo:** answer → citation inspection → abstention → safety redirect → offline health.

**After evaluation:** replace first three bullets with the three strongest supported findings, each with one number/CI.

**Speaker notes (45 seconds)**

“The project’s central principle is simple: retrieve official evidence or disclose that the system cannot support an answer. I will now demonstrate the three response states and the offline health information. I will use fixed non-personal questions and will not present the demo as a live emergency test.”

## Optional backup slides

Keep these after the main deck, not counted in 17:

1. exact RRF formula and hand-worked example;
2. logistic gate features and threshold selection;
3. corpus inclusion/exclusion flow;
4. reviewer rubric and agreement formulas;
5. complete per-language/per-hazard tables;
6. error taxonomy examples;
7. privacy/data-flow diagram;
8. dependency/model licenses and reproducibility manifest; and
9. deviations from protocol.

## Final deck integrity checklist

- [ ] Replace all identity/institution placeholders.
- [ ] Replace `PENDING` only from generated result artifacts.
- [ ] Every empirical chart shows denominators and uncertainty where applicable.
- [ ] Targets are visually labeled as targets, not baselines/results.
- [ ] Current/live agency links are verified on defense day.
- [ ] Screenshot data contains no private query or reviewer identity.
- [ ] Deck and demo name the actual active retrieval mode.
- [ ] Slide 17 claims exactly match Chapter 5.
