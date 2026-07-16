# Source manifest

`manifest.json` is the curated acquisition queue, not a claim that every file has already been downloaded or licensed for redistribution. It records 25–50 static or catalog resources from Philippine government agencies, source dates where known, hazard tags, rights notes, and explicit checksum state.

- `sha256: null` with `checksum_status: pending_acquisition` means no hash has been verified.
- Dynamic portals and catalogs use a `not_applicable_*` checksum state and must not be treated as immutable documents.
- Raw downloads belong in `data/raw/` and must remain excluded from Git.
- `manifest.verified.json` and `acquisition-report.json` are generated evidence files. Review them before using any acquired resource in the research corpus.

Preview the bounded acquisition plan:

```powershell
python scripts/acquire_sources.py
```

Acquire only selected static PDFs after reviewing rights and storage limits:

```powershell
python scripts/acquire_sources.py --execute --ids ndrrmc-ndrrmp-2020-2030,ndrrmc-ra-10121 --max-file-mib 20 --max-total-mib 40
```

The downloader accepts only HTTPS resources on `.gov.ph` hosts, enforces per-file and total byte limits, checks the PDF signature, removes partial files after failure, and never labels a failed response as verified.

