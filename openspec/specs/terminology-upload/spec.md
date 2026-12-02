# terminology-upload Specification

## Purpose
Publish one generated PSGC release (CodeSystem + five ValueSets) to a FHIR
terminology server safely, with a staging look before production.

## Requirements

### Requirement: Upload the release as generated
`psgc_upload.py` SHALL upload the files of one release directory without
rewriting canonical URLs, versions, titles or content. Targets SHALL differ only
in resource ids: `production` uses the generated ids, `staging` prefixes them
with `test-`.

### Requirement: Offline release validation
Before any network call the release SHALL be rejected when the CodeSystem URL is
not `https://psa.gov.ph/classification/psgc`, the single root `0000000000` is
missing, any ValueSet has another version or a compose not pinned to
`CodeSystem|version`, the ValueSet set is incomplete, an expansion total is
inconsistent, or the CodeSystem validators fail.

### Requirement: Read-only preflight
The upload SHALL refuse when a resource with another id already holds the same
canonical `url|version` on the server, following every search page and
re-checking each result's `url` and `version`. A production upload SHALL refuse when the
server has a newer PSGC version unless `--allow-downgrade` is given.
`--dry-run` SHALL run validation and preflight and write nothing.

#### Scenario: Staging copy of the same version
- **WHEN** `CodeSystem/test-PSGC` holds `psgc|3Q-2026` and production 3Q-2026 is uploaded
- **THEN** the upload stops with exit code 2 and tells the user to undo staging first

### Requirement: Confirmation and order
Production writes SHALL ask for confirmation unless `--yes`. The CodeSystem SHALL
be uploaded before the ValueSets, and the upload SHALL stop at the first failure.

### Requirement: Server verification
After upload the server SHALL report the expected CodeSystem version and count,
resolve `$lookup` of `0000000000`, and return the expected `$expand` total for
every ValueSet resolved by `url|version`; otherwise the run exits 1.

### Requirement: Undo
`undo` SHALL delete the target's five ValueSets, then its CodeSystem, after
confirmation, treating 404/410 as already removed. It SHALL refuse when a
resource at a target id holds another canonical URL or, with `--version`,
another version. A failed ValueSet DELETE SHALL stop before the CodeSystem.

### Requirement: Interrupted upload
A PUT without a response SHALL be decided by reading the resource back. Every
failure SHALL name the resources already updated; re-running the same command
SHALL finish the release.

### Requirement: Credentials
The bearer token SHALL be sent only over HTTPS (localhost excepted), and a
server URL with embedded credentials SHALL be refused.
