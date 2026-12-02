#!/usr/bin/env python3
"""
PSGC IG Fragment Generator — emits FSH fragment files for ph-core.

CodeSystem FSH: ^content = #fragment with hierarchical subset.
ValueSet FSH:   same version-pinned geographicLevel filter compose as the JSON ValueSets.

Sampling strategy:
  1. Include ALL 18 regions
  2. For each region, pick 1-2 provinces (deterministic, by code order)
  3. For each picked province, pick 1 city/mun
  4. For each picked city/mun, pick 1 barangay
  5. Union with existing ph-core codes
  6. Pad each level to minimum counts: provinces >= 30, cities >= 40, barangays >= 40
  7. Add every selected code's ancestor chain (no orphan sub-trees)

All data comes from psgc_source.load_publication() (whole workbook, validated).
"""

import argparse
import sys
import os
import re
from collections import defaultdict


from psgc_fhir_converter import CODESYSTEM_URL, ROOT_DEFINITION, ROOT_DISPLAY, copyright_text
from psgc_source import ROOT_CODE
from psgc_source import PSGCSourceError, Publication, load_publication
from psgc_valueset_emitter import VALUE_SET_DEFS, VALUESET_BASE

VALUE_SET_NAMES = ["regions", "provinces", "cities", "barangays", "psgc"]
# Titles, names, descriptions and level filters are shared with the JSON
# ValueSets so FSH and JSON never drift apart.
VALUE_SET_TITLES = {k: v["title"] for k, v in VALUE_SET_DEFS.items()}
VALUE_SET_FSH_NAMES = {k: v["name"] for k, v in VALUE_SET_DEFS.items()}
VALUE_SET_DESCRIPTIONS = {k: v["description"] for k, v in VALUE_SET_DEFS.items()}
VALUE_SET_LEVELS = {k: v["levels"] for k, v in VALUE_SET_DEFS.items()}

LEVEL_MINIMUMS = {
    "Reg": 18,
    "Prov": 30,
    "City": 40,
    "Mun": 40,
    "SubMun": 14,
    "Bgy": 40,
}

PH_CORE_DIR = os.path.join(os.path.dirname(__file__), "..", "ph-core")


def fsh_string(text: str) -> str:
    """Escape a value for an FSH double-quoted string."""
    return str(text).replace("\\", "\\\\").replace('"', '\\"')


def extract_fsh_codes(fsh_path: str) -> set:
    codes = set()
    if not os.path.exists(fsh_path):
        return codes
    with open(fsh_path, "r") as f:
        for line in f:
            line = line.strip()
            m = re.match(r'^\*\s*#(\d{10})\b', line)
            if m:
                codes.add(m.group(1))
            m = re.match(r'^\*\s*\$PSGC(?:\|[^#\s]+)?#(\d{10})\b', line)
            if m:
                codes.add(m.group(1))
    return codes


def build_subset(geographic_data: list, ph_core_dir: str) -> tuple:
    code_to_entity = {e["code"]: e for e in geographic_data}
    by_level = defaultdict(list)
    by_parent = defaultdict(list)
    for e in geographic_data:
        by_level[e["level"]].append(e)
        by_parent[e.get("parent_code") or ""].append(e)

    selected = {}
    selected_codes = set()

    def add(entity):
        if entity["code"] not in selected_codes:
            selected_codes.add(entity["code"])
            selected[entity["code"]] = entity

    regions = sorted(by_level.get("Reg", []), key=lambda e: e["code"])
    for region in regions:
        add(region)
        provs = sorted(
            [e for e in by_parent.get(region["code"], []) if e["level"] == "Prov"],
            key=lambda e: e["code"],
        )
        for prov in provs[:2]:
            add(prov)
            cities_muns = sorted(
                [
                    e
                    for e in by_parent.get(prov["code"], [])
                    if e["level"] in {"City", "Mun", "SubMun"}
                ],
                key=lambda e: e["code"],
            )
            for cm in cities_muns[:1]:
                add(cm)
                bgys = sorted(
                    [e for e in by_parent.get(cm["code"], []) if e["level"] == "Bgy"],
                    key=lambda e: e["code"],
                )
                for bgy in bgys[:1]:
                    add(bgy)

    cs_path = os.path.join(ph_core_dir, "input", "fsh", "codeSystems", "psgc.fsh")
    for code in extract_fsh_codes(cs_path):
        if code in code_to_entity:
            add(code_to_entity[code])
    for vs_name in VALUE_SET_NAMES:
        vs_path = os.path.join(ph_core_dir, "input", "fsh", "valueSets", f"{vs_name}.fsh")
        for code in extract_fsh_codes(vs_path):
            if code in code_to_entity:
                add(code_to_entity[code])

    for level, minimum in LEVEL_MINIMUMS.items():
        current = sum(1 for e in selected.values() if e["level"] == level)
        if current < minimum:
            candidates = sorted(
                [e for e in by_level.get(level, []) if e["code"] not in selected_codes],
                key=lambda e: e["code"],
            )
            needed = minimum - current
            for e in candidates[:needed]:
                add(e)

    # Ancestor closure: every selected code keeps its real parent chain so the
    # fragment hierarchy never shows a city/barangay as a top-level concept.
    for code in list(selected_codes):
        parent = code_to_entity[code].get("parent_code")
        while parent and parent in code_to_entity and parent not in selected_codes:
            add(code_to_entity[parent])
            parent = code_to_entity[parent].get("parent_code")

    subset_entities = sorted(selected.values(), key=lambda e: (e.get("parent_code") or "", e["code"]))
    return subset_entities


def emit_codesystem_fsh(output_dir: str, pub: Publication, subset: list):
    version = pub.version
    code_to_entity = {e["code"]: e for e in subset}
    children_of = defaultdict(list)
    roots = []
    for e in subset:
        parent = e.get("parent_code")
        if parent and parent in code_to_entity:
            children_of[parent].append(e)
        elif e["level"] != "Reg":
            raise ValueError(f"FSH fragment: {e['code']} would be top-level without its parent {parent}")
        else:
            roots.append(e)
    for k in children_of:
        children_of[k].sort(key=lambda e: e["code"])
    roots.sort(key=lambda e: e["code"])

    lines = [
        "CodeSystem: PSGC",
        "Id: PSGC",
        f'Title: "{fsh_string(pub.title)}"',
        f'Description: "{fsh_string(pub.abstract or pub.title)} (Fragment: a sample of the complete CodeSystem published separately.)"',
        "* insert ShareableCodeSystem",
        f'* ^url = "{CODESYSTEM_URL}"',
        f'* ^version = "{version}"',
        f'* ^date = "{pub.date}"',
        f'* ^publisher = "{fsh_string(pub.originator)}"',
        f'* ^copyright = "{fsh_string(copyright_text(pub))}"',
        "* ^caseSensitive = true",
        "* ^content = #fragment",
        "* ^hierarchyMeaning = #part-of",
        "* ^experimental = true",
        # Same property definition as the complete CodeSystem so the
        # filter-based ValueSets expand inside the IG as well.
        "* ^property[0].code = #geographicLevel",
        "* ^property[0].description = \"PSA 'Geographic Level' (Reg, Prov, City, Mun, SubMun, Bgy).\"",
        "* ^property[0].type = #string",
        "* ^property[1].code = #notSelectable",
        '* ^property[1].uri = "http://hl7.org/fhir/concept-properties#notSelectable"',
        "* ^property[1].type = #boolean",
        "",
        # Same single grouping root as the complete CodeSystem.
        f'* #{ROOT_CODE} "{fsh_string(ROOT_DISPLAY)}" "{fsh_string(ROOT_DEFINITION)}"',
        "  * ^property[0].code = #notSelectable",
        "  * ^property[0].valueBoolean = true",
    ]

    def emit_node(entity, indent=0):
        prefix = "  " * indent + "* #"
        lines.append(f'{prefix}{entity["code"]} "{fsh_string(entity["display"])}"')
        if entity.get("level"):
            sub = "  " * (indent + 1) + "* "
            lines.append(f'{sub}^property[0].code = #geographicLevel')
            lines.append(f'{sub}^property[0].valueString = "{entity["level"]}"')
        for child in children_of.get(entity["code"], []):
            emit_node(child, indent + 1)

    for region in roots:
        emit_node(region, indent=1)

    path = os.path.join(output_dir, "codeSystems", "psgc.fsh")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    count = sum(1 for l in lines if l.strip().startswith("* #"))  # concept lines only
    print(f"  CodeSystem FSH: {count} hierarchical codes → {path}")


def emit_valueset_fsh(name: str, output_dir: str, pub: Publication, subset: list, levels: set | None):
    version = pub.version
    title = VALUE_SET_TITLES[name]
    desc = VALUE_SET_DESCRIPTIONS[name]
    lines = [
        f"ValueSet: {VALUE_SET_FSH_NAMES[name]}",
        f"Id: {name}",
        f'Title: "{fsh_string(title)}"',
        f'Description: "{fsh_string(desc)}"',
        "* insert ShareableValueSet",
        f'* ^url = "{VALUESET_BASE}{name}"',
        f'* ^version = "{version}"',
        f'* ^date = "{pub.date}"',
        "* ^immutable = true",
        "* ^experimental = true",
        "",
    ]
    if levels is None:
        lines.append(f'* include codes from system $PSGC|{version}')
        lines.append(f'* exclude $PSGC|{version}#{ROOT_CODE} "{fsh_string(ROOT_DISPLAY)}"')
    else:
        # Intensional definition, identical to the standalone JSON compose:
        # full membership on a terminology server, sample inside the IG.
        for level in sorted(levels):
            lines.append(f'* include codes from system $PSGC|{version} where geographicLevel = "{level}"')

    path = os.path.join(output_dir, "valueSets", f"{name}.fsh")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"  ValueSet {name}: {sorted(levels) if levels else 'all codes'} → {path}")


def areas_as_entities(pub: Publication) -> list:
    return [{"code": a.code, "display": a.name, "level": a.level, "parent_code": a.parent} for a in pub.areas]


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate IG-fragment FSH files for ph-core")
    parser.add_argument("--input", required=True, help="PSGC-<n>Q-<yyyy>-Publication-Datafile.xlsx")
    parser.add_argument("--output-dir", default="dist/psgc-fsh-fragments", help="Output directory")
    parser.add_argument("--ph-core-dir", default=PH_CORE_DIR, help="Path to ph-core repo")
    args = parser.parse_args()
    try:
        pub = load_publication(args.input)
    except PSGCSourceError as e:
        print(f"SOURCE CHECK FAILED: {e}", file=sys.stderr)
        return 2

    from collections import Counter
    subset = build_subset(areas_as_entities(pub), args.ph_core_dir)
    print(f"{pub.version}: subset {len(subset)} codes {dict(Counter(e['level'] for e in subset))}")
    emit_codesystem_fsh(args.output_dir, pub, subset)
    for name in VALUE_SET_NAMES:
        emit_valueset_fsh(name, args.output_dir, pub, subset, VALUE_SET_LEVELS[name])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
