ValueSet: Barangays
Id: barangays
Title: "Barangays"
Description: "All barangay codes (Geographic Level 'Bgy') of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA)."
* insert ShareableValueSet
* ^url = "https://fhir.doh.gov.ph/phcore/ValueSet/barangays"
* ^version = "3Q-2026"
* ^date = "2026-09-30"
* ^immutable = true
* ^experimental = true

* include codes from system $PSGC|3Q-2026 where geographicLevel = "Bgy"
