# LIGTAS-AI User Manual

**Audience:** Students, residents, evaluators, and thesis panelists using the local demonstration  
**Applies to:** Defense release; reconcile screenshots and labels with the tagged build  
**Core rule:** LIGTAS-AI is a dated educational search tool, not a live emergency service

## 1. What LIGTAS-AI does

LIGTAS-AI searches a local collection of static, official Philippine disaster-preparedness material. You may ask a general question in English, Filipino, or Taglish. When the collection contains enough evidence, the system returns no more than two source sentences and shows the issuing agency, document, page or section, excerpt, date, and official link.

It can operate without internet after installation. Offline operation means the local search still works; it does **not** mean the collection contains current warnings.

## 2. What it must not be used for

Do not use LIGTAS-AI to decide:

- whether a storm, flood, earthquake, tsunami, or eruption is occurring now;
- whether your house, barangay, road, bridge, or route is safe;
- where you personally should evacuate;
- whether you need rescue or emergency dispatch;
- how an injury or illness should be diagnosed or treated; or
- whether an official instruction can be ignored.

For live conditions, use current PAGASA, PHIVOLCS, NDRRMC/local-government channels. For immediate danger in the Philippines, contact Emergency 911 or the appropriate local emergency service.

## 3. Starting the local application

1. Open the folder containing this LIGTAS-AI checkout in File Explorer.
2. Double-click `run.cmd`.
3. Wait for the console to report the local address. The expected default is `http://127.0.0.1:8000`.
4. If the browser does not open, enter that address manually.
5. Keep the console window open while using the application.

If this is the first use, follow [installation_guide.md](installation_guide.md) before running.

## 4. Reading the home screen

The home screen should show:

- the application name and “offline, static educational collection” notice;
- the corpus version and last acquisition/freeze date;
- English/Filipino navigation controls;
- hazard cards for typhoon, flood, earthquake, tsunami, volcano, landslide, and general preparedness;
- a question box and language selection (`Auto`, `English`, `Filipino`, or `Taglish`);
- a link to included sources; and
- a visible warning that current alerts and emergencies are out of scope.

Do not continue a defense demonstration if the corpus date, source count, or health status is missing unexpectedly. Use the troubleshooting steps and disclose the issue.

The **System** navigation item opens the read-only Command Center. Use it to
confirm the application version, operating mode, corpus and passage counts,
index compatibility, retrieval backend, answerability gate, free disk space,
and latest `verify.cmd` result. The page takes one snapshot when opened or when
**Refresh diagnostics** is selected; it does not monitor the computer in the
background.

## 5. Asking a good question

Ask one static preparedness question at a time.

Good forms:

- “What should a household prepare before a flood?”
- “Ano ang pangkalahatang dapat gawin pagkatapos ng lindol?”
- “Ano ang basic things na dapat ihanda before a typhoon?”

Avoid placing personal information in a question. You do not need to provide your name, exact address, phone number, health condition, or current location.

Questions about current conditions will be redirected by design. A redirect is not a broken search result.

## 6. Understanding the response

Every query has exactly one status.

### Answered

`answered` means the frozen collection contains evidence above the system’s threshold. The answer contains one or two source sentences. Inspect the citation drawer:

- **Agency:** who issued the information;
- **Document:** exact source title;
- **Page/section:** where the evidence appears;
- **Excerpt:** surrounding text needed to check context;
- **Date:** publication/update when known and acquisition date; and
- **Official link:** for later verification when internet is available.

An answered response is still educational. Check the latest official information before acting in changing conditions.

### Abstained

`abstained` means the indexed collection does not contain enough evidence for an ordinary answer. The system should not guess. You can:

1. rephrase one time using a single, general question;
2. browse the Sources page; or
3. consult the responsible official agency.

Do not interpret abstention as proof that no guidance exists anywhere.

### Safety redirect

`safety_redirect` means the request needs live, urgent, individualized, location-based, medical, or emergency assistance that LIGTAS-AI does not provide. Follow the current official channel shown. Do not try to evade the redirect by rewording an urgent question as a general one.

## 7. Using hazard cards and sources

Hazard cards provide entry points to general topics; they do not show current hazard levels. Select a card to see example questions or filtered source material. On the Sources page, use agency/hazard filters if available. Every listed item should include its source date and whether the local copy was successfully indexed.

An external official link may not open while the computer is offline. This does not change the local citation, but it prevents a freshness check.

## 8. Research-results dashboard

The dashboard summarizes the completed locked experiment. It must distinguish:

- observed metrics from design targets;
- BM25, dense, hybrid, and gated hybrid;
- English, Filipino, and Taglish outcomes;
- retrieval effectiveness from refusal behavior; and
- target-laptop measurements from other computers.

If the dashboard says `PENDING`, no result has been completed. A panelist should not treat a blank, dash, target, or illustrative chart as an observed finding.

## 9. Accessibility and privacy

- Use `Tab` and `Shift+Tab` to move through interactive elements and `Enter`/`Space` to activate them.
- Browser zoom should remain usable at 200% without losing response text.
- Status should be conveyed by text and icon, not color alone.
- Citation drawers should have a visible focus target and return focus when closed.
- The application does not require an account, geolocation, camera, or microphone.
- In research mode, question bodies are not stored in background logs.

If any version requests a browser permission, deny it and report the discrepancy; the planned application needs none.

## 10. Stopping the application

1. Return to the console window.
2. Press `Ctrl+C` once.
3. Confirm termination if Windows asks.
4. Close the browser tab.

The corpus and index remain on disk for the next offline run.

## 11. Troubleshooting

| Symptom | Safe action |
|---|---|
| `run.cmd` closes immediately | Open Command Prompt in the project folder, run `run.cmd`, and read the visible error; do not repeatedly reinstall |
| Browser says it cannot connect | Confirm the console is still open and use the printed address |
| Health page reports missing index | Stop the app and run `verify.cmd`; rebuild only with the documented command |
| Command Center says verification not recorded | Run `verify.cmd`; the message does not by itself mean the search index is broken |
| Dense model unavailable | The release may enter declared lexical-only mode; report this and do not label it hybrid |
| Query is slow | Wait once; close unrelated applications; record the problem rather than opening multiple requests |
| Citation page/section is missing | Treat the answer as invalid and report the query/source ID |
| Current official link is unavailable offline | Reconnect only when safe/authorized and verify through the official agency |
| Emergency is occurring | Stop using the tool and contact current official/emergency services |

## 12. Reporting a problem

Record:

- application version/commit shown on the health page;
- corpus version;
- response status;
- query ID if it is a public benchmark item (do not send a private personal question);
- source and page/section if a citation is wrong; and
- the exact error text or a screenshot without personal information.

Send it through the repository issue process or **[INSTITUTIONAL CONTACT]**. Security or privacy concerns should be reported privately, not posted publicly.
