# psgc-terminology Specification

## Purpose
Build the PSGC FHIR R4 CodeSystem, the ph-core PSGC ValueSets, and the ph-core
FSH fragments from one PSA publication workbook
(`PSGC-<n>Q-<yyyy>-Publication-Datafile.xlsx`). The whole workbook is the
single source of truth. Implemented by `psgc_source.py`,
`psgc_fhir_converter.py`, `psgc_valueset_emitter.py` and `psgc_ig_fragments.py`.

## Requirements

### Requirement: Whole workbook is the source of truth
The system SHALL read the PSGC, Metadata, National Summary and Notes sheets.
It SHALL locate columns by header pattern, not position. It SHALL NOT invent
data: no level guessed from a name, no hardcoded parent, no synthesised
definition. A blank PSA cell SHALL stay blank.

#### Scenario: Blank Geographic Level
- **WHEN** PSA leaves the Geographic Level blank (e.g. 1999900000, 0990100000)
- **THEN** the concept has no geographicLevel property
- **AND** it appears only in the all-codes ValueSet

### Requirement: Build fails on untrusted input
The loader SHALL raise PSGCSourceError, and the CLIs SHALL exit 2 without
writing artifacts, when any of these holds:
- the filename quarter, the Metadata publication date and the National Summary 'As of' date disagree;
- a required sheet or column is missing, or a column is unrecognised;
- a data row has a malformed code, or a name is empty or ends in an undeclared footnote marker;
- a Geographic Level is unknown, or a code is duplicated;
- a parent-level rule is broken;
- a count or population is not a non-negative integer;
- a population qualifier cell is unexpected;
- the per-region or national Prov/City/Mun/Bgy counts, or the regional populations, differ from the National Summary.

#### Scenario: Layout drift
- **WHEN** PSA adds a column
- **THEN** the build fails and names the column, so no data is dropped silently

### Requirement: Hierarchy from coding structure
Each code's parent SHALL be its nearest existing structural ancestor:
RRPPPMM000, then RRPPP00000, then RR00000000. The CodeSystem SHALL have one
top concept, `0000000000` "Philippine Standard Geographic Code", whose children
are the regions. The root SHALL carry `notSelectable = true` and, when the National
Summary publishes it, the national population; SHALL have no `geographicLevel`, and
SHALL be excluded from every ValueSet. A workbook row using `0000000000` SHALL
fail the build.

#### Scenario: Hierarchy browser
- **WHEN** a browser lists concepts without a parent
- **THEN** it gets only `0000000000`, and expanding it shows the 18 regions

### Requirement: Best-practice CodeSystem
The CodeSystem SHALL have:
- `caseSensitive` true and `hierarchyMeaning` part-of;
- `content` complete and a `count` equal to the number of rows plus the root;
- no `valueSet` element (the all-codes ValueSet excludes the root, so it does not contain the entire system);
- metadata (title, date, publisher, contact, description, copyright, jurisdiction) taken from the workbook;
- a generated narrative.

It SHALL declare every property it uses. `parent` SHALL be `code` with the
standard URI. PSA classifier values SHALL be `string`, because an R4
`code`-typed property must hold codes of the same CodeSystem.

### Requirement: One ValueSet definition for IG and standalone
Each level ValueSet SHALL be defined by version-pinned `geographicLevel = <level>`
filters. The standalone JSON and the FSH fragment SHALL use the same compose.
The JSON SHALL carry a deterministic pre-computed expansion. Every ValueSet
SHALL be `immutable`.
