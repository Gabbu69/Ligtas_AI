# LIGTAS-AI Installation and Offline Demonstration Guide

**Target:** Windows laptop, authoritative checkout path recorded in the freeze manifest
**Installation philosophy:** One local Python environment; no Docker, CUDA, Node.js frontend, paid API, account, or database server

## 1. Before installation

Confirm:

- the project folder contains `setup.cmd`, `run.cmd`, and the expected repository files;
- Windows has adequate free disk space for the application, Python environment, model, corpus, and indexes;
- a supported 64-bit Python is installed and available as `python` or through the project launcher;
- Git is installed only if cloning/updating is required;
- the repository/source archive came from the approved project location; and
- you have internet for the one-time dependency/model acquisition. Normal serving will later be tested offline.

Do not install GPU/CUDA packages. Do not move the authoritative checkout back into a OneDrive-synchronized folder. Close memory-heavy applications during setup on a 4 GB laptop.

## 2. Private GitHub checkout, when authorized

If the private repository has already been created and your account has access:

```bat
D:
cd \Projects
git clone https://github.com/Gabbu69/ligatas-ai.git LIGTAS-AI
cd LIGTAS-AI
```

If the folder already contains the authoritative project, do not clone over it. Use the existing checkout and confirm the expected remote with `git remote -v`. Authentication and repository visibility are administrative prerequisites, not application dependencies.

## 3. One-time setup

From Command Prompt:

```bat
D:
cd \Projects\LIGTAS-AI
setup.cmd
```

The script should:

1. verify Python and disk prerequisites;
2. create or reuse the project-local virtual environment;
3. install pinned CPU-only dependencies;
4. create ignored data/model/index directories;
5. acquire or verify the pinned model only when absent;
6. build the permitted sample corpus/index or explain how to supply the research corpus; and
7. print the next verification command.

On a low-memory laptop, setup may take time. Do not run a second setup simultaneously. If it fails, preserve the first error and consult the setup log; repeatedly reinstalling can consume disk space without fixing the cause.

## 4. Corpus and model preparation

Raw official documents and model binaries are intentionally excluded from Git. The approved research release should provide one of the following:

- a script that reacquires eligible official sources and verifies checksums;
- instructions for placing adviser-approved files into the ignored raw directory; or
- a small redistributable sample corpus for software verification.

After source placement, use the project’s documented ingestion/index command or setup menu. Never substitute third-party summaries merely because an official URL is slow. A checksum mismatch requires investigation; it is not bypassed silently.

## 5. Verify the installation

```bat
verify.cmd
```

Expected checks include:

- environment/dependency import;
- manifest/schema validation;
- sample-corpus index availability;
- BM25 and, when installed, dense retrieval smoke tests;
- hand-calculated RRF and gate fixtures;
- safety and citation invariants;
- API startup/direct HTTP smoke tests; and
- confirmation that offline serving has no remote dependency.

Verification success on a sample corpus does not mean the research benchmark has been run.

## 6. Run the application

```bat
run.cmd
```

Open the printed loopback address, expected to be:

```text
http://127.0.0.1:8000
```

Check the health page before demonstrating:

- application/version shown;
- active corpus/index version shown;
- active retrieval mode accurate;
- model status accurate;
- offline readiness true only when all active components are local.

Open `/command-center` and confirm that the index is compatible and the most
recent verification is recorded as passed. This is a read-only preflight view;
it does not replace the full `verify.cmd` output.

Stop with `Ctrl+C` in the console.

## 7. Prove offline operation

Perform this only after setup and verification have succeeded:

1. Stop the application.
2. Disconnect Wi-Fi/Ethernet using normal Windows controls.
3. Start with `run.cmd`.
4. Request the health endpoint and run the fixed offline smoke questions.
5. Confirm source excerpts load from the local corpus.
6. Confirm official external links are visibly external and may be unavailable offline.
7. Save the test timestamp and outcome; do not save private question text.

Reconnect when finished if current official verification is needed.

## 8. Low-memory operating procedure

- Restart before a formal cold-start measurement.
- Close browsers with many tabs, IDEs, sync clients when safe, and other nonessential tools.
- Run one application instance and one query at a time.
- Do not build the dense index while serving the app.
- Keep virtual environments, model artifacts, and indexes only for the active pinned release; archive/delete old generated artifacts only after checksum/result preservation.
- If the declared lexical-only fallback activates, disclose it; do not call that run hybrid.

## 9. Troubleshooting

| Error | Interpretation and action |
|---|---|
| Python not found/unsupported | Install or select the documented 64-bit Python; do not add multiple versions without need |
| Dependency install fails | Preserve error, verify internet/time/disk, then rerun once; do not install CUDA variants |
| Model checksum mismatch | Delete only the incomplete generated model file after confirming its ignored path, then reacquire from the pinned source |
| Raw source missing | Use approved reacquisition/manual placement; the Git repo intentionally excludes PDFs |
| FTS5 unavailable | Confirm the supported Python/SQLite build; verification must fail clearly rather than replacing BM25 silently |
| ONNX model cannot load | Record CPU/runtime error; use declared BM25 fallback only for software access, not as hybrid research evidence |
| Out of memory | Stop, close nonessential apps, restart, and use documented batch-size-one path; record if the target cannot run dense mode |
| Port 8000 in use | Stop the old LIGTAS-AI instance or use the documented alternate local port; remain bound to `127.0.0.1` |
| Health says schema mismatch | Rebuild generated indexes from the matching corpus/configuration; never edit the database manually |

## 10. Updating

Before updating, preserve the current Git tag, freeze manifest, and research results. Pull only intentional changes. Rerun `verify.cmd`; corpus, model, chunking, gate, or dependency changes may require a complete new evaluation as specified in the developer manual.

## 11. Uninstallation

Uninstallation is not part of normal thesis work. If required:

1. back up permitted research manifests/results and the final Git commit;
2. verify the target is the authoritative checkout recorded in the freeze manifest;
3. remove generated virtual-environment/model/index folders using the project’s documented cleanup procedure; and
4. preserve consent/identity records according to the institutional retention schedule, outside the repository.

Do not delete the project, raw sources, or research records merely to free space during an active study.

## 12. Installation acceptance record

| Item | Value |
|---|---|
| Date/time and operator | **PENDING** |
| Git commit/tag | **PENDING** |
| Python/dependency lock | **PENDING** |
| Corpus/model/index versions | **PENDING** |
| `verify.cmd` result | **PENDING** |
| Offline smoke result | **PENDING** |
| Cold startup / warm p95 / peak RAM / disk | **PENDING FORMAL PROFILE** |
| Deviations or fallback mode | **PENDING** |
