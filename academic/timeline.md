# Twelve-Week Thesis Delivery Plan

**Planning assumption:** Solo researcher, one semester, adviser feedback available at weekly gates. Dates should be added only after the institution confirms the start week. A gate is complete only when its evidence exists.

| Week | Focus | Deliverables | Exit gate |
|---:|---|---|---|
| 1 | Proposal and feasibility | Title/problem refinement; live hardware profile; research questions; scope; initial official-source inventory; ethics requirements confirmed | Adviser accepts problem, boundaries, and hardware-aware approach |
| 2 | Protocol and corpus freeze candidate | Chapters 1–3 draft; literature matrix; inclusion/exclusion rules; source manifest; 25–50 candidate sources; rights notes | Every included source has provenance, location, date, and checksum; protocol is reviewable |
| 3 | Parsing and lexical baseline | Page/heading-aware parser; normalized chunks; parse QA log; SQLite FTS5/BM25 index; ingestion tests | Gold-candidate pages preserve source/page/heading; BM25 returns deterministic rankings |
| 4 | Dense retrieval | Pinned `multilingual-e5-small`; ONNX CPU export/quantization; dense index; checksum and resource smoke profile | Same input yields deterministic ranking within documented tolerance; model runs without GPU |
| 5 | Hybrid and response policy | RRF; extractive evidence selection; citation objects; safety routing; answerability feature extraction | Every ordinary answer has source location; urgent fixtures cannot produce ordinary answers |
| 6 | Application interface | FastAPI/Jinja/vanilla JS interface; bilingual navigation; hazard cards; query interaction; citation drawer; sources/health/results views | Core flows work by direct HTTP and keyboard-only browser pass |
| 7 | Benchmark draft and internal QA | 120 intent triplets; evidence/propositions; unsupported/safety distribution; schema validation; duplicates review | All 360 records validate; no split leakage; no reviewer has seen system outputs |
| 8 | Reviewer round 1 | Ethics approval confirmed; consent; independent ratings; agreement calculations | Complete independent ratings and documented disagreement list |
| 9 | Adjudication and lock | Revision/re-review; exclusions/replacements; deterministic grouped split; freeze checksums; train logistic gate and select development threshold | Signed freeze checklist; test still unopened; all configuration fixed |
| 10 | Locked experiments | Test retrieval; citation review; typo condition; cold/warm performance; resource measurements; bootstrap analysis; deviation log | Raw and aggregate results reproduce; Chapter 4 tables trace to artifacts |
| 11 | Interpretation and documentation | Complete Chapters 4–5; limitations; manuals; README reconciliation; screenshots; defense deck; demo rehearsal | Adviser can trace every claim; no `PENDING` remains except explicitly future work |
| 12 | Release and defense readiness | Full verification; tagged private release; backup demo; final manuscript formatting; oral rehearsal; panel Q&A; correction log | Clean repository; reproducible verification; private GitHub release; final school checklist signed |

## Parallel work that must not violate gates

- Interface work may begin before corpus freeze using a sample corpus, but screenshots and final behavior come from the frozen release.
- Benchmark drafting may begin during software development, but reviewer validation uses the frozen corpus and never sees system rankings.
- Chapters 1–3 may be edited throughout for clarity, but hypotheses and primary analysis cannot change after test access without a declared protocol deviation.
- Chapter 4 prose cannot be drafted as if a desired outcome occurred.

## Weekly adviser check-in template

1. What artifacts were completed, with links/checksums?
2. What planned gate remains incomplete?
3. What changed in scope or risk?
4. Was test data accessed? If yes, when and by what command?
5. Are ethics, privacy, or source-rights issues unresolved?
6. What decision is needed from the adviser this week?

## Risk register

| Risk | Early indicator | Mitigation | Triggered fallback |
|---|---|---|---|
| Laptop memory exhaustion | Available RAM too low; swapping; failed model load | Close nonessential apps; batch size 1; memory-map arrays; profile early | Ship and evaluate BM25-only fallback while documenting dense infeasibility |
| Official pages unavailable | Repeated official URL failure | Store lawful checksummed snapshot and metadata; identify agency mirror | Exclude source or document reacquisition limitation; never use an unverified repost silently |
| PDF extraction defects | Garbled gold evidence or missing page map | Prefer text PDFs; rendered QA; limited verified OCR | Exclude unusable item and replace before freeze |
| Reviewer delay | Incomplete round by mid-week 8 | Recruit eligible backups before review; short scheduled sessions | Extend reviewer gate; do not use researcher-only labels |
| Low reviewer agreement | Repeated naturalness/evidence disagreements | Clarify rubric using pilot items; revise and re-review | Narrow benchmark and report exclusions rather than forcing 120 low-quality intents |
| Gate target unattainable | Development threshold cannot satisfy both targets | Follow fixed fallback rule; inspect features only before test | Report design-target miss; do not tune on test |
| Dense model weak in Filipino/Taglish | Development metrics below BM25 | Preserve as valid baseline; analyze errors | Deploy better verified configuration, even if it is not hybrid |
| GitHub publication blocker | Authentication/repository failure late | Verify account/private repo in week 1; keep local commits independent | Deliver local tagged archive and publish when authentication is restored |
| Defense demo failure | Cold start slow or model unavailable | Rehearse offline; preflight; keep sample DB and screenshots | Use a recorded, clearly labeled backup plus live lexical mode; do not fake live output |

## Definition of done

The project is defense-ready only when:

- the software starts and answers the smoke suite offline;
- all fixed safety tests pass;
- the corpus and benchmark are frozen, reviewed, and checksummed;
- locked experiment artifacts reproduce every reported value;
- Chapters 4–5 contain actual, cautious results and no placeholder interpreted as data;
- manuals match the tagged release;
- the private GitHub repository contains source and permitted research artifacts but no raw restricted files or reviewer identities; and
- the defense can proceed using the target laptop plus an honest backup.
