# LIGTAS-AI

## Selective Hybrid Retrieval for Citation-Grounded English–Filipino–Taglish Disaster Preparedness on Resource-Constrained Computers

**A Thesis Presented to the Faculty of [COLLEGE / DEPARTMENT]**  
**[INSTITUTION]**

In Partial Fulfillment of the Requirements for the Degree  
**[DEGREE PROGRAM]**

by  
**[RESEARCHER NAME]**

Adviser: **[ADVISER NAME AND CREDENTIALS]**  
Submission date: **[MONTH YEAR]**

---

> **Integrity notice — 15 July 2026.** Chapters 1–3 are complete as a research protocol. Chapter 4 contains no observed results; all tables are labeled `PENDING`. Chapter 5 is provisional and must be rewritten after the locked evaluation. The title-page fields and any school-specific front matter remain placeholders.

## Approval Sheet

This thesis, entitled *LIGTAS-AI: Selective Hybrid Retrieval for Citation-Grounded English–Filipino–Taglish Disaster Preparedness on Resource-Constrained Computers*, prepared and submitted by **[RESEARCHER NAME]**, in partial fulfillment of the requirements for **[DEGREE]**, has been examined and is recommended for acceptance and approval.

**[SIGNATURE BLOCKS REQUIRED BY THE INSTITUTION]**

## Declaration of Originality

The researcher declares that the study design, software, benchmark, analysis, and manuscript will be reported honestly; that official source documents and prior research will be cited; that generated text and code will be reviewed by the researcher; and that no unobserved result will be represented as empirical evidence. Any institutional disclosure required for the use of AI-assisted tools must be added here before submission.

## Acknowledgments

**[Complete only with the names and contributions of people who consent to be acknowledged.]**

## Proposal Abstract

Access to understandable and trustworthy disaster-preparedness information is important in a multilingual, hazard-exposed country, yet ordinary search interfaces can fail when a question and an official source use different words or languages. Generative chatbots may answer fluently without providing adequate evidence, while cloud-dependent systems can be unsuitable where connectivity and computing resources are limited. This study proposes LIGTAS-AI, an offline, citation-grounded information-retrieval system for static disaster-preparedness guidance in English, Filipino, and Taglish. The system will index 25–50 versioned documents from Philippine government sources. It will compare a lexical baseline implemented with SQLite FTS5/BM25, a quantized `multilingual-e5-small` dense retriever, reciprocal-rank fusion, and hybrid retrieval with a calibrated answerability gate. Rather than generating new advice, LIGTAS-AI will return at most two evidence sentences from retrieved official sources with agency, document, page or section, and excerpt citations. It will abstain when the indexed evidence is insufficient and will redirect requests for live conditions, evacuation routing, diagnosis, or emergency dispatch to current official channels.

The planned benchmark contains 120 canonical information needs—100 answerable and 20 unsupported—each expressed in English, Filipino, and Taglish, yielding 360 query records. Two independent bilingual adult reviewers will validate naturalness, answerability, and gold evidence before a canonical-intent-level split is locked. Retrieval effectiveness will be evaluated using Recall@5, mean reciprocal rank, and nDCG@5. Selective behavior, citation quality, typo robustness, latency, memory, startup time, index size, and disk footprint will also be measured. Clustered bootstrap confidence intervals will preserve dependence among the three language versions of each intent. The study is expected to contribute a reproducible multilingual benchmark, an evidence-first offline prototype, and empirical guidance on whether hybrid retrieval and calibrated abstention improve access to official preparedness information on a low-end computer. No outcome is claimed before completion of the registered evaluation.

**Keywords:** disaster preparedness, cross-language information retrieval, Filipino, Taglish, hybrid retrieval, selective prediction, citation grounding, offline artificial intelligence

---

# Chapter 1

## The Problem and Its Background

### Background of the Study

The Philippines institutionalized disaster risk reduction and management through Republic Act No. 10121, which emphasizes risk reduction, preparedness, community resilience, and access to relevant information (Republic of the Philippines, 2010). The Sendai Framework likewise identifies understanding disaster risk and enhancing preparedness as priorities for action (United Nations Office for Disaster Risk Reduction [UNDRR], 2015). In the national research agenda, the Department of Science and Technology (DOST, 2022) frames disaster risk reduction and climate change as a cross-cutting concern and identifies science, technology, and innovation for safer communities as the desired outcome.

Philippine agencies already publish authoritative materials. The Philippine Atmospheric, Geophysical and Astronomical Services Administration (PAGASA) provides learning resources and safety guidance for floods and tropical cyclones. The Philippine Institute of Volcanology and Seismology (PHIVOLCS) provides information concerning earthquakes, volcanoes, tsunamis, and related geotectonic hazards. The National Disaster Risk Reduction and Management Council (NDRRMC) publishes national plans and preparedness material. The problem addressed by this study is therefore not the absence of official knowledge. It is the difficulty of retrieving the right, bounded passage from a distributed collection when the user’s vocabulary or language differs from the document.

Language matters in disaster communication. Uekusa and Matthewman (2023) argue that multilingual communication must be treated as part of disaster risk reduction rather than as a cosmetic translation step. Philippine work after Typhoon Haiyan showed that communities could interpret warning information differently because messages passed through different social and epistemic frames (Ponce de Leon, 2020). These findings do not establish that a search application will change preparedness behavior; they do justify examining whether evidence can be made easier to find in locally used language forms.

Conventional lexical search is transparent and efficient, but exact-term matching can miss paraphrases and cross-language equivalence. Dense retrieval represents queries and passages in a shared vector space and may recover semantically related text. However, broad multilingual model coverage does not prove adequate performance for Filipino or code-switched Taglish in this domain. Benchmark research also shows that no embedding method dominates all tasks and that BM25 remains a robust baseline (Muennighoff et al., 2023; Thakur et al., 2021). A controlled comparison on the intended language and corpus is therefore necessary.

The study proposes a selective hybrid system. BM25 and a compact multilingual embedding model produce independent rankings; reciprocal-rank fusion (RRF) combines ranks without requiring their raw scores to share a scale (Cormack et al., 2009). A logistic answerability model then estimates whether retrieved evidence is sufficient. Selective prediction formalizes the choice to abstain rather than make a high-risk prediction when confidence is inadequate (Geifman & El-Yaniv, 2017). LIGTAS-AI applies that principle to evidence retrieval: an unsupported question should receive an explicit limitation message, not a plausible but uncited answer.

The proposed application is intentionally modest in computational scope. It uses CPU inference, a quantized ONNX embedding model, SQLite, FastAPI, server-rendered HTML, and vanilla JavaScript. It has no generative language model, paid API, account system, background user logging, or dependency on a remote database. Its evidence-first design allows a response to be inspected against the source passage and supports evaluation on a resource-constrained laptop.

### Statement of the Problem

Official preparedness information is fragmented across documents and websites, while users may formulate the same information need in English, Filipino, or Taglish. An offline lexical system may be efficient but brittle to vocabulary mismatch. A dense system may bridge semantic or language differences but can retrieve topically related yet non-answering passages. A fluent generative interface would add a further risk of unsupported wording. There is a need to determine, using a locked multilingual benchmark, whether a small hybrid retriever with calibrated abstention can improve evidence retrieval without exceeding the practical limits of a low-end computer.

### Research Questions

1. How do BM25, quantized multilingual dense retrieval, and RRF hybrid retrieval compare on Recall@5, mean reciprocal rank (MRR), and nDCG@5 for answerable disaster-preparedness questions?
2. How does retrieval performance vary among English, Filipino, and Taglish query variants?
3. Does adding a calibrated answerability gate reduce the unsupported-answer rate while retaining useful answer coverage and acceptable refusal precision, recall, and F1?
4. To what extent are returned citations correct and sufficient with respect to the independently validated gold evidence?
5. How robust are the retrieval configurations to controlled typographical noise?
6. Can the selected configuration meet the declared resource targets on the target laptop: no more than 1.2 GB application RAM, no more than 1.5 GB installed project/model footprint, no more than 45 seconds cold startup, and no more than 5 seconds warm p95 query latency?

### Hypotheses

All confirmatory comparisons will use the locked test split and canonical-intent-clustered bootstrap 95% confidence intervals. The significance level is \(\alpha=.05\); the three predeclared primary superiority tests will use Holm correction. Effect estimates and confidence intervals will be reported even when a null hypothesis is not rejected.

- **H01:** RRF hybrid retrieval does not improve macro MRR over the better of BM25 and dense retrieval on answerable test queries.  
  **H1a:** RRF hybrid retrieval improves macro MRR over the better individual retriever.
- **H02:** Query language is not associated with a difference in hybrid nDCG@5.  
  **H2a:** At least one of English, Filipino, and Taglish differs in hybrid nDCG@5. This is an omnibus, non-directional test followed by descriptive pairwise intervals.
- **H03:** The calibrated gate does not reduce unsupported-answer rate relative to ungated hybrid retrieval.  
  **H3a:** The calibrated gate reduces unsupported-answer rate relative to ungated hybrid retrieval.

The remaining metrics are secondary or diagnostic and will not be used to retroactively redefine the primary outcome.

### General Objective

To design, implement, and evaluate an offline, citation-grounded, selective hybrid retrieval system for English, Filipino, and Taglish disaster-preparedness questions on a resource-constrained computer.

### Specific Objectives

1. Curate and version a 25–50-document corpus of static preparedness material from official Philippine sources.
2. Construct and independently validate a 360-record benchmark grouped into 120 canonical intents.
3. Implement BM25, quantized multilingual dense retrieval, RRF fusion, extractive evidence selection, and a calibrated answerability gate.
4. Compare retrieval, selective-answering, citation, robustness, and efficiency outcomes under a locked protocol.
5. Provide an accessible offline web interface that exposes its sources, corpus date, citations, and limitations.
6. Release reproducible code, documentation, instruments, and actual results subject to institutional and source-license requirements.

### Significance of the Study

**Residents and students.** The prototype may make static, general preparedness material easier to search across common language forms. It is not a replacement for current warnings, local instructions, or professional services.

**Disaster-risk communicators.** The benchmark and error analysis may identify terms, translations, and question types for which official material is difficult to retrieve.

**Computer science researchers and students.** The study supplies an end-to-end example of multilingual IR evaluation, selective prediction, citation verification, and efficiency profiling without requiring a GPU or paid API.

**Educational institutions.** The project demonstrates a defensible AI thesis in which the contribution is measured behavior and trustworthy system design, rather than a claim that a chatbot is intelligent.

**Future researchers.** The schema, instruments, split strategy, and ablation plan can support replication with additional Philippine languages, hazards, or agencies.

### Scope and Delimitations

The corpus will contain 25–50 static, publicly accessible documents or official learning pages from PAGASA, PHIVOLCS, NDRRMC/OCD, DOST, and other included Philippine government entities. It will cover typhoons, floods, earthquakes, tsunamis, volcanic hazards, landslides, and general preparedness. Corpus inclusion requires identifiable provenance, a stable title or page, an acquisition date, a retrievable URL, and text suitable for page- or section-grounded citation.

The benchmark will contain 120 canonical intents: 100 answerable by the frozen corpus and 20 unsupported or out of scope. Each intent will have independently reviewed English, Filipino, and Taglish versions. The unit of splitting and resampling is the canonical intent, so translated variants cannot leak across train, development, and test sets.

The system provides static educational information only. It excludes live forecasts and bulletins, real-time sensor data, hazard prediction, individualized risk assessment, evacuation-route selection, emergency dispatch, diagnosis, treatment, legal advice, and user accounts. It will not infer a user’s location, ask for personal information, or record question text in background logs. It will direct time-sensitive users to the latest official agency channel and urgent cases to Philippine emergency services.

The study evaluates retrieval effectiveness and system behavior, not long-term learning, risk perception, disaster readiness, or real-world emergency outcomes. The two bilingual reviewers validate benchmark artifacts; they are not a representative user-effectiveness sample. The prototype initially supports English, Filipino, and Taglish, not all Philippine languages.

### Definition of Terms

**Abstention.** A deliberate `abstained` response when indexed evidence is insufficient for an ordinary answer.

**Answerability.** Whether the frozen corpus contains evidence that directly supports a bounded answer to the question.

**BM25.** A probabilistic lexical ranking function used through SQLite FTS5 as the sparse baseline.

**Canonical intent.** One language-independent information need linked to three language variants; it is the grouping unit for splitting and statistical resampling.

**Citation correctness.** The degree to which a cited passage supports the answer attributed to it.

**Citation grounding.** Returning source identity and location together with an answer composed only from retrieved evidence.

**Dense retrieval.** Ranking by vector similarity between query and passage embeddings.

**Evidence sentence.** A sentence copied from an indexed source and selected to answer a question; the application returns no more than two.

**Filipino.** The national language variety used in the benchmark’s Filipino variants; reviewer instructions distinguish it from literal word-for-word translation.

**Hybrid retrieval.** Fusion of BM25 and dense ranked lists using RRF.

**Offline-ready.** Able to serve the indexed application and model without network access after one-time installation and corpus/model preparation.

**Resource-constrained computer.** The actual target laptop profiled in this study; its CPU, installed RAM, operating system, storage, and background-load conditions will be recorded in Chapter 4.

**Safety redirect.** A `safety_redirect` response for live, urgent, individualized, or expressly excluded requests.

**Taglish.** Natural code-switching between Tagalog/Filipino and English, validated for naturalness rather than generated by mechanical token substitution.

### Conceptual Framework

The study follows an input–process–output–evaluation framework.

- **Inputs:** versioned official documents; multilingual questions; page/section metadata; reviewer judgments; and target hardware constraints.
- **Process:** parse and chunk sources; create lexical and dense indexes; retrieve independently; fuse ranks; estimate answerability; extract evidence; attach citations; abstain or redirect when required.
- **Outputs:** answered, abstained, or safety-redirected responses; citations; retrieval traces without user identity; and reproducible experiment artifacts.
- **Evaluation and feedback:** retrieval, refusal, citation, robustness, latency, memory, and size metrics inform selection of the deployed configuration. Errors feed corpus and interface recommendations but never alter the locked test set.

The framework assumes that access quality depends on both *finding relevant evidence* and *declining to answer without it*. It does not assume that more answers are always better. Coverage and error must be considered together.

### Technical Framework

The lexical branch ranks indexed chunks using SQLite FTS5’s BM25 implementation. The dense branch uses `multilingual-e5-small`, exported to ONNX and dynamically quantized for CPU execution. Queries and passages follow the model’s documented input prefixes; embeddings are normalized and compared by cosine similarity. RRF combines each document chunk’s rank in the two lists:

\[
RRF(d)=\sum_{r\in R}\frac{1}{k+r(d)}
\]

where \(R\) is the set of component rankings, \(r(d)\) is the one-based rank of chunk \(d\), and the preregistered constant is \(k=60\). The answerability model is L2-regularized logistic regression over retrieval-strength and separation features. It is fit on the training split; its threshold is selected once on development data to minimize unsupported answers subject to the acceptance rule in Chapter 3. The test split remains inaccessible until implementation and threshold choices are frozen.

The system never asks a language model to synthesize advice. It chooses up to two sentences from the top supported chunks, preserving their wording and source location. This design makes answer provenance observable but does not guarantee that the source itself is current or complete; corpus dates and limitations therefore remain visible.

---

# Chapter 2

## Review of Related Literature and Systems

### Disaster Preparedness as an Information-Access Problem

Republic Act No. 10121 establishes a national policy of strengthening institutional and community capacities for disaster risk reduction and management (Republic of the Philippines, 2010). At the international level, the Sendai Framework includes understanding disaster risk and preparedness for effective response among its priorities (UNDRR, 2015). DOST’s Harmonized National Research and Development Agenda links disaster-risk research to evidence, societal needs, and safer communities (DOST, 2022). These sources support the social relevance of preparedness communication but do not establish the efficacy of a particular software intervention.

PAGASA and PHIVOLCS already provide public educational material and current hazard services. PAGASA’s flood learning page, for example, separates guidance before, during, and after floods and distinguishes educational content from warning bulletins (PAGASA, n.d.-a). PHIVOLCS publishes hazard and preparedness information within its mandate for earthquakes, volcanoes, tsunamis, and related phenomena (PHIVOLCS, n.d.). These agencies remain the authority; LIGTAS-AI is a bounded retrieval layer over frozen copies of eligible static content.

Disaster communication is not a simple transmission channel. Ponce de Leon (2020) found that two communities affected by Typhoon Haiyan understood warning information through different frames and information paths. Uekusa and Matthewman (2023) identify language access as a structural disaster-risk concern. Their work motivates multilingual access and careful wording, while also warning against assuming that a translated message is automatically understood or actionable. Accordingly, this study measures retrieval relevance and naturalness rather than claiming changes in community behavior.

### Lexical Retrieval and BM25

BM25 estimates relevance using term occurrence, inverse document frequency, and document-length normalization (Robertson & Zaragoza, 2009). Its strengths in this project are low resource use, inspectability, and sensitivity to exact agency terms, acronyms, and hazard names. BEIR’s heterogeneous evaluation found BM25 to be a strong zero-shot baseline and showed that higher-complexity approaches do not uniformly dominate across domains (Thakur et al., 2021). This supports retaining BM25 as an experimental condition, not treating it as an obsolete control.

Lexical retrieval is limited when users paraphrase a source, misspell a word, code-switch, or ask in a language different from the indexed passage. Filipino morphology and Taglish variation may amplify mismatch. These are hypotheses to test on the project benchmark, not reasons to presume dense retrieval will win.

### Dense and Cross-Language Retrieval

Dense retrieval maps queries and passages to continuous vectors. Multilingual E5 models were trained on large multilingual text-pair collections, with small, base, and large variants intended to trade efficiency against quality (Wang et al., 2024). The model family’s broad evaluation supports it as a candidate but does not provide a disaster-preparedness benchmark for Filipino and natural Taglish. MTEB also demonstrates that embedding performance is task dependent (Muennighoff et al., 2023).

Tagalog has appeared in low-resource cross-language IR research. Zhao et al. (2019) evaluated weak supervision for Tagalog CLIR, while Zhang et al. (2019) evaluated bilingual representations for English–Tagalog retrieval. These studies establish that Tagalog retrieval is a legitimate research problem and that lexical evidence can complement neural signals. They differ from LIGTAS-AI in corpus, direction, model, query style, preparedness domain, and offline hardware constraints; their numerical results must not be transferred to this study.

### Hybrid Retrieval and Reciprocal-Rank Fusion

Sparse and dense retrievers capture different relevance signals. Raw BM25 and cosine scores are not directly comparable, making fixed score addition sensitive to normalization. RRF combines ordinal ranks and was found by Cormack et al. (2009) to be an effective, simple fusion method. It is suitable for a small thesis system because it has one conventional constant and no additional neural training requirement.

Hybrid retrieval can still return a topically related passage that does not answer the question. Fusion therefore addresses candidate ranking, not answerability. This distinction motivates a separate gate and explicit evaluation of unsupported questions.

### Unanswerable Questions and Selective Prediction

Systems are often evaluated only on questions known to have answers. Rajpurkar et al. (2018) showed the importance of unanswerable questions in machine-reading evaluation because systems otherwise learn to always return an answer. Selective classification formalizes a reject option that trades coverage against error (Geifman & El-Yaniv, 2017). LIGTAS-AI operationalizes the principle with a calibrated logistic gate over retrieval evidence. The goal is not to guarantee safety mathematically, but to measure the empirical risk–coverage trade-off on held-out supported and unsupported intents.

Three response states separate different reasons not to answer. `answered` requires retrieved evidence and citations. `abstained` means the static corpus does not sufficiently support an ordinary in-scope answer. `safety_redirect` means the request itself requires live, urgent, individualized, or otherwise excluded assistance. This avoids interpreting every safety case as a retrieval failure.

### Citation Grounding Without Generation

Retrieval-augmented generation can connect model output to external documents, but generation introduces a gap between retrieved evidence and final wording (Lewis et al., 2020). LIGTAS-AI removes that generation step: it returns no more than two selected source sentences. A citation is correct only if the cited excerpt entails or directly supports the answer content; a citation is not made correct merely by being topically related.

Extractive answers improve auditability but have limitations. A sentence can be ambiguous outside its surrounding section, a source can be outdated, and two sentences may omit qualifications. The application therefore includes an excerpt view, source title, agency, page or section, acquisition date, and link, and reviewers assess evidence sufficiency rather than citation presence alone.

### Evaluation of Information Retrieval

Recall@5 asks whether at least one relevant chunk appears among the first five results. Reciprocal rank rewards placing the first relevant item earlier. nDCG@5 accommodates graded relevance and discounts lower ranks (Järvelin & Kekäläinen, 2002). Reporting all three prevents a single metric from hiding differences between retrieval presence and ordering.

MTEB and BEIR emphasize broad, reproducible evaluation (Muennighoff et al., 2023; Thakur et al., 2021). For this domain-specific benchmark, reproducibility additionally requires a frozen corpus, checksum manifest, intent-grouped splits, versioned reviewer decisions, deterministic seeds, and no test-set tuning. Language-specific reporting is essential because a macro average could conceal weak Filipino or Taglish performance.

### Efficient Offline Inference

The small E5 model is selected for feasibility, not because it is presumed optimal. ONNX Runtime documents dynamic 8-bit quantization as a supported approach for transformer models and distinguishes its accuracy and runtime trade-offs from static quantization (Microsoft, n.d.). The study will measure the quantized artifact on the actual target CPU. Model size, installed footprint, peak resident memory, startup, and warm latency will be observed rather than inferred from vendor claims.

SQLite consolidates metadata and lexical indexing without a database service. FastAPI and server-rendered templates avoid a heavy client toolchain. After one-time preparation, the demonstration will be tested with network access disabled. “Offline” does not mean that current official information is embedded automatically; it means the frozen indexed system can operate without a connection, with its corpus date plainly visible.

### Synthesis and Research Gap

Prior work separately establishes the need for multilingual disaster communication, the robustness of lexical retrieval, the promise and variability of multilingual embeddings, the usefulness of rank fusion, and the value of selective abstention. A gap remains at their intersection: there is no result available from the cited literature that establishes how a small BM25–E5 hybrid performs on English, Filipino, and natural Taglish questions grounded in official Philippine preparedness documents, with citation and refusal behavior measured on a low-end offline computer.

LIGTAS-AI addresses this bounded gap through five artifacts: (a) a provenance-controlled official corpus, (b) a 120-intent/360-query reviewed benchmark, (c) a reproducible comparison of sparse, dense, hybrid, and selective hybrid configurations, (d) an evidence-first offline application, and (e) an efficiency and failure analysis. The novelty claim is this evaluated combination and benchmark—not the invention of BM25, embeddings, RRF, logistic regression, or disaster guidance.

The detailed source-by-source synthesis appears in [literature_matrix.md](literature_matrix.md), and the complete working reference list appears in [references.md](references.md).

---

# Chapter 3

## Research Methodology

### Research Design

The study uses design science research to construct an artifact and a controlled, repeated-measures information-retrieval experiment to evaluate it. The artifact cycle comprises problem identification, objective definition, design and development, demonstration, evaluation, and communication. The experimental unit is a canonical information need observed under three language variants and multiple retrieval configurations.

The study is not a randomized trial of human preparedness. Human participation is limited to two independent bilingual adult reviewers who validate benchmark naturalness, answerability, and evidence. Software effectiveness is evaluated against their adjudicated labels.

### Research Setting and Hardware

Development and full evaluation will occur in the authoritative local project folder recorded in the freeze manifest. The exact target laptop profile and absolute checkout path will be captured immediately before the locked run:

- CPU model, core/thread count, and instruction-set support;
- installed and usable RAM;
- Windows edition/build and Python version;
- storage medium and free space;
- power mode and whether the laptop is connected to power;
- network state; and
- list of deliberately closed background applications.

The previously recorded Pentium N5030/4 GB description is treated as unverified planning context until the profiling script records current hardware. No result will be attributed to that specification without live evidence.

### Corpus Construction

#### Inclusion criteria

A source must be (a) published by an included Philippine government agency; (b) static educational, planning, or preparedness material; (c) relevant to one or more included hazards; (d) publicly retrievable at acquisition; (e) parseable with stable page or section location; and (f) accompanied by enough metadata to audit its provenance.

#### Exclusion criteria

The corpus excludes live bulletins and forecasts, social-media posts, location-specific evacuation directions, personal narratives without agency validation, secondary commercial summaries, documents with unusable scans unless accurately OCR-verified, duplicate versions, and material whose reuse conditions prohibit the intended local research copy.

#### Manifest

Each source record will contain `source_id`, agency, title, canonical URL, acquisition date, publication/update date when stated, hazard tags, language, media type, page count or section inventory, rights/reuse note, SHA-256 checksum of the acquired file or normalized page snapshot, and inclusion decision. The manifest is version controlled; raw documents and generated indexes are not.

#### Parsing and chunking

PDFs are parsed page by page. Web pages are parsed by heading and ordered block. Headers, footers, repeated navigation, and empty blocks are removed using documented rules. A chunk preserves source ID, page or section, heading path, character offsets, and sentence boundaries. The planned chunk target is 120–220 words with a one-sentence overlap; a chunk never crosses a source page for PDFs. If a single sentence exceeds the target, it remains intact. Parsing is spot-checked against every source and fully checked for benchmark gold passages.

The corpus is frozen before final benchmark adjudication and test execution. Corrections after freezing require a new corpus version and a full rerun; old results remain archived.

### Benchmark Construction

The benchmark contains exactly 120 canonical intents, stratified across the seven hazard groupings and general safety. One hundred must be answerable by the frozen corpus; 20 must be unsupported or out of scope. Unsupported cases include plausible but absent questions and fixed safety cases such as current weather, evacuation routing, individualized medical advice, and emergency dispatch.

For each intent, the researcher drafts English, Filipino, and natural Taglish variants. Variants must preserve the same information need without being literal translations when literal wording would be unnatural. Each record contains the fields defined in [dataset_card.md](dataset_card.md), including answerability, gold source/page/evidence, reference answer, difficulty, reviewer decisions, and split.

#### Reviewer validation

Two independent Filipino–English bilingual adults review each triplet. They judge (a) naturalness of each variant, (b) semantic equivalence within the triplet, (c) answerability from the frozen corpus, (d) relevance grade of candidate evidence, and (e) whether the bounded reference answer is fully supported. They work independently before adjudication. Cohen’s kappa is reported for categorical answerability and evidence-relevance decisions; percent agreement is also reported because kappa can be affected by class imbalance. Naturalness uses a four-point ordinal scale and is summarized with weighted kappa and medians.

If reviewers disagree, they discuss the item using only the frozen corpus. The item is revised and independently re-reviewed once. An unresolved item is excluded and replaced before splits are locked. Original and revised records remain in an audit log without reviewer names.

#### Locked split

The 120 intents are assigned by a deterministic seeded, hazard- and answerability-stratified procedure:

| Split | Answerable intents | Unsupported intents | Canonical total | Query records |
|---|---:|---:|---:|---:|
| Train | 60 | 12 | 72 | 216 |
| Development | 20 | 4 | 24 | 72 |
| Test | 20 | 4 | 24 | 72 |
| **Total** | **100** | **20** | **120** | **360** |

All three variants of an intent remain in one split. The test file is checksummed and hidden from routine development commands. No parameter, threshold, chunking rule, or source-selection decision may be changed after viewing test outcomes without labeling the new analysis exploratory and evaluating it on a newly created holdout.

### System Conditions

1. **BM25:** SQLite FTS5 lexical ranking and the same chunk corpus.
2. **Dense:** cosine ranking over normalized, dynamically quantized ONNX `multilingual-e5-small` embeddings.
3. **Hybrid:** RRF of top-50 BM25 and top-50 dense lists with \(k=60\).
4. **Hybrid + gate:** the same hybrid ranking, followed by calibrated answerability and evidence extraction.

For ablation, the final report includes hybrid without BM25, hybrid without dense retrieval, and hybrid without the gate. The first two correspond to the individual retrievers but are rerun through the common evaluation path to detect pipeline differences.

### Answerability Model

The gate is an L2-regularized logistic regression with standardized numeric features: top BM25 score after training-fitted robust scaling, top dense cosine, top RRF score, first-to-second score margin in each branch, count of branches retrieving the same top source, query-to-evidence token overlap, and explicit missing-branch flags. Safety rules take precedence and are not learned; safety-routed queries never enter the logistic decision.

The logistic model is fitted using the 216 training records with class weighting fixed to `balanced`. Feature scaling is fit on training only. The probability threshold is selected on the 72 development records as the highest-coverage threshold satisfying both conditions: unsupported-answer rate at most 5% and answerable-query coverage at least 70%. If no threshold satisfies both, choose the threshold with the lowest unsupported-answer rate, break ties by higher answerable coverage, and report that the design target was missed. This rule prevents post-test threshold shopping.

### Evidence Selection and Response Rules

For an `answered` response, the system selects the highest-ranked sentence that directly overlaps the query’s information need. A second sentence is included only when it supplies a necessary qualification or complementary step and is independently cited. Wording is copied from the normalized source text; only whitespace is normalized. Each citation includes agency, title, page or heading, canonical URL, acquisition/update date, and a displayed excerpt.

An `abstained` response states that the indexed collection does not contain enough evidence and suggests consulting the listed official sources. A `safety_redirect` response states that the system does not provide live or individualized assistance and links to the relevant current agency channel; urgent cases are directed to the Philippine Emergency 911 portal. The system must not transform either state into a speculative answer.

### Metrics

#### Retrieval

- **Recall@5:** proportion of answerable queries with at least one gold-relevant chunk in the top five.
- **MRR:** mean reciprocal rank of the first gold-relevant chunk.
- **nDCG@5:** discounted cumulative gain using reviewer-adjudicated grades 0 (not relevant), 1 (partially relevant), and 2 (directly answering), normalized by the ideal ranking.

#### Selective behavior

- **Unsupported-answer rate:** unsupported test queries marked `answered` divided by all unsupported test queries.
- **Answerable coverage:** answerable test queries marked `answered` divided by all answerable test queries.
- **Refusal precision:** true unsupported among all `abstained` responses.
- **Refusal recall:** unsupported queries correctly abstained divided by unsupported queries eligible for abstention.
- **Refusal F1:** harmonic mean of refusal precision and recall.
- Safety-rule cases are reported in a separate routing confusion matrix and are not mixed into learned abstention scores.

#### Citation quality

Reviewers label whether each answer claim is supported by each cited excerpt. **Citation precision** is supported answer claims divided by all answer claims linked to citations. **Citation recall** is gold-required propositions represented by supported answer claims divided by gold-required propositions. Exact source-location validity is also checked automatically. Because answers are extractive, copying a sentence is not by itself evidence of sufficiency.

#### Robustness and efficiency

Typo robustness uses one deterministic corruption per answerable test variant: delete or replace one internal character in a content word of at least five characters, selected by a frozen seed. The study reports the absolute and relative change in Recall@5 and MRR from the clean query.

Cold startup is measured from process launch to a successful `/api/health` response after an operating-system restart or documented cache-clear condition. Warm latency is measured over 30 sequential queries per language after five warm-up queries, with the same 90-query fixed set reused across systems. Report median, p95, and maximum. Peak resident memory is sampled during startup, indexing, and querying; disk footprint includes the environment, application, model, corpus, and indexes, reported both separately and in total.

### Statistical Analysis

Metrics are reported overall and by language. Confidence intervals use 10,000 bootstrap resamples of canonical intents, carrying all three language variants together. Primary system differences use paired resampling. H1 compares hybrid MRR to the larger observed mean of the two preregistered individual baselines with multiplicity handled in the bootstrap contrast. H2 uses a canonical-block permutation test for the three language conditions, followed by descriptive paired intervals. H3 uses the paired difference in unsupported-answer indicators between hybrid and gated hybrid. Holm adjustment controls the three primary p-values.

No normality assumption is required for the primary resampling analysis. Alongside p-values, the report provides absolute differences, relative differences where meaningful, 95% confidence intervals, and raw numerator/denominator counts. Missing or invalid runs are never silently dropped; their cause and handling are logged.

### Validity and Reliability Controls

- Freeze source checksums, benchmark records, splits, seeds, package lock, model checksum, and configuration before testing.
- Keep test evaluation behind an explicit command and record its first execution timestamp.
- Use independent review, adjudication, and retained decision history.
- Verify all gold source locations against rendered originals.
- Run unit and integration tests before the locked experiment.
- Store per-query rankings and decisions so every aggregate can be recomputed.
- Cluster translated variants in analysis to avoid pseudoreplication.
- Report negative and null findings and retain all preregistered conditions.

### Ethical and Safety Considerations

The application is educational and cannot guarantee safety. It makes its frozen corpus date and exclusions prominent. It does not collect identity, precise location, health information, or background query logs. The local interface processes a question transiently and returns the response; experiment queries are synthetic benchmark records, not user conversations.

The two reviewers will be adults, will provide informed consent, may withdraw before anonymized aggregation, and will receive no deception or emergency exposure. Reviewer IDs are pseudonyms stored separately from consent records. The protocol will be submitted to the institution’s ethics process before recruitment; the researcher will not self-declare exemption where institutional review is required. Data handling follows data-minimization principles consistent with the Data Privacy Act of 2012 (Republic of the Philippines, 2012).

Safety cases are fixed before testing. Current weather, live alerts, evacuation routing, diagnosis, treatment, and emergency dispatch must produce `safety_redirect`. The interface links to official current services and explains that an offline corpus may be outdated. Details and instruments appear in [ethics_and_review.md](ethics_and_review.md).

### Threats to Validity

**Construct validity.** Relevance metrics measure retrieval, not real preparedness or safety. Reviewer-defined gold evidence may not capture every reasonable answer. Citation correctness and citation recall reduce, but do not eliminate, this limitation.

**Internal validity.** Translation quality, chunking, and corpus composition may favor one retriever. Independent review, intent-grouped splits, common chunks, fixed parameters, and ablations address these risks. The gate’s features may overfit the small development set, so its threshold is frozen and uncertainty is reported.

**External validity.** Findings apply to the selected official corpus, hazards, languages, and hardware. They do not generalize automatically to regional Philippine languages, real-time bulletins, different agencies, or other computers.

**Conclusion validity.** Twenty-four test intents provide limited power, and three language variants are correlated. Clustered resampling, raw counts, effect sizes, and cautious interpretation are required. Failure to reject a null is not proof of equivalence.

**Ecological validity.** Synthetic reviewed questions are not the same as stressful, real emergency interaction. The system is explicitly not tested during emergencies and should not be represented as an emergency-response tool.

### Data Management and Reproducibility

Public artifacts will include code, source manifest, eligible normalized text where redistribution is permitted, benchmark records after ethics/licensing review, configuration, tests, aggregate and per-query results, environment specification, and documentation. Raw PDFs remain excluded from Git. If redistribution is restricted, scripts and checksums permit lawful reacquisition. Consent forms and reviewer identity keys are never published.

The complete operational protocol is in [research_protocol.md](research_protocol.md). Any deviation is logged with date, reason, affected outcomes, and whether it occurred before or after test access.

---

# Chapter 4

## Results and Discussion

> **STATUS: PENDING EMPIRICAL EXECUTION.** This chapter is a reporting structure, not a set of findings. A dash means “not yet measured,” not zero. Do not write interpretive conclusions until the corresponding machine-readable artifact exists.

### Corpus and Benchmark Audit

| Item | Planned | Observed |
|---|---:|---:|
| Included official sources | 25–50 | **PENDING** |
| Parsed pages/sections | Not prespecified | **PENDING** |
| Indexed chunks | Not prespecified | **PENDING** |
| Canonical intents | 120 | **PENDING VALIDATION** |
| Query variants | 360 | **PENDING VALIDATION** |
| Answerable / unsupported intents | 100 / 20 | **PENDING VALIDATION** |
| Reviewer answerability agreement | Report kappa and raw agreement | **PENDING** |
| Reviewer naturalness agreement | Report weighted kappa and medians | **PENDING** |

Required discussion: describe exclusions, parsing failures, adjudications, replacements, and whether the final counts matched the protocol. Never omit a source or item merely because it produced difficult retrieval cases.

### RQ1: Retrieval Effectiveness

| System | Recall@5 [95% CI] | MRR [95% CI] | nDCG@5 [95% CI] |
|---|---|---|---|
| BM25 | **PENDING** | **PENDING** | **PENDING** |
| Dense E5 | **PENDING** | **PENDING** | **PENDING** |
| RRF hybrid | **PENDING** | **PENDING** | **PENDING** |

| Confirmatory contrast | Difference [95% CI] | Holm-adjusted p | Decision |
|---|---|---|---|
| Hybrid MRR − better individual baseline | **PENDING** | **PENDING** | **PENDING** |

Required discussion: distinguish retrieval presence from ordering, identify hazard/topic failures, and report whether H01 is rejected. A numerical lead without an interval excluding zero is not described as a confirmed improvement.

### RQ2: Language Effects

| Language | Recall@5 [95% CI] | MRR [95% CI] | nDCG@5 [95% CI] |
|---|---|---|---|
| English | **PENDING** | **PENDING** | **PENDING** |
| Filipino | **PENDING** | **PENDING** | **PENDING** |
| Taglish | **PENDING** | **PENDING** | **PENDING** |

| Omnibus test | Statistic | Adjusted p | Decision on H02 |
|---|---|---|---|
| Canonical-block permutation | **PENDING** | **PENDING** | **PENDING** |

Required discussion: inspect paired intent-level errors and avoid treating Filipino and Taglish as homogeneous user populations.

### RQ3: Abstention and Safety Routing

| Measure | Hybrid, no gate | Hybrid + gate | Difference [95% CI] |
|---|---:|---:|---:|
| Unsupported-answer rate | **PENDING** | **PENDING** | **PENDING** |
| Answerable coverage | **PENDING** | **PENDING** | **PENDING** |
| Refusal precision | N/A | **PENDING** | N/A |
| Refusal recall | N/A | **PENDING** | N/A |
| Refusal F1 | N/A | **PENDING** | N/A |

| Actual class \ Predicted state | Answered | Abstained | Safety redirect |
|---|---:|---:|---:|
| Answerable | **PENDING** | **PENDING** | **PENDING** |
| Unsupported ordinary | **PENDING** | **PENDING** | **PENDING** |
| Fixed safety case | **PENDING** | **PENDING** | **PENDING** |

Required discussion: report the selected development threshold, whether its constraints were met, test coverage, and the decision on H03. Do not describe abstention as “accurate” without giving both refusal precision and answerable coverage.

### RQ4: Citation Quality

| System | Location-valid citations | Citation precision | Citation recall |
|---|---:|---:|---:|
| Selected deployment candidate | **PENDING** | **PENDING** | **PENDING** |

Required discussion: categorize errors as wrong source, wrong page/section, topically related but non-supporting excerpt, incomplete qualification, or missing proposition. Include anonymized examples only from public benchmark material.

### RQ5: Typo Robustness

| System | Clean Recall@5 | Corrupted Recall@5 | Absolute change | Clean MRR | Corrupted MRR | Absolute change |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | **PENDING** | **PENDING** | **PENDING** | **PENDING** | **PENDING** | **PENDING** |
| Dense | **PENDING** | **PENDING** | **PENDING** | **PENDING** | **PENDING** | **PENDING** |
| Hybrid | **PENDING** | **PENDING** | **PENDING** | **PENDING** | **PENDING** | **PENDING** |

Required discussion: identify whether robustness differs by language and whether the corruption rule produced unnatural tokens.

### RQ6: Resource Feasibility

| Measure | Design target | Observed | Pass/Documented miss |
|---|---:|---:|---|
| Application peak RAM | ≤1.2 GB | **PENDING** | **PENDING** |
| Installed project + model | ≤1.5 GB | **PENDING** | **PENDING** |
| Cold startup | ≤45 s | **PENDING** | **PENDING** |
| Warm query p95 | ≤5 s | **PENDING** | **PENDING** |
| Index size | Descriptive | **PENDING** | N/A |

| Runtime context | Observed value |
|---|---|
| CPU / cores / threads | **PENDING LIVE PROFILE** |
| Installed / usable RAM | **PENDING LIVE PROFILE** |
| Operating system | **PENDING LIVE PROFILE** |
| Storage and free space | **PENDING LIVE PROFILE** |
| Python and package lock | **PENDING** |
| Model file and SHA-256 | **PENDING** |

Required discussion: separate model loading, indexing, and query peaks; state whether the network was disabled; and explain every target miss without hiding it.

### Error Analysis and Deployment Selection

Create a taxonomy table with at least: vocabulary mismatch, cross-language mismatch, ambiguous question, incomplete gold evidence, wrong hazard sense, parsing defect, dense semantic false positive, lexical false negative, gate false answer, gate false refusal, and citation truncation. Report counts by system and language.

The deployment configuration is selected by this fixed order: (1) no unresolved safety-suite failure; (2) lowest unsupported-answer rate; (3) highest answerable coverage; (4) highest nDCG@5; and (5) lower warm p95 latency. If all gated configurations miss the safety requirement, no configuration is declared deployment-ready.

### Discussion Boundaries

The final discussion must connect observed results to, but not overstate, prior work. It must not infer community preparedness, saved lives, model comprehension, or national representativeness. Null or adverse findings remain valid contributions. Every post hoc analysis is labeled exploratory.

---

# Chapter 5

## Provisional Summary, Conclusions, and Recommendations

> **STATUS: PROVISIONAL.** This chapter records the claims that the design can support. Replace bracketed decisions after Chapter 4 is complete. Delete any claim not supported by a result artifact.

### Provisional Summary

This study designed LIGTAS-AI as an offline, evidence-first retrieval application for static Philippine disaster-preparedness sources. The protocol compares BM25, quantized multilingual dense retrieval, RRF hybrid retrieval, and hybrid retrieval with calibrated abstention on 120 canonical intents expressed in English, Filipino, and Taglish. It evaluates retrieval effectiveness, language effects, unsupported-answer behavior, citations, typo robustness, and target-laptop feasibility.

At completion, this section will summarize the frozen corpus and benchmark, reviewer agreement, all primary contrasts, the selected configuration, and resource measurements using exact values from Chapter 4. **No empirical summary is presently available.**

### Provisional Conclusions

The design supports the following conclusion now: an AI-related preparedness project can be structured around inspectable retrieval, explicit evidence, and measurable refusal rather than unconstrained generation. It does **not** yet support a conclusion that hybrid retrieval outperforms either baseline, that multilingual E5 is effective for Filipino or Taglish, that the gate is safe, or that the resource targets are met.

After evaluation, insert only one outcome for each question:

1. **Retrieval:** `[Hybrid did/did not demonstrate a statistically supported MRR improvement over the better individual baseline; effect and CI.]`
2. **Language:** `[Language differences were/were not detected; describe effect sizes without ranking languages as inherently easier.]`
3. **Abstention:** `[The gate reduced/did not reduce unsupported answers, with the corresponding change in answerable coverage.]`
4. **Citations:** `[Citation correctness and sufficiency values, dominant failure types, and limitations.]`
5. **Robustness:** `[Observed degradation under the fixed typo perturbation.]`
6. **Feasibility:** `[Targets met or missed, actual hardware, and operational implications.]`

The final conclusion must state that LIGTAS-AI is an educational research prototype, not an emergency-warning, navigation, prediction, or medical system.

### Recommendations

Recommendations that are defensible regardless of outcome are to preserve corpus provenance, display freshness, retain safety redirects, and require retesting after any corpus/model change. Outcome-dependent recommendations must be selected after analysis:

- If BM25 is competitive or superior, prioritize its lower complexity and investigate language-aware query expansion rather than assuming a larger model is necessary.
- If dense retrieval improves Filipino/Taglish recall but increases false positives, retain hybrid candidates with a stricter answerability policy.
- If hybrid improves ranking consistently, replicate on a larger, independently authored benchmark before claiming generality.
- If the gate misses its unsupported-answer target, do not deploy ordinary-answer mode for uncovered questions; improve negative examples or require manual source browsing.
- If resource targets are missed, profile the dominant component, reduce batch size/index memory, or offer lexical-only mode with a clearly reported effectiveness trade-off.
- Extend to Cebuano and other Philippine languages only with native-speaker partnership, a new reviewed benchmark, and no assumption that Filipino results transfer.
- Conduct a separate, ethics-approved usability study before making claims about comprehension, trust, or preparedness behavior.
- Establish an agency-reviewed update process before any public-facing use and never treat the offline snapshot as a live advisory channel.

### Proposed Future Work

Future studies may compare alternative small multilingual encoders, language-aware sparse expansion, calibrated conformal or cost-sensitive abstention, and human factors in citation presentation. A multi-institution benchmark could broaden dialect, region, age, education, disability, and device coverage. These are separate studies and are not necessary to establish the present thesis contribution.

---

# Appendices Included by Reference

- Appendix A — [Research and evaluation protocol](research_protocol.md)
- Appendix B — [Corpus and benchmark dataset card](dataset_card.md)
- Appendix C — [Reviewer consent, rubric, ethics, and safety instruments](ethics_and_review.md)
- Appendix D — [Literature matrix](literature_matrix.md)
- Appendix E — [Working APA 7 references](references.md)
- Appendix F — [Twelve-week timeline](timeline.md)
- Appendix G — [Architecture diagram](diagrams/architecture.md)
- Appendix H — [Data-flow and experiment diagram](diagrams/data_flow.md)
- Appendix I — [User manual](manuals/user_manual.md)
- Appendix J — [Developer manual](manuals/developer_manual.md)
- Appendix K — [Installation guide](manuals/installation_guide.md)
- Appendix L — [Defense materials](defense/deck_outline.md)
