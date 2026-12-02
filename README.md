# PSGC → FHIR artifacts

Converts the PSA Philippine Standard Geographic Code (PSGC) publication workbook
into FHIR R4 terminology: one complete CodeSystem, five ph-core ValueSets, and
IG-fragment FSH files for the ph-core Implementation Guide.

## Source of truth

The input is always the **whole PSA workbook**
`PSGC-<n>Q-<yyyy>-Publication-Datafile.xlsx`, not a single sheet.
`psgc_source.load_publication()` reads four sheets:

| Sheet | Used for |
|-------|----------|
| `PSGC` | one row per area: 10-digit code, name, geographic level, classifiers, population |
| `Metadata` | title, originator, publication date, abstract, process, progress, use constraints, disclaimer, contact |
| `National Summary` | PSA's official Prov / City / Mun / Bgy counts per region and nationwide, plus the "As of" date |
| `Notes` | general notes, footnotes (`1/`, `2/`, `3/`, `a/` …), Geographic Level legend |

Columns are located by header pattern (e.g. `^10-digit PSGC$`, `^Urban ?/ ?Rural\b`,
`^\d{4} Population$`), never by position: PSA adds, reorders and renames columns
between quarters. 3Q-2026 added a leading unnamed column and renamed the
urban/rural header to the 2024 CPH basis. Published values are otherwise copied
verbatim — nothing is inferred from a name, a count, or a hardcoded rule.

## Build-failing guards

Each condition below raises `PSGCSourceError`; every CLI exits 2 and writes
nothing.

- Filename quarter ≠ quarter of the `Metadata` publication date; the
  `National Summary` "As of" line is missing, unreadable, or differs from the
  publication date.
- A required sheet (`PSGC`, `Metadata`, `National Summary`, `Notes`) or required
  column (`10-digit PSGC`, `Name`, `Geographic Level`) is missing; a PSGC column
  matches no pattern, so no published data can be silently dropped.
- A data row with a malformed code; an empty name; a name ending in a footnote
  marker the sheet does not declare (including any trailing `/`).
- Unknown Geographic Level; duplicate code; blank Geographic Level on a code that
  is not province-shaped (`code[5:] != "00000"`).
- Parent rules: Prov → Reg; City/Mun → Reg, Prov, Dist or blank;
  SubMun → City; Bgy → City, Mun or SubMun; child and parent in the same region;
  an existing ancestor must be found.
- A `National Summary` count that is blank or not a whole non-negative integer;
  per-region and national Prov/City/Mun/Bgy counts ≠ `National Summary`; the
  region set ≠ the summary's region set; a region row's population ≠ the
  summary's `POPULATION` column when that column exists.
- Correspondence Code not 9 digits; a population cell that is not a plain
  non-negative integer (fractions, signs and text fail; blank and `#N/A` simply
  omit the property, as with the City of Isabela placeholder); a population
  footnote marker not declared in `Notes`; anything other than a footnote marker
  or a parenthesised qualifier in the unnamed column after population.
- Emitted CodeSystem fails its own validator: a property `value[x]` that does not
  match the declared type, or a nested concept without a `parent` property.

## Hierarchy

The parent of a concept is the nearest **existing** structural ancestor, checked
as `RRPPPMM000`, then `RRPPP00000`, then `RR00000000`.

The CodeSystem has a single top concept, `0000000000` "Philippine Standard
Geographic Code" (the Philippines as a whole), and the 18 regions are its
children, so hierarchy browsers such as Shrimp show one tree. PSA does not
publish this code: it carries `notSelectable = true` and the national
population from the `National Summary` "PHILIPPINES" row, has no
`geographicLevel`, and is excluded from every ValueSet. A workbook row using
`0000000000` fails the build.

- HUCs and independent component cities without a province row attach to their region.
- Pateros `1381701000` → NCR `1300000000`.
- SGA municipalities `19999xx000` → `1999900000`.
- City of Isabela `0990101000` → `0990100000`.
- Manila barangays with a sub-municipality ancestor attach to that SubMun.

Two rows have a blank PSA level and therefore no `geographicLevel` property:
`1999900000` Special Geographic Area (under BARMM) and `0990100000` City of
Isabela (Not a Province) (under Region IX). They are in the CodeSystem and the
all-codes ValueSet only.

## Latest release: 3Q-2026

Publication date `2026-09-30`; 43,769 concepts in the CodeSystem (43,768 PSA
codes + the root `0000000000`).

| Geographic Level | Count | CodeSystem | ValueSet |
|------------------|-------|------------|----------|
| Reg | 18 | yes | `regions` |
| Prov | 82 | yes | `provinces` |
| City | 149 | yes | `cities` |
| Mun | 1,493 | yes | `cities` |
| SubMun | 14 | yes | `cities` |
| Bgy | 42,010 | yes | `barangays` |
| (blank) | 2 | yes, no level property | `psgc` only |
| root `0000000000` | 1 | yes, `notSelectable` | none |

```
dist/3Q-2026/
├── CodeSystem-PSGC.json
├── ValueSet-regions.json      # 18
├── ValueSet-provinces.json    # 82
├── ValueSet-cities.json       # 1,656 = City + Mun + SubMun
├── ValueSet-barangays.json    # 42,010
├── ValueSet-psgc.json         # every PSA code (43,768; root excluded)
└── fsh-fragments/             # FSH snapshot of the sampled subset

dist/psgc-fsh-fragments/       # 3Q-2026 copy of the FSH fragments
├── codeSystems/psgc.fsh
└── valueSets/                 # five pinned ValueSets
```

`dist/1Q-2026/` and `dist/2Q-2026/` were regenerated with the same pipeline and
pass every guard; all three workbooks build.

### Regenerate

```bash
python psgc_fhir_converter.py --input PSGC-3Q-2026-Publication-Datafile.xlsx --output dist/3Q-2026/CodeSystem-PSGC.json
python psgc_valueset_emitter.py --input PSGC-3Q-2026-Publication-Datafile.xlsx --output-dir dist/3Q-2026/
python psgc_ig_fragments.py --input PSGC-3Q-2026-Publication-Datafile.xlsx --output-dir dist/3Q-2026/fsh-fragments/
python psgc_ig_fragments.py --input PSGC-3Q-2026-Publication-Datafile.xlsx --output-dir dist/psgc-fsh-fragments/
```

## CodeSystem

| Field | Value (3Q-2026) |
|-------|-----------------|
| `url` | `https://psa.gov.ph/classification/psgc` |
| `id`, `name` | `PSGC` |
| `title` | `Metadata` title |
| `version` | `3Q-2026` (from filename) |
| `date` | `2026-09-30` (`Metadata` publication date) |
| `status`, `experimental` | `draft`, `true` |
| `publisher` | `Metadata` originator (PSA) |
| `contact` | `Metadata` 'Contact Name' people + org unit + PSA (phone, email from `Metadata`), then the conversion maintainer |
| `description` | `Metadata` abstract, process, `Progress: …`, then PSA general notes |
| `jurisdiction` | `urn:iso:std:iso:3166#PH` |
| `copyright` | `Metadata` use constraints + disclaimer |
| `caseSensitive` | `true` |
| `valueSet` | omitted: R4 requires it to contain every code, and the all-codes ValueSet excludes the root |
| `hierarchyMeaning` | `part-of` |
| `content` | `complete` |
| `count` | 43,769 (includes the root) |
| `text` | generated narrative (version, date, concept count, per-level counts) |

Concepts carry `code`, `display`, optional nested `concept`, and flat `property`
records. Only the root has a `definition`; PSA codes get none. Concept order
follows workbook row order at every level.

### Properties

All properties below are emitted for 3Q-2026 (property definitions appear only
when used).

| Code | Type | Source column |
|------|------|---------------|
| `parent` | `code` | derived from nesting; URI `http://hl7.org/fhir/concept-properties#parent` |
| `geographicLevel` | `string` | `Geographic Level` |
| `correspondenceCode` | `string` | `Correspondence Code` |
| `oldName` | `string` | `Old names` |
| `cityClass` | `string` | `City Class` |
| `incomeClassification` | `string` | `Income Classification …` |
| `urbanRural` | `string` | `Urban / Rural …` |
| `population` | `integer` | `2024 Population` |
| `populationNote` | `string` | unnamed column after population (qualifier or footnote text) |
| `psgcStatus` | `string` | `Status` |
| `note` | `string` | PSA note/footnote naming the area |
| `notSelectable` | `boolean` | root only; URI `http://hl7.org/fhir/concept-properties#notSelectable` |

PSA classifiers (`cityClass`, `incomeClassification`, `urbanRural`, …) are
`string` because an R4 `code`-typed property must hold a code of the same
CodeSystem; only `parent` does.

Each description appends the published source column header, and
`incomeClassification`, `urbanRural` and `population` also append the matching
PSA `Notes` sheet section verbatim (income classes, urban/rural rules, 2024
population notes).

## ValueSets

URL base `https://fhir.doh.gov.ph/phcore/ValueSet/`. Each ValueSet is
`immutable: true`, pins the release version everywhere, and carries `date`,
`publisher` (UP Manila National TeleHealth Center, publisher of the ph-core IG),
`jurisdiction` PH, `copyright`, and a generated narrative.

Definitions are **intensional**: `compose` holds one `include` per level with
`filter: geographicLevel = <level>` against the pinned CodeSystem version — no
enumerated concept lists. The four level ValueSets also carry a pre-computed
`expansion` (deterministic `urn:uuid` = uuid5 of `url|version`, `timestamp` =
publication date `T00:00:00+08:00`, `total`, `used-codesystem` and `version`
parameters, and `contains` entries with system, code and display); `psgc` includes the
whole system, excludes the root `0000000000`, and has no expansion. A terminology server recomputes the
expansion from `compose`; the JSON expansion serves consumers that do not expand.
The live Ontoserver at `tx.fhirlab.net` supports these `geographicLevel` property
filters.

| id | name | title | Filter(s) | Expansion total |
|----|------|-------|-----------|-----------------|
| `regions` | `Regions` | Regions | `geographicLevel = Reg` | 18 |
| `provinces` | `Provinces` | Provinces | `geographicLevel = Prov` | 82 |
| `cities` | `Cities` | Cities | `geographicLevel = City` / `Mun` / `SubMun` | 1,656 |
| `barangays` | `Barangays` | Barangays | `geographicLevel = Bgy` | 42,010 |
| `psgc` | `PSGCAllCodes` | PSGC (All Codes) | whole system minus root | none (43,768 codes) |

`cities` merges the three sub-provincial levels because the ph-core Address
profile binds `cityMunicipality` to that ValueSet. `psgc` includes the system
(`include.system` + `include.version`, no filter) and excludes `0000000000`, so
the two blank-level rows are included there and the grouping root is not.

## FSH fragments

`psgc_ig_fragments.py` samples a deterministic subset (all regions, then
province → city/mun → barangay picks, unioned with codes already present in the
ph-core FSH, padded to per-level minimums) and emits:

- `codeSystems/psgc.fsh` — `^content = #fragment`, `^hierarchyMeaning = #part-of`,
  `^caseSensitive = true`, plus `^date`, `^publisher`, `^copyright`,
  `^version`, `^url`. Declares the `geographicLevel` and `notSelectable`
  properties. The root `0000000000` is the only top-level concept; every sampled
  code keeps its full ancestor chain up to a region under the root. Hierarchy is
  expressed by nesting only (no `parent` properties in the fragment).
- `valueSets/*.fsh` — five ValueSets with the same names, titles and descriptions
  as the JSON, `^immutable = true`, `^version`, `^date`, and the identical
  intensional compose (`include codes from system $PSGC|<version> where
  geographicLevel = "Bgy"`; `psgc.fsh` unfiltered). After SUSHI the compose is
  identical to the standalone JSON. Inside the IG it expands against the
  fragment sample; on a terminology server it expands to full membership.

## Changes from 2Q-2026 to 3Q-2026

- No codes added or retired.
- Barangay `1001322005` renamed Lambangan → Lambagan.
- PSA added a footnote: Lucena City is treated as an HUC for statistical
  purposes (emitted as a concept `note`).
- Urban/rural now uses the 2024 CPH basis; 2,105 barangays were reclassified and
  the value is emitted as `urbanRural`.

## Validation

- HL7 FHIR Validator (R4) with an online terminology server: 0 errors on all
  six 3Q-2026 JSON artifacts; 0 warnings on the CodeSystem and the regions,
  provinces and psgc ValueSets. The barangays and cities ValueSets get one
  warning each because the validator's own comparison expansion stops at 1,000
  codes, so it reports the rest of the bundled expansion as "extra" (41,010 and
  656). Offline (`-tx n/a`) also flags `urn:iso:std:iso:3166`, which it cannot
  resolve without a terminology server.
- SUSHI: 0 errors on the FSH fragments with the ph-core rulesets.
- Every build also runs the converter's own validator (required fields, unique
  codes, declared properties, `value[x]` matching the declared type, `parent`
  matching nesting, `count` matching concepts).
- `validate_psgc_conformance.py` is not a spec validator: it produces a
  comparison report between two outputs (codes, hierarchy, levels).

## Tests

```bash
python3 -m unittest test_psgc_pipeline -v   # 40 tests
```

## Requirements

- Python 3.7+
- `pip install -r requirements.txt` (pandas, openpyxl)

## Uploading to tx.fhirlab.net/fhir

`psgc_upload.py` uploads one release directory exactly as generated: canonical
URLs, versions, titles and content are never rewritten. Only the resource ids
differ between targets.

| Target | Resource ids | Use |
|--------|--------------|-----|
| `staging` | `CodeSystem/test-PSGC`, `ValueSet/test-regions`, … | look at a release on the server (e.g. in Shrimp) before production |
| `production` | `CodeSystem/PSGC`, `ValueSet/regions`, … | the published release |

Each run:

1. Validates the release offline: the canonical URLs, one version across all six
   resources, every `compose` pinned to `CodeSystem|version`, the single root,
   the expansion totals, and the CodeSystem validators.
2. Runs a read-only preflight. It refuses when another resource already holds
   the same `url|version`, because a second copy breaks resolution on the
   server. It follows every search page and re-checks each result's `url` and
   `version`. For production it also refuses when the server has a newer PSGC
   version, unless you pass `--allow-downgrade`.
3. Asks for confirmation before production writes, unless you pass `--yes`.
4. PUTs the CodeSystem, then the ValueSets, and stops at the first failure.
5. Verifies on the server: the CodeSystem version and count, `$lookup` of
   `0000000000`, and the `$expand` total of every ValueSet resolved by
   `url|version`.

```bash
# staging: look before you publish
./upload_test_to_fhir_server.sh --release dist/3Q-2026

# production: dry run (validation + preflight, writes nothing), then upload
./undo_fhir_upload.sh --target staging        # staging holds the same url|version
./upload_to_fhir_server.sh --release dist/3Q-2026 --dry-run
./upload_to_fhir_server.sh --release dist/3Q-2026

# remove a target (ValueSets first, then the CodeSystem)
./undo_fhir_upload.sh --target staging --version 3Q-2026
```

Undo deletes only resources whose canonical URL is the PSGC one, and with
`--version` only that release. If a ValueSet DELETE fails it stops before the
CodeSystem. If a PUT gets no response, upload reads the resource back to decide
whether it landed. Every failure message lists what was already updated; PUT is
idempotent, so re-running the same command finishes the release. The bearer
token is sent only over HTTPS, and a server URL with embedded credentials is
refused.

The wrappers call `python3 psgc_upload.py upload|undo`; run
`python3 psgc_upload.py upload --help` for every flag (`--server-url`,
`--dry-run`, `--yes`, `--allow-downgrade`, `--verbose`). Exit codes: `0` OK,
`1` server or upload failure, `2` invalid release or refused preflight.

Production PUTs reuse the same ids, so the server keeps only the latest
production version of each resource.

### Environment

```bash
# Only needed if your server requires auth; tx.fhirlab.net does not
export FHIR_SERVER_API_KEY="your_api_key_here"
```

## Versioning

`version` is derived from the input filename:
`PSGC-3Q-2026-Publication-Datafile.xlsx` → `3Q-2026`. A filename that does not
match the pattern fails the build, as does a filename whose quarter disagrees with
the `Metadata` publication date. CodeSystem and all five ValueSets share the same
version string.
