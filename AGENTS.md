## Repository Guide

This repository converts the PSA PSGC publication workbook into FHIR R4 JSON
artifacts and IG-fragment FSH files. The whole workbook
(`PSGC-<n>Q-<yyyy>-Publication-Datafile.xlsx`) is the source of truth: PSGC,
Metadata, National Summary and Notes sheets are all read and cross-checked by
`psgc_source.load_publication()`. Nothing is inferred from names or hardcoded.

### Generate artifacts

```bash
# Complete CodeSystem (single root 0000000000 > regions > ...)
python psgc_fhir_converter.py --input PSGC-<q>-<year>-Publication-Datafile.xlsx --output dist/<q>-<year>/CodeSystem-PSGC.json

# Intensional ValueSets (geographicLevel filter, version-pinned) + pre-computed expansion
python psgc_valueset_emitter.py --input PSGC-<q>-<year>-Publication-Datafile.xlsx --output-dir dist/<q>-<year>/

# IG-fragment FSH files for ph-core
python psgc_ig_fragments.py --input PSGC-<q>-<year>-Publication-Datafile.xlsx --output-dir dist/psgc-fsh-fragments/
```

### Canonical URLs

| Resource | URL |
|----------|-----|
| CodeSystem | `https://psa.gov.ph/classification/psgc` |
| Regions | `https://fhir.doh.gov.ph/phcore/ValueSet/regions` |
| Provinces | `https://fhir.doh.gov.ph/phcore/ValueSet/provinces` |
| Cities | `https://fhir.doh.gov.ph/phcore/ValueSet/cities` |
| Barangays | `https://fhir.doh.gov.ph/phcore/ValueSet/barangays` |
| PSGC (all) | `https://fhir.doh.gov.ph/phcore/ValueSet/psgc` |

### Geographic levels

Six PSA levels: `Reg`, `Prov`, `City`, `Mun`, `SubMun`, `Bgy`. Rows with a blank
PSA level (`1999900000` Special Geographic Area, `0990100000` City of Isabela)
get no `geographicLevel` property and appear only in the all-codes ValueSet.

Cities ValueSet merges City + Mun + SubMun (matches ph-core `cityMunicipality`).
Parent = nearest existing `RRPPPMM000` / `RRPPP00000` / `RR00000000`. Regions sit
under the single root `0000000000` "Philippine Standard Geographic Code"
(`notSelectable`, national population from National Summary, not a PSA code,
excluded from every ValueSet; a workbook row using it fails the build).

Each ValueSet `compose` is one `include` per level with
`filter geographicLevel = <level>` on the version-pinned CodeSystem (never a
concept list); `psgc` includes the whole system and excludes the root. Level ValueSets also carry a
deterministic pre-computed `expansion`; terminology servers recompute it from
`compose`. All five are `immutable: true`.

### Guards (exit 2, nothing written)

Filename quarter vs Metadata publication date vs National Summary "As of"
(missing "As of" fails too); required sheets/columns; unrecognised column;
malformed code; empty name; undeclared footnote marker (including a trailing
`/`); unknown level; duplicate code; blank level on a non-province-shaped code;
parent-level and same-region rules; blank or non-integral National Summary
counts; per-region and national Prov/City/Mun/Bgy counts vs National Summary;
region population vs the summary's POPULATION column; 9-digit correspondence
code; population that is not a plain non-negative integer (blank/`#N/A` is
omitted); only a declared footnote marker or a parenthesised qualifier in the
column after population. All raise `PSGCSourceError`.

The converter also validates its own output: property `value[x]` must match the
declared type, every nested concept must carry a `parent` property, and `count`
must match the concept count.

### Upload to terminology server

`psgc_upload.py` uploads a release directory as generated (no URL/title
rewriting). `staging` uses ids `test-*`; `production` uses the generated ids.
Offline validation, read-only preflight (duplicate `url|version`, newer server
version), confirmation, PUT, then server verification (`$lookup` root,
`$expand` totals).

```bash
./upload_test_to_fhir_server.sh --release dist/<q>-<year>            # staging
./undo_fhir_upload.sh --target staging                              # before production of the same version
./upload_to_fhir_server.sh --release dist/<q>-<year> --dry-run       # production preflight only
./upload_to_fhir_server.sh --release dist/<q>-<year>                 # production (asks to confirm)
```

### Run tests

```bash
python3 -m unittest test_psgc_pipeline -v   # 40 tests
```

### Key files

| File | Purpose |
|------|---------|
| `psgc_source.py` | Workbook reader, model, hierarchy, validation guards |
| `psgc_fhir_converter.py` | Excel → FHIR CodeSystem JSON |
| `psgc_valueset_emitter.py` | Emits 5 ValueSet JSON resources (intensional compose + expansion) |
| `psgc_ig_fragments.py` | Emits FSH fragment files for ph-core IG |
| `psgc_upload.py` | Upload / undo a release (staging or production) with preflight and verification |
| `upload_to_fhir_server.sh`, `upload_test_to_fhir_server.sh`, `undo_fhir_upload.sh` | Thin wrappers around `psgc_upload.py` |
| `validate_psgc_conformance.py` | Comparison report between two outputs (not a spec validator) |
| `README.md` | Full documentation, source model, properties, validation |
| `TROUBLESHOOTING.md` | Common issues and fixes |
| `older/` | Archived historical scripts and outputs |

### Versioning

`version` is derived from the input filename: `PSGC-3Q-2026-Publication-Datafile.xlsx` → `3Q-2026`.
A non-matching filename, or one whose quarter disagrees with the Metadata
publication date, fails the build.
