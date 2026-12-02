# PSGC FHIR CodeSystem - Troubleshooting Guide

This document provides troubleshooting information for common issues with the PSGC to FHIR CodeSystem converter and upload scripts.

## Source Check Failures (exit code 2)

Every generator (`psgc_fhir_converter.py`, `psgc_valueset_emitter.py`,
`psgc_ig_fragments.py`) loads the workbook through `psgc_source.load_publication()`.
It stops with `SOURCE CHECK FAILED: ...` instead of writing artifacts when the
workbook does not match what the pipeline can trust. Read the message, then fix
the cause; never edit the generated JSON by hand.

| Message contains | Cause | Fix |
|---|---|---|
| `does not match PSGC-<n>Q-<yyyy>-Publication-Datafile.xlsx` | Renamed input file | Keep PSA's filename pattern; it sets `version` |
| `Filename says ... but Metadata publication date` / `'As of' ... differs` | Filename quarter, Metadata date and National Summary date disagree | Use the correct workbook or filename |
| `missing sheet` / `missing required column` | PSA changed the workbook layout | Update `COLUMN_PATTERNS` / readers in `psgc_source.py` |
| `unrecognised column(s)` | PSA added a column | Map it in `COLUMN_PATTERNS` and, if useful, as a CodeSystem property; nothing is dropped silently |
| `invalid 10-digit PSGC` | A data row has a malformed code | Report to PSA / correct the source; do not drop the row |
| `undeclared footnote marker` | A name ends with `x/` but the sheet declares no such footnote | Check the PSGC sheet footnote rows |
| `unknown Geographic Level` | New level value | Add it to `KNOWN_LEVELS` and `ALLOWED_PARENT_LEVELS` after checking the Notes legend |
| `Hierarchy check failed` | A code's structural parent has an unexpected level | Inspect the listed codes against the PSA coding structure |
| `National Summary cross-check failed` | Parsed per-region counts differ from PSA's own totals | Parsing or source problem; investigate before publishing |
| `0000000000 is reserved for the CodeSystem root` | A PSA row uses the root code | Report to PSA; the converter's grouping root would collide |

## Upload failures (`psgc_upload.py`)

Exit code `2` means nothing was written. Exit code `1` means a server call failed,
and the log says which resources were already updated.

| Message contains | Cause | Fix |
|---|---|---|
| `release validation failed` | A file in the release directory was edited by hand, or comes from another version or URL | Regenerate the release with the three generators; never edit dist JSON |
| `already exists as CodeSystem/test-PSGC` (or `ValueSet/test-*`) | Staging holds the same `url\|version` that production is about to upload | `./undo_fhir_upload.sh --target staging`, then upload production |
| `already exists as CodeSystem/PSGC` on a staging run | Production already published this version | Nothing to stage; inspect production directly |
| `server already has newer PSGC version(s)` | Production upload of an older quarter | Only for a deliberate rollback: add `--allow-downgrade` |
| `PUT ... failed: HTTP 401/403` | Server needs auth or the token lacks write rights | `export FHIR_SERVER_API_KEY=...` with a write-enabled token |
| `PUT ... failed: HTTP 4xx` with an OperationOutcome | Server rejected the resource | Read the diagnostics; validate the file with the HL7 validator |
| `Server verification failed` | Upload went through but the server answers differently (count, `$lookup` of `0000000000`, `$expand` total) | Re-run the upload; if it persists, check the server's indexing logs before using the release |
| Timeout on `CodeSystem` PUT | The ~25 MB CodeSystem takes the server minutes to index | Requests wait 300 s and retry 502/503/504 three times; re-run, PUT is idempotent |

Undo deletes the ValueSets first, then the CodeSystem; a missing resource (404/410)
counts as already removed.
