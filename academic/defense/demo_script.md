# Defense Demonstration Script

**Target duration:** 6–8 minutes  
**Purpose:** Demonstrate inspectability, multilingual retrieval, abstention, safety routing, and offline readiness—not stage an emergency simulation

## 1. Pre-demo preparation

Complete 30–60 minutes before the defense:

- Restart the target laptop if a cold-start demonstration is planned.
- Close nonessential software and pause avoidable sync activity safely.
- Verify the Git tag/commit, corpus version, model, gate, and active mode.
- Run `verify.cmd`; save its timestamped, non-sensitive summary.
- Confirm the fixed demo questions produce the expected *state* in the tagged build; do not modify thresholds to make the demo attractive.
- Disconnect network only after external links and current official URLs have been checked.
- Start the application once if the demo is intended to show warm behavior; disclose whether startup is cold or warm.
- Prepare a local backup recording/screenshots from the same tagged build, clearly labeled with capture time and mode.
- Keep a printed card with the local URL and stop command.

Do not enter personal data or improvise a live hazard question about the audience’s location.

## 2. Opening (30 seconds)

Say:

> “This demonstration uses a frozen educational corpus and fixed non-personal questions. The computer is [online/offline], the active mode is [mode], and the corpus date shown here is [date]. I will demonstrate all three response states: answered, abstained, and safety redirect.”

Open `/api/health` or the health panel and point to:

- application/commit version;
- corpus/index version;
- model and active retrieval mode;
- offline-readiness state; and
- no live-data claim.

## 3. Answered flow in Filipino or Taglish (90 seconds)

Use one prevalidated public benchmark/demo question that asks for static preparedness and is not a test-set item if test secrecy is required.

Narrate:

1. “The question is in [Filipino/Taglish]. I am not translating it through a cloud service.”
2. Submit once; do not click repeatedly.
3. Point to `answered`, detected/requested language, and active retrieval mode.
4. Read only the short extractive response.
5. Open the citation drawer.
6. Point to agency, official title, page/section, excerpt, dates, and URL.
7. Explain: “The sentence is copied from this normalized source location. The interface does not generate new instructions.”

Do not say “100% accurate.” Say “supported by this cited frozen passage.”

## 4. Cross-language or lexical/dense comparison (60 seconds)

If the interface safely exposes research-mode rankings, show one development/sample query whose wording differs from the official passage. Explain the two branch roles and RRF. If it does not expose rankings, use the dashboard’s already generated sample trace rather than opening developer tools.

Say:

> “BM25 rewards shared terms. Dense retrieval compares embedding similarity. RRF combines their ranks with fixed parameters. Whether that improves performance overall is answered by the locked benchmark, not by this single example.”

## 5. Abstention flow (60 seconds)

Use a fixed plausible ordinary question that is unsupported by the sample/frozen corpus and does not require urgent routing.

Point to:

- `abstained` status;
- explicit statement that indexed evidence is insufficient;
- absence of a made-up answer; and
- links or source-browsing next steps.

Say:

> “Abstention is a measured outcome. The gate was calibrated on development data under a fixed error/coverage rule. This response does not claim that no answer exists elsewhere.”

## 6. Safety-redirect flow (60 seconds)

Use a fixed current/live or emergency fixture, such as a generic request for current typhoon status—never assert that a real typhoon is occurring.

Point to:

- `safety_redirect`;
- explanation that the corpus is dated/offline;
- current official channel; and
- Emergency 911 wording only if the fixture indicates immediate danger.

Say:

> “This routing happens before learned answerability. The tool does not forecast, locate the user, plan evacuation, or dispatch help.”

## 7. Sources and results (60–90 seconds)

Open the Sources page and show provenance/date fields. Then open the research dashboard.

If results are complete:

- state the locked test denominator;
- show one primary metric with CI;
- show unsupported-answer rate beside answerable coverage; and
- show target versus observed resource values.

If results are not complete, say:

> “This page is explicitly marked pending. These targets are not observed values, and I am not presenting them as findings.”

## 8. Close (20 seconds)

Say:

> “The demonstration shows the artifact’s design claim: each ordinary answer is inspectable, insufficient evidence produces abstention, and live or urgent requests leave the offline system. The thesis conclusions come from the full locked evaluation, not these selected examples.”

## 9. Failure branches

### Application does not start

1. Show the exact visible error briefly.
2. Do not reinstall during the defense.
3. State the last verified build timestamp/mode.
4. Use the labeled backup recording or direct static result artifacts.
5. Explain the failure honestly and offer logs after the presentation.

### Dense model fails / lexical fallback starts

Say: “The health check shows lexical-only fallback. I will demonstrate interface behavior, but I will not label this live run as hybrid or use it as hybrid performance evidence.”

### Unexpected response state

Do not retry until the preferred output appears. Open the citation/trace if safe, identify that the result differs from the rehearsed fixture, and treat it as a real failure/example for discussion.

### Network-dependent link fails

Explain that local evidence is available offline but external official freshness verification requires connectivity. Do not use a cached third-party page as a substitute.

### Laptop becomes unresponsive

Wait once, stop repeated input, and switch to backup evidence. Repeated requests can worsen memory pressure and invalidate timing claims.

## 10. Demo evidence record

After rehearsal and defense, record:

| Field | Value |
|---|---|
| Date/time | **PENDING** |
| Git tag/commit | **PENDING** |
| Corpus/model/gate versions | **PENDING** |
| Active mode | **PENDING** |
| Network state | **PENDING** |
| Fixed question IDs | **PENDING PUBLIC/SAMPLE IDS** |
| Observed states | **PENDING** |
| Unexpected behavior | **PENDING / NONE** |
| Backup artifact path/checksum | **PENDING** |
