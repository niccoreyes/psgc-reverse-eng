ValueSet: Cities
Id: cities
Title: "Cities"
Description: "All city, municipality, and sub-municipality codes (Geographic Level 'City', 'Mun', 'SubMun') of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA), matching the ph-core cityMunicipality address binding."
* insert ShareableValueSet
* ^url = "https://fhir.doh.gov.ph/phcore/ValueSet/cities"
* ^version = "1Q-2026"
* ^date = "2026-03-31"
* ^immutable = true
* ^experimental = true

* include codes from system $PSGC|1Q-2026 where geographicLevel = "City"
* include codes from system $PSGC|1Q-2026 where geographicLevel = "Mun"
* include codes from system $PSGC|1Q-2026 where geographicLevel = "SubMun"
