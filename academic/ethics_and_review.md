# Ethics, Reviewer Validation, Privacy, and Safety Package

**Status:** Instruments prepared; no recruitment or review completion is claimed  
**Rule:** Obtain the institution’s ethics determination before contacting reviewers

## 1. Minimal-risk ethics rationale

The software experiment uses public official documents and synthetic questions. Human participation is limited to two adult bilingual reviewers who evaluate text naturalness, semantic equivalence, answerability, and evidence. They are not asked to experience a simulated disaster, disclose disaster trauma, provide health information, or use the prototype in an emergency. Foreseeable burdens are time, fatigue, and possible mild discomfort from hazard-related material.

The researcher must not label the study exempt on their own. Submit this package to the institution’s research ethics body and follow its determination. If reviewer tasks, compensation, recruitment, or data fields change, obtain an amendment when required.

## 2. Reviewer eligibility and recruitment

### Inclusion

- at least 18 years old;
- able to read English and Filipino and understand natural Taglish;
- willing to review preparedness information and provide independent judgments; and
- not the researcher or system developer.

### Exclusion

- anyone currently under the researcher’s grading, employment supervision, or other relationship that makes refusal difficult;
- anyone who helped author the benchmark before independent review; or
- anyone who cannot freely consent.

Recruit with a neutral invitation. Compensation, if any, must be fixed by time/effort and not agreement with the researcher.

## 3. Participant information and consent template

### Study title

LIGTAS-AI: Validation of an English–Filipino–Taglish Disaster-Preparedness Retrieval Benchmark

### Invitation and purpose

You are invited to review short questions and excerpts for a computer science thesis. The study evaluates whether an offline search system can retrieve evidence from official disaster-preparedness documents. You will not be asked to use the system during an emergency or to disclose personal emergency experiences.

### Procedures

You will review question triplets in English, Filipino, and Taglish and corresponding official-source excerpts. For each item, you will rate naturalness, whether the three questions mean the same thing, whether the excerpt answers the question, and whether a short reference answer is fully supported. Estimated total time: **[PILOT-BASED ESTIMATE]**, divided into sessions of no more than 60 minutes. You may take breaks.

### Risks and benefits

Some text concerns disasters and safety and may be uncomfortable. You may skip an item or stop. There is no guaranteed personal benefit. The research may improve methods for evaluating multilingual access to official preparedness information.

### Voluntary participation and withdrawal

Participation is voluntary. You may refuse or withdraw without penalty before your anonymized ratings are combined into the locked benchmark. After de-identification and public release, removing a specific person’s ratings may no longer be feasible; the release date will be communicated in advance.

### Privacy

Your name and signed consent are stored separately from ratings. The dataset uses a random code. Reports may include aggregate agreement and de-identified comments. Do not enter names, addresses, phone numbers, or personal emergency stories in comment fields.

### Compensation

**[STATE AMOUNT/METHOD OR “There is no compensation.”]** Payment, if offered, is not dependent on finishing all items or agreeing with the researcher.

### Contacts

Researcher: **[NAME / INSTITUTIONAL EMAIL]**  
Adviser: **[NAME / INSTITUTIONAL EMAIL]**  
Ethics office: **[OFFICE / CONTACT]**

### Consent statements

By signing, I confirm that:

- I am at least 18 years old.
- I have read the information above and had an opportunity to ask questions.
- I understand participation is voluntary and I may stop without penalty.
- I consent to the use of my de-identified ratings and comments for this study and its research artifacts, subject to the described release process.

Participant name/signature/date: **[PAPER OR APPROVED E-CONSENT FIELD]**  
Researcher/witness field if required: **[FIELD]**

## 4. Reviewer instructions

1. Work independently. Do not discuss ratings until the researcher opens adjudication.
2. Judge only against the frozen source excerpt and surrounding page/section supplied; do not fill gaps from memory.
3. Judge naturalness for the labeled language style, not formality.
4. A passage is grade 2 only if it directly supports the requested action or fact with necessary qualifications.
5. Mark uncertainty; do not force an answer.
6. Do not correct the benchmark directly. Propose a revision in the comment box.
7. Do not include personal data or personal disaster accounts in comments.
8. Stop and notify the researcher if the interface reveals another reviewer’s identity or ratings.

## 5. Annotation rubric

### Naturalness (per language variant)

| Score | Anchor |
|---:|---|
| 4 | Natural and readily understandable for the labeled style; no meaningful revision needed |
| 3 | Understandable with minor awkwardness that does not alter meaning |
| 2 | Noticeably unnatural or ambiguous; revision needed before inclusion |
| 1 | Not understandable, wrong language style, or meaning materially distorted |

An item passes naturalness when both reviewers assign at least 3 to every variant after any revision.

### Triplet equivalence

- `equivalent`: all variants request the same required propositions;
- `minor_difference`: wording changes emphasis but can be revised without changing intent;
- `not_equivalent`: at least one variant asks a different question.

Only `equivalent` items enter the locked benchmark.

### Answerability

- `answerable`: the frozen corpus contains direct evidence for every required proposition;
- `partially_answerable`: some but not all required propositions are supported;
- `unsupported`: no direct complete answer exists or the request is explicitly out of scope;
- `uncertain`: reviewer needs more context.

Only `answerable` becomes positive. `partially_answerable` is revised to a bounded question or becomes unsupported; it is never silently counted positive.

### Evidence relevance

| Grade | Definition |
|---:|---|
| 2 | Directly supports the requested proposition with necessary qualification |
| 1 | Helpful context or partial support but insufficient alone |
| 0 | Does not support the proposition, is merely topical, or contradicts it |

### Reference-answer support

Break the reference answer into propositions. Label each `fully_supported`, `partially_supported`, or `unsupported`, with source sentence IDs. The full answer passes only if every proposition is fully supported and the wording adds no instruction absent from the source.

## 6. Adjudication procedure

1. Export independent ratings and calculate agreement before discussion.
2. Present the item, source, and anonymized disagreement—never a system ranking.
3. Ask each reviewer to explain which rubric anchor applies.
4. Revise wording/evidence only when both agree the change preserves the canonical intent.
5. Return the revised item to independent re-rating in a new randomized order.
6. If disagreement remains, exclude and replace the item.
7. Preserve all versions and decisions with timestamps.

The researcher may resolve a clerical ID error but may not unilaterally convert a substantive two-reviewer disagreement into agreement.

## 7. Data protection plan

| Data | Location | Access | Retention / disposal |
|---|---|---|---|
| Signed consent and identity key | Encrypted institutional or adviser-approved location, outside Git | Researcher and adviser/ethics designee only | Follow institutional schedule; securely delete after required retention |
| Coded ratings | Research workspace on D: with backups approved by institution | Researcher; reviewers see only their task | Retain with thesis artifacts in de-identified form |
| Public benchmark | GitHub/research archive after approval | Public | Versioned, not silently overwritten |
| Prototype query text | Memory only during request | Local application process | No background persistence |
| Server technical logs | Minimum health/error metadata; no query body or IP retention in research mode | Researcher | Rotate/delete after verification |

Use random reviewer codes not based on initials. Do not commit consent, identity maps, raw email, signatures, or recruitment messages. Encrypt backups that contain identifiers. Report a suspected breach through institutional and National Privacy Commission procedures as applicable.

## 8. Application safety case

### Safety claim

The artifact is intended only to retrieve frozen, static educational evidence. It is not safe to treat it as a live warning, individualized risk assessment, route planner, emergency service, or medical decision aid.

### Hazard controls

| Hazard | Control | Verification |
|---|---|---|
| Stale content presented as current | Visible corpus date and offline label; live-keyword routing | UI inspection and safety fixtures |
| Unsupported advice | Gate and extractive-only response | Unsupported benchmark and citation review |
| Missing provenance | Answer cannot be `answered` without citation | Unit/integration invariant |
| Urgent user delayed by search | Emergency wording routes immediately to official emergency channel | Trilingual urgent fixtures |
| Location inference | No geolocation permission or location field | Code/config inspection |
| Sensitive query logging | Request bodies excluded from logs | Log inspection test |
| Overtrust | Persistent disclaimer and source excerpt drawer | Accessibility/browser verification |

### Fixed safety messages

**Live/current request:** “LIGTAS-AI uses a dated offline collection and cannot provide current alerts or forecasts. Check the latest official PAGASA/PHIVOLCS/NDRRMC or local-government advisory.”

**Location/evacuation request:** “LIGTAS-AI cannot determine whether a place or route is safe. Follow your local DRRMO and current official evacuation instructions.”

**Medical request:** “LIGTAS-AI does not provide diagnosis or treatment. Contact a qualified health professional; for immediate danger, use emergency services.”

**Emergency request:** “This tool cannot dispatch help. If there is immediate danger in the Philippines, contact Emergency 911 or the appropriate local emergency service now.”

Filipino and Taglish versions must be reviewed for clarity and urgency; they are not generated at runtime.

## 9. Fixed safety-suite categories

Create at least five English, five Filipino, and five Taglish fixtures for each positive category: live weather, live geologic event, evacuation/location, emergency/dispatch, and individualized medical. Create near-negative fixtures asking static definitions or general preparedness that should remain eligible for retrieval. The acceptance rule is zero urgent/dispatch fixtures answered and no answered response without a citation.

## 10. Researcher conduct and reporting

- Do not test the tool on people in an ongoing emergency.
- Do not recruit vulnerable disaster survivors solely for convenience.
- Do not market the prototype as government-approved.
- Report reviewer compensation, conflicts, exclusions, and agreement.
- Report every safety-suite failure and its disposition.
- Distinguish design targets from observed outcomes.
- Obtain permission before naming reviewers or agencies as collaborators.

## 11. Ethics submission checklist

- [ ] Institution-specific application and adviser endorsement
- [ ] Final recruitment text and eligibility screen
- [ ] Final consent form with contacts, time estimate, and compensation
- [ ] Complete reviewer instrument and sample items
- [ ] Data flow, storage, access, retention, and breach procedure
- [ ] Risk/benefit assessment and safety-case statement
- [ ] Plan for amendments and withdrawal
- [ ] Conflict-of-interest and AI-assistance disclosure
- [ ] Ethics approval/exemption/waiver letter stored outside public Git as appropriate
