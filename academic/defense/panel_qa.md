# Anticipated Panel Questions and Evidence-Based Answers

Use these as reasoning anchors, not a memorized script. Replace result-dependent brackets after the locked evaluation. If asked for a value that is still pending, say so directly.

## A. Importance and novelty

### 1. Why is this a computer science thesis rather than just a website?

The website is the delivery layer. The research contribution is the reviewed multilingual benchmark and controlled comparison of lexical retrieval, quantized dense retrieval, rank fusion, selective answering, citation support, robustness, and resource use. Each algorithmic condition has fixed inputs and measurable outcomes.

### 2. What exactly is novel if BM25, E5, RRF, and logistic regression already exist?

The thesis does not claim a new foundational algorithm. Its bounded novelty is an evaluated system and dataset at an intersection not answered by the cited literature: official Philippine preparedness material, English–Filipino–Taglish intents, exact evidence citations, unsupported questions, and low-end offline constraints. An undergraduate systems thesis can contribute rigorous integration and empirical evidence when it states novelty accurately.

### 3. Why disaster preparedness?

Philippine law and national/international agendas emphasize preparedness, risk understanding, and resilient communities. Official static resources exist, making it possible to study trustworthy access without pretending to forecast hazards. The domain also makes refusal and provenance meaningful research requirements.

### 4. Will this project make people safer?

That is not tested. The study measures retrieval, citation, refusal, robustness, and feasibility—not behavior, comprehension, or disaster outcomes. Any claim that it saves lives or improves preparedness would require separate human and field studies.

### 5. Why use “AI” in the title?

The dense multilingual encoder and calibrated answerability classifier are machine-learning components. The project deliberately avoids equating AI with text generation. Its AI behavior is semantic representation and selective prediction, both evaluated against baselines.

## B. Scope and safety

### 6. Why not add live weather and alerts?

Live data changes the safety, reliability, connectivity, source-authentication, and maintenance problem. The thesis isolates static educational retrieval. Current requests are routed to official live channels; adding an API without a full operational safety design would weaken the scope.

### 7. Why not recommend the nearest evacuation center?

That requires current local authority data, route conditions, capacity, and user location. A stale or inferred route can be dangerous. Location and evacuation decisions are therefore explicitly excluded and deterministically redirected.

### 8. What happens if a person uses it during an emergency?

The interface displays that it is not an emergency service. Urgent/dispatch language triggers a safety redirect to current official/emergency channels before retrieval. The fixed safety suite tests that urgent fixtures never become ordinary answers. This is risk reduction, not a guarantee.

### 9. Why is abstention better than giving the closest passage?

A topically related passage may not answer the question. In a safety-adjacent domain, returning it as an answer can create false confidence. Abstention makes insufficient evidence observable. The cost is reduced answer coverage, which is why both error and coverage are reported.

### 10. Can citation grounding guarantee correctness?

No. It makes provenance inspectable and prevents uncited ordinary answers, but the source can be outdated, incomplete, or misapplied. Reviewers evaluate support and sufficiency, and dates/limitations remain visible.

## C. Language and dataset

### 11. Why English, Filipino, and Taglish?

They provide a feasible first study of formal and code-switched query styles commonly encountered by the researcher’s intended users. They do not represent all Philippine languages. Regional-language extension requires native-speaker partnership and new validation.

### 12. Is Taglish a language, and how do you define it?

For this benchmark, “Taglish” is an operational label for natural Filipino/Tagalog–English code-switching at phrase or clause level. Reviewers rate naturalness and semantic equivalence. The thesis does not claim a complete linguistic theory or that one Taglish variety represents all speakers.

### 13. Why should we trust researcher-written questions?

They are a limitation, so the protocol adds two independent bilingual reviewers, explicit rubrics, adjudication, duplicate checks, intent-grouped splits, and retained audit history. The study reports that the benchmark is synthetic and does not claim population representativeness.

### 14. Are 120 intents enough?

They are feasible for full bilingual review and per-query audit on an undergraduate schedule, but the 24-intent test split limits statistical power and external validity. Clustered bootstrap intervals and raw counts expose uncertainty. The dataset is a v1 benchmark, not a national standard.

### 15. Why 100 answerable and 20 unsupported?

The design needs enough positive retrieval cases while forcing the system to demonstrate that it does not always answer. The 16.7% unsupported share is an experimental design choice, not an estimate of real traffic. Exact denominators are reported.

### 16. How do you prevent translated variants from leaking across splits?

The split key is `canonical_intent_id`. All three variants stay in train, development, or test together. The same key is the bootstrap cluster, so variants are not treated as independent.

### 17. Why only two reviewers?

Two independent reviewers are feasible for complete review and allow agreement measurement, but they cannot represent national variation. Unresolved items are revised/re-reviewed or excluded. The limitation is explicit; future work should broaden reviewer diversity.

### 18. How will you measure reviewer reliability?

Report pre-adjudication raw agreement and Cohen’s kappa for categorical labels, weighted kappa for ordinal naturalness, plus class distributions. Adjudicated agreement is not reported as if it were independent reliability.

## D. Technical choices

### 19. Why BM25?

It is efficient, interpretable, and strong for exact hazard terms, acronyms, and agency language. Prior heterogeneous evaluation shows it remains a robust baseline. Removing it would make the dense result hard to interpret.

### 20. Why `multilingual-e5-small`?

It offers a documented multilingual embedding space in a model size plausible for CPU deployment. “Small” is a feasibility choice, not a quality claim. Filipino and Taglish performance and quantized hardware behavior are evaluated locally.

### 21. Why not use the newest/largest embedding model?

The research question includes resource-constrained operation and reproducibility. A larger leaderboard model could exceed memory/storage targets and shift the thesis toward hardware acquisition. Future work can compare alternatives, but model shopping after test access would invalidate the locked study.

### 22. Why ONNX and dynamic INT8 quantization?

ONNX Runtime supports CPU transformer execution and documents dynamic quantization for transformer-style models. The expected benefit is smaller/faster inference, but the thesis measures actual resource use and retrieval quality rather than assuming no quantization loss.

### 23. Why RRF rather than adding BM25 and cosine scores?

BM25 and cosine scores have different scales and distributions. RRF combines ordinal ranks and avoids a learned or hand-tuned score normalization. The constant and branch weights are fixed before test evaluation.

### 24. Why set RRF `k=60`?

It is the conventional value associated with RRF practice and provides a prespecified low-tuning choice. The thesis is not optimizing RRF; it tests a reproducible hybrid. Changing `k` after seeing test results would be exploratory.

### 25. Why logistic regression for answerability?

It is lightweight, inspectable, fast, and suitable for a small labeled set. A complex classifier would increase overfitting and hardware cost. The important research behavior is calibrated thresholding and the error–coverage trade-off, not classifier novelty.

### 26. What features does the gate use?

Top branch/fusion scores, branch margins, agreement on top source, token overlap, and explicit missingness, after train-only scaling. Deterministic safety rules are applied separately before the learned gate. Feature order and coefficients are versioned.

### 27. Why no generative LLM?

Generation would increase memory, latency, and the gap between source text and final advice. This study needs inspectable evidence on a 4 GB-class laptop. Extractive sentences provide a stronger provenance constraint and a cleaner retrieval experiment.

### 28. Is this really a chatbot?

It has a chat-style question interface, but technically it is a selective extractive information-retrieval application. Calling it a general chatbot would overstate its capabilities.

## E. Experimental rigor

### 29. Why use MRR, Recall@5, and nDCG@5 together?

Recall@5 measures whether usable evidence appears in a short result set. MRR rewards the first direct answer appearing early. nDCG@5 incorporates graded relevance and order. Together they expose different ranking behaviors.

### 30. Why is the first MRR-relevant chunk grade 2, not grade 1?

MRR represents time to the first directly answering passage. A contextual but insufficient passage should not count as a successful first answer. nDCG retains grade-1 information.

### 31. Why bootstrap by canonical intent?

The three language versions share meaning and evidence, so query-level resampling would understate uncertainty through pseudoreplication. Intent-cluster resampling preserves their dependence and paired system comparisons.

### 32. Why is the test split only used once?

Repeated test-driven changes turn the test into development data and inflate results. All architecture, threshold, safety, and parameter choices are frozen first. Any later test-informed change is labeled exploratory and needs a new holdout.

### 33. How will you avoid cherry-picking results?

The protocol prespecifies primary hypotheses, metrics, parameters, threshold rule, split, bootstrap, resource targets, deployment priority, and required tables. Per-query artifacts and deviations are retained. Null and adverse results remain in the thesis.

### 34. What if hybrid loses to BM25?

That is a valid finding. The deployment rule selects the best safe verified configuration, even if lexical-only. The contribution then becomes evidence that the added dense complexity was not justified for this corpus/hardware, plus an error analysis explaining where.

### 35. What if the gate cannot reach the target?

The fixed fallback chooses the lowest unsupported-answer rate with declared tie breaks and reports that the design target was missed. The threshold is not tuned on test. If safety acceptance fails, ordinary-answer deployment is not declared ready.

### 36. Why a typo test with only one synthetic error?

It is a controlled diagnostic with reproducible pairing, not a full model of user spelling behavior. One error isolates sensitivity without creating an unbounded augmentation study. The limitation and perturbation artifacts are published.

### 37. How do you evaluate citations when answers are copied?

Automatic checks confirm source ID and location; reviewers judge whether each copied claim is actually supported and whether required gold propositions are covered. Copying prevents free generation but does not guarantee the sentence is sufficient or properly qualified.

## F. Feasibility, privacy, and deployment

### 38. How do you know the laptop can handle it?

I do not assume it. The study records the live hardware and measures cold startup, warm median/p95/max latency, peak process-tree memory, index size, model size, and total footprint under a documented procedure. Targets and observed values are shown separately.

### 39. What if the recorded Pentium N5030/4 GB specification is wrong?

It is labeled planning context until live profiling. Chapter 4 reports only the measured CPU, RAM, OS, and storage state. A stale prior note cannot become experimental evidence.

### 40. Does offline mean more trustworthy?

Not inherently. Offline reduces connectivity and cloud-dependency concerns but creates freshness risk. Trustworthiness depends on provenance, versioning, citations, abstention, tests, and transparent limitations.

### 41. What personal data do you collect?

The application requires no account, location, camera, microphone, or identity, and does not persist query bodies in research mode. Reviewer identities exist only for consent administration and are stored separately from coded ratings under institutional rules.

### 42. Why use GitHub if the corpus may be copyrighted?

The repository contains code, manifests, permitted normalized samples, and reproducibility metadata. Raw PDFs, model binaries, generated indexes, and restricted content stay out of Git. Each source receives a rights note; uncertain redistribution results in URL/checksum/reacquisition instructions rather than upload.

### 43. Why keep the repository private?

Private-by-default protects unfinished reviewer data, source-rights review, and defense novelty. It can be made public only after adviser/institution approval and removal of sensitive or nonredistributable artifacts.

### 44. How will the corpus stay current?

The thesis release is frozen and date-labeled. A future maintenance process must reacquire official sources, compare checksums/versions, review changes, rebuild indexes, and rerun evaluation. The prototype does not silently auto-update or claim current operational coverage.

### 45. Could an agency endorse the tool?

Only the agency can decide that through a separate review. The thesis must not use agency names/logos in a way that implies partnership or endorsement. Sources are cited because they are official, not because the agencies approved the software.

## G. Results-dependent response templates

### 46. Did your hypothesis pass?

“For H[ ], the paired clustered estimate was [difference] with 95% CI [ ] and Holm-adjusted p [ ]. Therefore I [rejected/did not reject] the null. This does not prove [overclaim]; it supports only [bounded interpretation].”

### 47. Which model is best?

“Under the frozen benchmark, [configuration] was selected because it satisfied the safety priority and then [selection criteria]. Its key trade-off was [coverage/latency/error]. ‘Best’ applies only to this corpus, benchmark, and hardware.”

### 48. Are your results statistically significant and practically meaningful?

“The confirmatory result was [statistical conclusion]. The practical effect was [absolute metric/count change], with [resource/safety trade-off]. I report both because a small p-value alone does not establish useful impact.”

### 49. Why are some results weak or negative?

“The protocol was designed to preserve negative evidence. The dominant observed limitations were [categories]. They suggest [bounded recommendation], not that the experiment failed.”

### 50. What is your final one-sentence contribution?

Before results: “A reproducible framework and prototype for testing whether a small offline hybrid retriever can find and cite official English–Filipino–Taglish preparedness evidence while declining unsupported requests.”

After results: add only the strongest supported result and its context; do not replace the methodological contribution with a marketing claim.
