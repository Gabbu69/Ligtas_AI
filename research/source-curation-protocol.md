# Official-source curation protocol

## Inclusion criteria

Include a resource only when it is hosted by or unambiguously issued by a Philippine government authority responsible for the relevant hazard; supplies static preparedness, early-warning interpretation, or risk-communication content; has enough source metadata for document and page/section citation; and can be lawfully used for the intended research purpose.

Prefer PAGASA for weather, flood, tropical-cyclone, and storm-surge information; PHIVOLCS for earthquake, tsunami, and volcano information; DENR-MGB for rain-induced landslide and geohazard information; and NDRRMC/OCD or DILG for cross-hazard preparedness policy and local protocols. Other agencies may supplement their mandated domains.

## Exclusion criteria

Exclude social-media reposts when the primary resource exists, third-party summaries, unattributed infographics, current operational bulletins from the static corpus, superseded guidance without historical justification, inaccessible documents whose provenance cannot be checked, and resources whose terms prohibit the research use.

## Acquisition and versioning

1. Record the canonical HTTPS URL, agency, title, displayed date, access date, hazard and language tags, resource type, and rights note in the manifest.
2. Review the agency's terms before acquisition. A manifest entry is not a license.
3. Use the bounded acquisition tool for approved static files. Keep files in ignored `data/raw/` storage.
4. Verify file signature, final official host, byte size, and SHA-256. Never infer a checksum from a failed or partial response.
5. Extract text page by page, retaining page number, heading path, source ID, and checksum linkage. Manually spot-check extraction, tables, warnings, and reading order.
6. Freeze the corpus version before locking the test evaluation. Any source or extraction change creates a new version and index.

## Currency review

Before proposal defense, experiment lock, final defense, and public release, recheck URLs, replacement editions, displayed dates, terms, and agency notices. Keep the earlier checksum for reproducibility and document why a source was replaced or retained.

## Paraphrase-fixture rule

The bundled development passages are synthetic/researcher-authored paraphrases and must carry that label in storage, API citations, demonstrations, and reporting. They are appropriate for software verification only. Final research evaluation should use page-verified extracted official material or receive an explicit, documented protocol amendment explaining why it does not.

