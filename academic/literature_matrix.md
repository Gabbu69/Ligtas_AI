# Literature Matrix and Gap Analysis

## Review method and boundaries

The working review prioritizes (a) Philippine laws and official policy, (b) official source agencies whose material may enter the corpus, and (c) primary peer-reviewed or proceedings papers for information retrieval, multilingual access, selective prediction, and evaluation. Searches and link verification were last refreshed on 15 July 2026. This is a focused design review rather than a claimed systematic review; database coverage, screening counts, and a PRISMA flow are therefore not asserted.

### Evidence matrix

| Source | Context / method | Key contribution used in this thesis | Limitation relative to LIGTAS-AI | Design implication |
|---|---|---|---|---|
| Republic of the Philippines (2010), [RA 10121](https://elibrary.judiciary.gov.ph/thebookshelf/showdocs/2/21121) | Philippine disaster-risk law | Establishes national DRRM policy, capacity building, preparedness, and community resilience | Legal mandate; does not evaluate information retrieval or AI | Frame the public-interest problem while avoiding claims of statutory compliance beyond the artifact’s scope |
| DOST (2022), [HNRDA 2022–2028](https://www.dost.gov.ph/phocadownload/Downloads/Resources/Quick_Links/HNRDA_2022-2028.pdf) | National R&D agenda | Identifies disaster risk reduction and climate change as cross-cutting and oriented toward science and technology for safer communities | Strategic agenda, not evidence that a specific application is effective | Align objectives with evidence, reproducibility, and resource-relevant technology |
| NDRRMC (2020), [NDRRMP 2020–2030](https://ndrrmc.gov.ph/attachments/article/4147/NDRRMP-Pre-Publication-Copy-v2.pdf) | National plan | Provides preparedness and governance context and potential static source material | Plan content may be high level and is not user-query evaluation data | Include only bounded preparedness passages with exact source locations |
| UNDRR (2015), [Sendai Framework](https://www.undrr.org/publication/sendai-framework-disaster-risk-reduction-2015-2030) | International policy framework | Priorities include understanding risk and enhancing preparedness | Global framework; does not prescribe an IR architecture | Connect accessible evidence to preparedness priorities without claiming outcome impact |
| PAGASA (n.d.-a), [Floods](https://www.pagasa.dost.gov.ph/learning-tools/floods) | Official educational web resource | Provides structured before/during/after flood information and distinguishes education from warnings | A page snapshot can become stale; some material may have complex page structure | Preserve heading, acquisition date, URL, and visible freshness; redirect live questions |
| PHIVOLCS (n.d.), [mandate and GIS portal](https://gisweb.phivolcs.dost.gov.ph/portal) | Official agency portal | Establishes authoritative hazard domains and preparedness mandate | Portal includes dynamic services not suitable for a frozen answer corpus | Use static eligible material only; never imitate live hazard assessment |
| Ponce de Leon (2020), [Typhoon Haiyan warning pathways](https://doi.org/10.1080/13669877.2019.1592212) | Qualitative analysis of two affected Philippine communities | Shows warning information can be understood differently through community-specific frames and pathways | Two communities; not a retrieval experiment; concerns warnings rather than a static corpus | Do not equate message availability with understanding; avoid behavior claims |
| Uekusa and Matthewman (2023), [multilingual disaster communication](https://doi.org/10.1016/j.ijdrr.2023.103589) | Conceptual synthesis | Treats language access and multilingual communication as a disaster-risk issue | Conceptual; does not establish which automated retrieval model works | Validate language variants with bilingual humans and report performance separately |
| Robertson and Zaragoza (2009), [BM25 and beyond](https://doi.org/10.1561/1500000019) | Probabilistic IR synthesis | Formal basis for BM25 and its term/document-length behavior | Mostly monolingual lexical retrieval; exact-match limitations remain | Use BM25 as transparent, efficient baseline and exact-term complement |
| Thakur et al. (2021), [BEIR](https://datasets-benchmarks-proceedings.neurips.cc/paper/2021/hash/65b9eea6e1cc6bb9f0cd2a47751a186f-Abstract-round2.html) | Evaluation across heterogeneous IR datasets and architectures | Shows BM25 is robust and neural gains vary by task/domain | Does not cover this Philippine corpus or natural Taglish | Require a local locked benchmark; do not select a model from leaderboard reputation |
| Wang et al. (2024), [multilingual E5](https://doi.org/10.48550/arXiv.2402.05672) | Technical report on contrastively trained multilingual embeddings | Provides a compact multilingual model family with efficiency/quality sizes | Broad multilingual evaluation does not validate Filipino disaster queries or quantized local performance | Use `multilingual-e5-small` as a candidate and measure, not presume, language performance |
| Muennighoff et al. (2023), [MTEB](https://doi.org/10.18653/v1/2023.eacl-main.148) | 58 datasets, eight embedding tasks, 112 languages | Demonstrates task-dependent embedding quality and value of broad reproducible benchmarking | General benchmark does not reproduce domain-specific relevance or Taglish use | Publish a domain-specific schema, split, metric set, and per-language outcomes |
| Zhang et al. (2019), [English–Tagalog CLIR](https://doi.org/10.18653/v1/P19-1306) | Deep bilingual reranking with small relevance sets | Shows English–Tagalog cross-language document retrieval benefits from combining neural and retrieval signals in its studied setting | Different corpus, query direction, architecture, resources, and evaluation | Treat Tagalog/Filipino CLIR as nontrivial; compare complementary sparse/dense signals |
| Zhao et al. (2019), [low-resource CLIR](https://doi.org/10.18653/v1/D19-6129) | Weakly supervised neural CLIR for Swahili and Tagalog | Shows relevance-scarce Tagalog retrieval can be studied with explicit evaluation | Translation-corpus supervision and task differ from static preparedness retrieval | Keep benchmark labels independent and avoid training a large task-specific network |
| Cormack et al. (2009), [RRF](https://doi.org/10.1145/1571941.1572114) | Rank-fusion experiments | Provides a simple score-scale-independent way to combine ranked lists | Original experiments do not involve multilingual disaster material | Predeclare RRF with conventional \(k=60\); compare against both components |
| Geifman and El-Yaniv (2017), [selective classification](https://papers.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html) | Selective prediction with reject option | Formalizes trading coverage for lower error through abstention | Image-classification setting and stronger risk guarantees than this small study can claim | Report coverage and error together; calibrate threshold without test access |
| Rajpurkar et al. (2018), [SQuAD 2.0](https://doi.org/10.18653/v1/P18-2124) | Reading-comprehension benchmark with adversarial unanswerable questions | Demonstrates the importance of testing whether a system should answer | Extractive QA dataset differs from IR and local safety routing | Include ordinary unsupported and fixed out-of-scope/safety intents |
| Järvelin and Kekäläinen (2002), [cumulated gain](https://doi.org/10.1145/582415.582418) | Graded ranking evaluation | Establishes gain-based ranking metrics that reward highly relevant documents near the top | Metric validity still depends on reliable relevance grades | Use adjudicated 0/1/2 grades and nDCG@5 with reviewer agreement reporting |
| Lewis et al. (2020), [RAG](https://papers.nips.cc/paper_files/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html) | Retrieval plus neural generation | Establishes retrieval as external non-parametric memory for knowledge-intensive NLP | Generation can introduce wording not present in evidence and is too heavy for this target | Deliberately omit generation; return bounded source sentences |
| Microsoft (n.d.), [ONNX quantization](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html) | Official runtime documentation | Documents dynamic 8-bit quantization support and transformer guidance | Documentation is not a performance guarantee on the target CPU | Measure accuracy/resource trade-offs on the actual artifact and hardware |
| Republic of the Philippines (2012), [Data Privacy Act](https://privacy.gov.ph/data-privacy-act/) | Philippine privacy law and principles | Supports minimizing collection and protecting personal information | Legal text; this manuscript is not a formal legal compliance opinion | Collect no user identity/location/query logs; separate consent identities from reviewer data |

## Thematic synthesis

### 1. Authority and freshness must be separate from retrieval quality

Government provenance can establish who issued a document; it does not establish that a frozen copy is current. A highly ranked old passage can be faithfully retrieved and still be unsuitable for a live decision. LIGTAS-AI therefore records both provenance and acquisition/update dates and routes live requests away from the offline corpus.

### 2. Multilingual support is an evaluation question

The disaster-communication literature supports reducing language barriers, and multilingual embedding research supplies plausible technical tools. Neither establishes performance for natural Filipino and Taglish disaster questions. Human-reviewed variants and language-disaggregated metrics are necessary to keep “multilingual” from becoming an unsupported product label.

### 3. Sparse and dense retrieval have complementary failure modes

BM25 is strong for exact terms, agency labels, acronyms, and rare hazard names. Dense retrieval may bridge paraphrase and cross-language wording but can favor topical similarity over answer sufficiency. RRF is a low-complexity way to test whether the rankings complement one another. Only the locked comparison determines whether that complementarity appears here.

### 4. Refusal is a first-class outcome

A system evaluated only on answerable questions is rewarded for always returning something. Selective-prediction and unanswerable-QA research motivate explicit negatives. LIGTAS-AI distinguishes ordinary corpus insufficiency from safety routing and reports both refusal quality and answerable coverage.

### 5. Evidence presentation is part of correctness

A result list is not the same as a supported answer. LIGTAS-AI constrains output to one or two source sentences and tests citation location and support. This improves inspectability, but reviewers must still judge missing qualifications and incomplete evidence.

## Precise research gap

The reviewed sources do not provide an evaluated, reproducible answer to the following question:

> On a frozen corpus of official Philippine disaster-preparedness material, how do BM25, a compact quantized multilingual dense retriever, RRF hybrid retrieval, and calibrated selective hybrid retrieval compare for English, Filipino, and natural Taglish information needs when relevance, citations, unsupported questions, typographical noise, and low-end CPU resource use are measured together?

The thesis contribution is bounded to answering that question. It does not claim a new foundational retrieval algorithm, a complete disaster ontology, an emergency-warning system, or demonstrated changes in human preparedness.

## Literature-driven design decisions

| Decision | Rationale from literature | How it is tested or controlled |
|---|---|---|
| Keep BM25 as a baseline | Strong lexical baselines remain competitive across heterogeneous tasks | Same chunks and top-k as dense/hybrid; report all metrics |
| Use small multilingual E5 as a candidate | Explicit multilingual training and a small model option | Quantized CPU artifact; per-language locked evaluation |
| Fuse with RRF | Avoid incomparable BM25/cosine score scales | Fixed \(k=60\), top-50 lists, no test tuning |
| Add unsupported questions | Always-answer evaluation hides risk | 20/120 intents unsupported, grouped across languages |
| Calibrate abstention | Selective prediction requires coverage/error trade-off | Fixed train/dev/test process and threshold rule |
| Return extractive evidence | Reduce unsupported generation and expose provenance | Maximum two sentences; automatic location checks and human support labels |
| Measure nDCG@5, Recall@5, and MRR | Relevance presence and rank order are different constructs | Graded adjudicated evidence and intent-clustered CIs |
| Profile the actual laptop | Runtime claims do not transfer from documentation | Recorded hardware, cold/warm protocol, peak RAM and disk breakdown |

## Search updates required before final defense

1. Re-run focused searches for 2025–2026 peer-reviewed work on Filipino/Taglish embeddings, multilingual disaster communication, and citation-grounded retrieval.
2. Add only sources that materially affect the method or interpretation; do not inflate the bibliography with unrelated chatbot papers.
3. Verify all official corpus URLs and document versions on the corpus freeze date.
4. Record databases, queries, dates, screening counts, and inclusion criteria if the adviser requires the review to be upgraded to a systematic or scoping review.
5. Reconcile every in-text citation with [references.md](references.md) before export.
