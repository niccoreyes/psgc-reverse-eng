ValueSet: PSGCAllCodes
Id: psgc
Title: "PSGC (All Codes)"
Description: "Every code of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA), across all geographic levels, including province-equivalent codes that PSA publishes without a Geographic Level."
* insert ShareableValueSet
* ^url = "https://fhir.doh.gov.ph/phcore/ValueSet/psgc"
* ^version = "2Q-2026"
* ^date = "2026-06-30"
* ^immutable = true
* ^experimental = true

* include codes from system $PSGC|2Q-2026
* exclude $PSGC|2Q-2026#0000000000 "Philippine Standard Geographic Code"
