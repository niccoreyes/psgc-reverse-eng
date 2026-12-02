ValueSet: Provinces
Id: provinces
Title: "Provinces"
Description: "All province codes (Geographic Level 'Prov') of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA)."
* insert ShareableValueSet
* ^url = "https://fhir.doh.gov.ph/phcore/ValueSet/provinces"
* ^version = "2Q-2026"
* ^date = "2026-06-30"
* ^immutable = true
* ^experimental = true

* include codes from system $PSGC|2Q-2026 where geographicLevel = "Prov"
