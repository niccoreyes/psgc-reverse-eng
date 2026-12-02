#!/usr/bin/env python3
"""
PSGC -> FHIR R4 CodeSystem.

Builds https://psa.gov.ph/classification/psgc from the PSA publication
workbook via psgc_source.load_publication(), which reads and cross-checks the
whole workbook (PSGC, Metadata, National Summary, Notes sheets). Nothing in
the CodeSystem is invented: every metadata value, display, property value and
note comes from the workbook.

Usage:
    python psgc_fhir_converter.py --input PSGC-3Q-2026-Publication-Datafile.xlsx \
        --output dist/3Q-2026/CodeSystem-PSGC.json
"""

from __future__ import annotations

import argparse
import html
import json
import os
import sys
from collections import Counter
from typing import Any, Dict, List

from psgc_source import ROOT_CODE, Area, PSGCSourceError, Publication, load_publication

CODESYSTEM_URL = "https://psa.gov.ph/classification/psgc"
CODESYSTEM_ID = "PSGC"
ALL_CODES_VALUESET_URL = "https://fhir.doh.gov.ph/phcore/ValueSet/psgc"
# Single top concept so hierarchy browsers (Shrimp, IG viewers) show one tree.
# Not a PSA code: it is notSelectable and excluded from every ValueSet.
ROOT_DISPLAY = "Philippine Standard Geographic Code"
ROOT_DEFINITION = ("The Philippines as a whole: the single top concept of the PSGC hierarchy, "
                   "whose children are the regions. Grouping concept only, not a PSA-published "
                   "geographic code; not selectable for data entry.")
JURISDICTION_PH = [{"coding": [{"system": "urn:iso:std:iso:3166", "code": "PH", "display": "Philippines"}]}]
MAINTAINER_CONTACT = {
    "name": "PSGC FHIR conversion maintainer",
    "telecom": [{"system": "email", "value": "admin@upmsilab.org"}],
}

# FHIR property code -> (type, description). The published column header is
# appended to each description so the source wording is retained.
PROPERTY_DEFS: Dict[str, tuple] = {
    "parent": ("code", "Immediate parent area in the PSGC hierarchy (mirrors concept nesting)."),
    # R4: a 'code'-typed property must hold a code of THIS CodeSystem (only
    # 'parent' does), so PSA classifier values are strings.
    "geographicLevel": ("string", "PSA 'Geographic Level'."),
    "correspondenceCode": ("string", "PSA 'Correspondence Code' (former 9-digit PSGC)."),
    "oldName": ("string", "PSA 'Old names'."),
    "cityClass": ("string", "PSA 'City Class': CC = Component City, HUC = Highly Urbanized City, "
                          "ICC = Independent Component City."),
    "incomeClassification": ("string", "PSA income classification of the LGU."),
    "urbanRural": ("string", "PSA urban/rural classification of the barangay: U = Urban, R = Rural."),
    "population": ("integer", "PSA census population."),
    "populationNote": ("string", "Qualifier or footnote attached to the population value."),
    "psgcStatus": ("string", "PSA 'Status' column (e.g. 'Capital', 'Pob.' = poblacion)."),
    "note": ("string", "PSA note or footnote that names this area."),
    "notSelectable": ("boolean", "Grouping concept that is not meant to be recorded in data "
                                 "(only the root concept 0000000000)."),
}
PROPERTY_URIS = {
    "parent": "http://hl7.org/fhir/concept-properties#parent",
    "notSelectable": "http://hl7.org/fhir/concept-properties#notSelectable",
}
PROPERTY_TYPES = {k: v[0] for k, v in PROPERTY_DEFS.items()}
VALUE_KEY = {"code": "valueCode", "string": "valueString", "integer": "valueInteger",
             "boolean": "valueBoolean"}
# source attribute key -> FHIR property code
ATTR_TO_PROPERTY = {
    "correspondenceCode": "correspondenceCode",
    "oldName": "oldName",
    "cityClass": "cityClass",
    "incomeClassification": "incomeClassification",
    "urbanRural": "urbanRural",
    "population": "population",
    "populationNote": "populationNote",
    "status": "psgcStatus",
}


def trim_boundary_whitespace(value: Any) -> Any:
    """Trim leading/trailing whitespace from terminology text values."""
    return value.strip() if isinstance(value, str) else value


# --------------------------------------------------------------------------
# Builders
# --------------------------------------------------------------------------

def property_definitions(pub: Publication) -> List[Dict[str, Any]]:
    used = {"parent", "geographicLevel", "notSelectable"}
    for a in pub.areas:
        used.update(ATTR_TO_PROPERTY[k] for k in a.attributes)
        if a.notes:
            used.add("note")
    legend = "; ".join(f"{k} = {v}" for k, v in pub.level_legend.items())
    out = []
    for code, (ptype, desc) in PROPERTY_DEFS.items():
        if code not in used:
            continue
        source_col = next((col for key, col in pub.columns.items()
                           if ATTR_TO_PROPERTY.get(key, key) == code), None)
        if code == "geographicLevel" and legend:
            desc = f"{desc} Values as published (Notes legend: {legend}; City = City)."
        elif source_col and source_col.header not in desc:
            desc = f"{desc} Source column: '{source_col.header}'."
        notes = notes_for_property(pub, code)
        if notes:
            desc = f"{desc} PSA notes: {notes}"
        prop = {"code": code}
        if code in PROPERTY_URIS:
            prop["uri"] = PROPERTY_URIS[code]
        prop["description"] = desc
        prop["type"] = ptype
        out.append(prop)
    return out


# FHIR property code -> keyword identifying its section title in the Notes sheet
NOTE_SECTION_KEYWORDS = {
    "incomeClassification": "income classification",
    "urbanRural": "urban",
    "population": "population",
}


def notes_for_property(pub: Publication, prop_code: str) -> str:
    keyword = NOTE_SECTION_KEYWORDS.get(prop_code)
    if not keyword:
        return ""
    for title, lines in pub.note_sections.items():
        if keyword in title.lower():
            return " ".join(lines)
    return ""


def concept_for(area: Area, children: Dict[Any, List[Area]]) -> Dict[str, Any]:
    concept: Dict[str, Any] = {"code": area.code, "display": area.name}
    props: List[Dict[str, Any]] = [{"code": "parent", "valueCode": area.parent or ROOT_CODE}]
    if area.level:
        props.append({"code": "geographicLevel", "valueString": area.level})
    for key, prop_code in ATTR_TO_PROPERTY.items():
        if key in area.attributes:
            ptype = PROPERTY_TYPES[prop_code]
            value = area.attributes[key]
            props.append({"code": prop_code, VALUE_KEY[ptype]: int(value) if ptype == "integer" else str(value)})
    for note in area.notes:
        props.append({"code": "note", "valueString": note})
    if props:
        concept["property"] = props
    kids = children.get(area.code)
    if kids:
        concept["concept"] = [concept_for(k, children) for k in kids]
    return concept


def root_concept(pub: Publication, children: Dict[Any, List[Area]]) -> Dict[str, Any]:
    props: List[Dict[str, Any]] = [{"code": "notSelectable", "valueBoolean": True}]
    if pub.national_population is not None:
        props.append({"code": "population", "valueInteger": pub.national_population})
    return {
        "code": ROOT_CODE,
        "display": ROOT_DISPLAY,
        "definition": ROOT_DEFINITION,
        "property": props,
        "concept": [concept_for(a, children) for a in children.get(None, [])],
    }


def narrative(summary_rows: List[tuple], heading: str, intro: str) -> Dict[str, str]:
    rows = "".join(f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
                   for k, v in summary_rows)
    div = (f'<div xmlns="http://www.w3.org/1999/xhtml"><p><b>{html.escape(heading)}</b></p>'
           f"<p>{html.escape(intro)}</p><table><tbody>{rows}</tbody></table></div>")
    return {"status": "generated", "div": div}


def publisher_contacts(pub: Publication) -> List[Dict[str, Any]]:
    contacts = []
    telecom = []
    if pub.contact_phone:
        telecom.append({"system": "phone", "value": pub.contact_phone})
    if pub.contact_email:
        telecom.append({"system": "email", "value": pub.contact_email})
    if telecom or pub.contact_org_unit:
        c: Dict[str, Any] = {}
        org = ", ".join(x for x in (pub.contact_org_unit, pub.originator) if x)
        name = f"{pub.contact_name} ({org})" if pub.contact_name and org else (pub.contact_name or org)
        if name:
            c["name"] = name
        if telecom:
            c["telecom"] = telecom
        contacts.append(c)
    contacts.append(MAINTAINER_CONTACT)
    return contacts


def copyright_text(pub: Publication) -> str:
    parts = [x if x.endswith((".", "!", "?")) else x + "." for x in (pub.use_constraints, pub.disclaimer) if x]
    return " ".join(parts)


def description_markdown(pub: Publication) -> str:
    parts = [p for p in (pub.abstract, pub.process) if p]
    if pub.progress:
        parts.append(f"Progress: {pub.progress}.")
    if pub.general_notes:
        parts.append("PSA general notes:\n\n" + "\n".join(f"{i}. {n}" for i, n in enumerate(pub.general_notes, 1)))
    return "\n\n".join(parts)


def build_codesystem(pub: Publication) -> Dict[str, Any]:
    children = pub.children()
    # keep the workbook's row order (PSA presentation order) at every level
    order = {a.code: i for i, a in enumerate(pub.areas)}
    for v in children.values():
        v.sort(key=lambda a: order[a.code])

    levels = Counter(a.level or "(blank)" for a in pub.areas)
    cs: Dict[str, Any] = {
        "resourceType": "CodeSystem",
        "id": CODESYSTEM_ID,
        "text": narrative(
            [("Version", pub.version), ("Publication date", pub.date),
             ("Concepts", f"{len(pub.areas) + 1} ({len(pub.areas)} PSA codes + root {ROOT_CODE})")]
            + [(f"Geographic Level {k}", v) for k, v in sorted(levels.items())],
            pub.title, f"Published by {pub.originator}. Generated from the PSA publication workbook."),
        "url": CODESYSTEM_URL,
        "version": pub.version,
        "name": "PSGC",
        "title": pub.title,
        "status": "draft",
        "experimental": True,
        "date": pub.date,
        "publisher": pub.originator,
        "contact": publisher_contacts(pub),
        "description": description_markdown(pub),
        "jurisdiction": JURISDICTION_PH,
        "copyright": copyright_text(pub),
        "caseSensitive": True,
        # No CodeSystem.valueSet: R4 requires it to name a ValueSet holding every
        # code, and the all-codes ValueSet excludes the grouping root.
        "hierarchyMeaning": "part-of",
        "compositional": False,
        "content": "complete",
        "count": len(pub.areas) + 1,
        "property": property_definitions(pub),
        "concept": [root_concept(pub, children)],
    }
    return {k: v for k, v in cs.items() if v not in (None, "", [])}


# --------------------------------------------------------------------------
# Validation of the emitted resource (also used by upload scripts)
# --------------------------------------------------------------------------

def _walk(concepts, parent=None):
    for c in concepts:
        yield c, parent
        yield from _walk(c.get("concept", []), c.get("code"))


def validate_fhir_codesystem_structure(fhir_structure: Dict[str, Any]) -> bool:
    """Structural checks on a CodeSystem dict. Prints the first problem found."""
    for field in ("resourceType", "id", "url", "version", "status", "content", "concept"):
        if field not in fhir_structure:
            print(f"Validation error: Missing required field '{field}'")
            return False
    if fhir_structure["resourceType"] != "CodeSystem":
        print("Validation error: resourceType must be 'CodeSystem'")
        return False
    if fhir_structure["status"] not in ("draft", "active", "retired", "unknown"):
        print("Validation error: invalid status")
        return False
    if fhir_structure["content"] not in ("not-present", "example", "fragment", "complete", "supplement"):
        print("Validation error: invalid content")
        return False
    if not isinstance(fhir_structure["concept"], list):
        print("Validation error: 'concept' field must be a list")
        return False
    for concept, _ in _walk(fhir_structure["concept"]):
        if not concept.get("code") or not concept.get("display"):
            print(f"Validation error: concept missing code/display: {concept.get('code')}")
            return False
    return True


def validate_against_fhir_terminology_server_requirements(fhir_structure: Dict[str, Any]) -> bool:
    """Terminology checks: unique codes, declared properties, parent == nesting, count."""
    url = fhir_structure.get("url", "")
    if not url.startswith(("http://", "https://")):
        print(f"Terminology server validation error: invalid url {url!r}")
        return False
    if not fhir_structure.get("version"):
        print("Terminology server validation error: missing version")
        return False
    concepts = fhir_structure.get("concept", [])
    if any(c.get("concept") for c in concepts) and "hierarchyMeaning" not in fhir_structure:
        print("Terminology server validation error: nested concepts without hierarchyMeaning")
        return False
    declared = {}
    for p in fhir_structure.get("property", []):
        if "code" not in p or "type" not in p:
            print("Terminology server validation error: property missing code/type")
            return False
        declared[p["code"]] = p["type"]
    seen = set()
    parent_declared = "parent" in declared
    for concept, parent in _walk(concepts):
        if parent_declared and parent and not any(
                p["code"] == "parent" for p in concept.get("property", [])):
            print(f"Terminology server validation error: {concept['code']} lacks parent property")
            return False
        code = concept["code"]
        if code in seen:
            print(f"Terminology server validation error: duplicate code {code}")
            return False
        seen.add(code)
        for p in concept.get("property", []):
            if p["code"] not in declared:
                print(f"Terminology server validation error: undeclared property {p['code']!r} on {code}")
                return False
            expected_key = VALUE_KEY.get(declared[p["code"]])
            value_keys = [k for k in p if k.startswith("value")]
            if expected_key and value_keys != [expected_key]:
                print(f"Terminology server validation error: {code} property {p['code']!r} uses "
                      f"{value_keys}, declared type needs {expected_key}")
                return False
            if p["code"] == "parent" and p.get("valueCode") != parent:
                print(f"Terminology server validation error: {code} parent property "
                      f"{p.get('valueCode')} != nesting parent {parent}")
                return False
    if "count" in fhir_structure and fhir_structure["count"] != len(seen):
        print(f"Terminology server validation error: count {fhir_structure['count']} != {len(seen)} concepts")
        return False
    return True


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Convert a PSA PSGC publication workbook to a FHIR CodeSystem")
    parser.add_argument("--input", required=True, help="PSGC-<n>Q-<yyyy>-Publication-Datafile.xlsx")
    parser.add_argument("--output", required=True, help="Output CodeSystem JSON path")
    args = parser.parse_args()

    try:
        pub = load_publication(args.input)
    except PSGCSourceError as e:
        print(f"SOURCE CHECK FAILED: {e}", file=sys.stderr)
        return 2

    cs = build_codesystem(pub)
    if not (validate_fhir_codesystem_structure(cs) and validate_against_fhir_terminology_server_requirements(cs)):
        return 1

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(cs, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"{pub.version} ({pub.date}): {cs['count']} concepts, "
          f"{len(cs['property'])} properties -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
