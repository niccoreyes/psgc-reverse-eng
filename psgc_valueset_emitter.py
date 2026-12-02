#!/usr/bin/env python3
"""
PSGC ValueSet emitter (ph-core canonical ValueSets) built from the workbook.

regions    Geographic Level = Reg
provinces  Geographic Level = Prov
cities     Geographic Level in {City, Mun, SubMun}  (ph-core cityMunicipality binding)
barangays  Geographic Level = Bgy
psgc       every PSA code in the PSGC CodeSystem version (the CodeSystem's
           grouping root 0000000000 is excluded)

Rows that PSA publishes with a blank Geographic Level (province-equivalent
placeholders such as 1999900000 "Special Geographic Area") are only in `psgc`.

Definition (compose) is intensional: a `geographicLevel = <level>` property
filter on the CodeSystem version of the same publication, so the JSON and the
ph-core FSH ValueSets share one identical definition. Level ValueSets also
carry a pre-computed expansion (code + display) for consumers that do not
expand; terminology servers recompute it from compose. Because every include
pins the CodeSystem version, each ValueSet version is immutable.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from typing import Any, Dict, List

from psgc_fhir_converter import CODESYSTEM_URL, JURISDICTION_PH, ROOT_DISPLAY, copyright_text, narrative
from psgc_source import ROOT_CODE, PSGCSourceError, Publication, load_publication

# Publisher of the ph-core IG (../ph-core/sushi-config.yaml), which owns these canonicals.
VALUESET_PUBLISHER = "UP Manila National TeleHealth Center"
VALUESET_BASE = "https://fhir.doh.gov.ph/phcore/ValueSet/"

VALUE_SET_DEFS: Dict[str, Dict[str, Any]] = {
    "regions": {
        "name": "Regions",
        "title": "Regions",
        "description": "All region codes (Geographic Level 'Reg') of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA).",
        "levels": {"Reg"},
    },
    "provinces": {
        "name": "Provinces",
        "title": "Provinces",
        "description": "All province codes (Geographic Level 'Prov') of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA).",
        "levels": {"Prov"},
    },
    "cities": {
        "name": "Cities",
        "title": "Cities",
        "description": "All city, municipality, and sub-municipality codes (Geographic Level 'City', 'Mun', 'SubMun') of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA), matching the ph-core cityMunicipality address binding.",
        "levels": {"City", "Mun", "SubMun"},
    },
    "barangays": {
        "name": "Barangays",
        "title": "Barangays",
        "description": "All barangay codes (Geographic Level 'Bgy') of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA).",
        "levels": {"Bgy"},
    },
    "psgc": {
        "name": "PSGCAllCodes",
        "title": "PSGC (All Codes)",
        "description": "Every code of the Philippine Standard Geographic Code (PSGC) published by the Philippine Statistics Authority (PSA), across all geographic levels, including province-equivalent codes that PSA publishes without a Geographic Level.",
        "levels": None,
    },
}


def members(vs_id: str, pub: Publication):
    levels = VALUE_SET_DEFS[vs_id]["levels"]
    return [a for a in pub.areas if levels is None or a.level in levels]


def compose_for(vs_id: str, version: str) -> Dict[str, Any]:
    levels = VALUE_SET_DEFS[vs_id]["levels"]
    if levels is None:
        return {"include": [{"system": CODESYSTEM_URL, "version": version}],
                "exclude": [{"system": CODESYSTEM_URL, "version": version,
                             "concept": [{"code": ROOT_CODE, "display": ROOT_DISPLAY}]}]}
    return {"include": [
        {"system": CODESYSTEM_URL, "version": version,
         "filter": [{"property": "geographicLevel", "op": "=", "value": lvl}]}
        for lvl in sorted(levels)
    ]}


def expansion_for(vs_id: str, pub: Publication) -> Dict[str, Any]:
    areas = sorted(members(vs_id, pub), key=lambda a: a.code)
    url = VALUESET_BASE + vs_id
    contains: List[Dict[str, Any]] = [
        {"system": CODESYSTEM_URL, "code": a.code, "display": a.name} for a in areas]
    return {
        # deterministic: same publication -> byte-identical output
        "identifier": f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, f'{url}|{pub.version}')}",
        "timestamp": f"{pub.date}T00:00:00+08:00",
        "total": len(contains),
        # version lives in the parameters (as terminology servers emit it), not per code
        "parameter": [{"name": "used-codesystem", "valueUri": f"{CODESYSTEM_URL}|{pub.version}"},
                      {"name": "version", "valueUri": f"{CODESYSTEM_URL}|{pub.version}"}],
        "contains": contains,
    }


def emit_value_set(vs_id: str, pub: Publication) -> Dict[str, Any]:
    defn = VALUE_SET_DEFS[vs_id]
    areas = members(vs_id, pub)
    levels = "all" if defn["levels"] is None else ", ".join(sorted(defn["levels"]))
    vs: Dict[str, Any] = {
        "resourceType": "ValueSet",
        "id": vs_id,
        "text": narrative(
            [("PSGC version", pub.version), ("Publication date", pub.date),
             ("Geographic Level(s)", levels), ("Codes", len(areas))],
            defn["title"], defn["description"]),
        "url": VALUESET_BASE + vs_id,
        "version": pub.version,
        "name": defn["name"],
        "title": defn["title"],
        "status": "draft",
        "experimental": True,
        "date": pub.date,
        "publisher": VALUESET_PUBLISHER,
        "description": defn["description"],
        "jurisdiction": JURISDICTION_PH,
        "immutable": True,
        "copyright": copyright_text(pub),
        "compose": compose_for(vs_id, pub.version),
    }
    if defn["levels"] is not None:
        vs["expansion"] = expansion_for(vs_id, pub)
    return vs


def main() -> int:
    parser = argparse.ArgumentParser(description="Emit PSGC ValueSet JSON resources")
    parser.add_argument("--input", required=True, help="PSGC-<n>Q-<yyyy>-Publication-Datafile.xlsx")
    parser.add_argument("--output-dir", default=".", help="Output directory")
    args = parser.parse_args()
    try:
        pub = load_publication(args.input)
    except PSGCSourceError as e:
        print(f"SOURCE CHECK FAILED: {e}", file=sys.stderr)
        return 2
    os.makedirs(args.output_dir, exist_ok=True)
    for vs_id in VALUE_SET_DEFS:
        vs = emit_value_set(vs_id, pub)
        path = os.path.join(args.output_dir, f"ValueSet-{vs_id}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(vs, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(f"  {vs_id}: {len(members(vs_id, pub))} codes -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
