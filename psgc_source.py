#!/usr/bin/env python3
"""
PSGC source model: reads the WHOLE PSA publication workbook and returns a
validated, typed model. Every FHIR artifact in this repo is built from this
model, so the workbook is the single source of truth.

Sheets used
-----------
PSGC              one row per geographic area (codes, names, levels, attributes)
Metadata          title, originator, publication date, abstract, process,
                  use constraints, disclaimer, contact
National Summary  official counts of Prov / Cities / Mun / Bgy per region
                  (used to cross-check the parsed rows; the build fails on any
                  mismatch)
Notes             general notes, footnotes ("1/", "a/" ...), and the
                  Geographic Level legend

Design rules (lessons from earlier releases)
--------------------------------------------
* Never invent data. No level is guessed from a name, no parent is hardcoded,
  no definition text is synthesised. A blank PSA cell stays blank.
* Columns are located by header pattern, not by position. PSA reorders and
  renames headers between quarters (e.g. "Urban / Rural (based on 2020 CPH)"
  became "... 2024 CPH"; 3Q-2026 added a leading unnamed column).
* Footnote markers are only stripped when the sheet itself declares them.
* Anything unexpected fails the build with a precise message instead of
  silently producing a different artifact.
"""

from __future__ import annotations

import datetime as _dt
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import pandas as pd

# Reserved for the converter's root concept ("Philippine Standard Geographic Code",
# the Philippines as a whole). PSA never publishes it; a sheet row with it fails.
ROOT_CODE = "0000000000"

# PSA 'Geographic Level' values. The Notes sheet legend lists Reg, Prov, Mun,
# Bgy, Dist, SubMun; the data also uses City. Anything else fails the build.
KNOWN_LEVELS = ("Reg", "Prov", "Dist", "City", "Mun", "SubMun", "Bgy")

# Allowed parent level for each child level (None = blank PSA level, which PSA
# uses only for province-equivalent placeholder codes such as 1999900000
# "Special Geographic Area" and 0990100000 "City of Isabela (Not a Province)").
ALLOWED_PARENT_LEVELS = {
    "Reg": {"<top>"},
    "Prov": {"Reg"},
    "Dist": {"Reg"},
    "City": {"Reg", "Prov", "Dist", None},
    "Mun": {"Reg", "Prov", "Dist", None},
    "SubMun": {"City"},
    "Bgy": {"City", "Mun", "SubMun"},
    None: {"Reg"},
}

FILENAME_RE = re.compile(r"PSGC-(?P<q>[1-4])Q-(?P<y>\d{4})-Publication-Datafile\.xlsx$")
CODE_RE = re.compile(r"\d{9,10}")
MARKER_RE = re.compile(r"(?:[a-z]|\d{1,2})/")


class PSGCSourceError(ValueError):
    """Raised when the workbook does not match what the pipeline can trust."""


# --------------------------------------------------------------------------
# Data model
# --------------------------------------------------------------------------

@dataclass
class Column:
    key: str          # stable internal key, also the FHIR property code
    header: str       # header text exactly as published (whitespace collapsed)


@dataclass
class Area:
    code: str
    name: str
    level: Optional[str]
    parent: Optional[str] = None
    attributes: Dict[str, object] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)


@dataclass
class Publication:
    version: str                       # e.g. "3Q-2026"
    date: str                          # ISO yyyy-mm-dd
    title: str
    originator: str
    abstract: Optional[str]
    process: Optional[str]
    progress: Optional[str]
    use_constraints: Optional[str]
    disclaimer: Optional[str]
    contact_name: Optional[str]
    contact_org_unit: Optional[str]
    contact_phone: Optional[str]
    contact_email: Optional[str]
    general_notes: List[str]
    note_sections: Dict[str, List[str]]
    level_legend: Dict[str, str]
    columns: Dict[str, Column]
    areas: List[Area]
    national_population: Optional[int] = None   # National Summary 'PHILIPPINES' row

    # convenience -------------------------------------------------------
    @property
    def by_code(self) -> Dict[str, Area]:
        return {a.code: a for a in self.areas}

    def children(self) -> Dict[Optional[str], List[Area]]:
        out: Dict[Optional[str], List[Area]] = defaultdict(list)
        for a in self.areas:
            out[a.parent].append(a)
        for v in out.values():
            v.sort(key=lambda a: a.code)
        return out


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def clean_text(value) -> Optional[str]:
    """Collapse internal whitespace, trim ends, map empty/NaN to None."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if not isinstance(value, str):
        value = str(value)
    value = " ".join(value.split())
    return value or None


def strict_int(value, what: str) -> Optional[int]:
    """Integer from a cell, or None for blank/#N/A. Rejects fractions, signs,
    thousands-separator noise and any other text."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, bool):
        raise PSGCSourceError(f"{what}: boolean {value!r} is not a count")
    if isinstance(value, int):
        n = value
    elif isinstance(value, float):
        if not value.is_integer():
            raise PSGCSourceError(f"{what}: non-integer {value!r}")
        n = int(value)
    else:
        text = clean_text(value) or ""
        if text.upper() in ("", "#N/A", "N/A"):
            return None
        if not re.fullmatch(r"\d{1,3}(?:,\d{3})*|\d+", text):
            raise PSGCSourceError(f"{what}: non-integer {value!r}")
        n = int(text.replace(",", ""))
    if n < 0:
        raise PSGCSourceError(f"{what}: negative value {n}")
    return n


def version_from_filename(path: str) -> str:
    m = FILENAME_RE.search(os.path.basename(path))
    if not m:
        raise PSGCSourceError(
            f"Input filename {os.path.basename(path)!r} does not match "
            "PSGC-<n>Q-<yyyy>-Publication-Datafile.xlsx; cannot derive version."
        )
    return f"{m.group('q')}Q-{m.group('y')}"


def quarter_of(date_iso: str) -> str:
    d = _dt.date.fromisoformat(date_iso)
    return f"{(d.month - 1) // 3 + 1}Q-{d.year}"


def parse_date(value) -> Optional[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (pd.Timestamp, _dt.datetime, _dt.date)):
        return pd.Timestamp(value).strftime("%Y-%m-%d")
    text = clean_text(value) or ""
    text = re.sub(r"^as of\s+", "", text, flags=re.I)
    for fmt in ("%d %B %Y", "%B %d, %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            return _dt.datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


# --------------------------------------------------------------------------
# Sheet readers
# --------------------------------------------------------------------------

# key -> (regex on collapsed header, required)
COLUMN_PATTERNS: List[Tuple[str, str, bool]] = [
    ("code", r"^10-digit PSGC$", True),
    ("name", r"^Name$", True),
    ("correspondenceCode", r"^Correspondence Code$", False),
    ("geographicLevel", r"^Geographic Level$", True),
    ("oldName", r"^Old names?$", False),
    ("cityClass", r"^City Class$", False),
    ("incomeClassification", r"^Income Classification\b", False),
    ("urbanRural", r"^Urban ?/ ?Rural\b", False),
    ("population", r"^\d{4} Population$", False),
    ("status", r"^Status$", False),
]


def _map_columns(df: pd.DataFrame) -> Tuple[Dict[str, Column], Optional[str], List[str]]:
    """Return (key->Column, population-note column name, unrecognised headers)."""
    found: Dict[str, Column] = {}
    raw_for_key: Dict[str, str] = {}
    unrecognised = []
    headers = list(df.columns)
    for raw in headers:
        header = clean_text(raw) or ""
        if header.startswith("Unnamed"):
            continue
        for key, pattern, _ in COLUMN_PATTERNS:
            if re.search(pattern, header, flags=re.I):
                if key in found:
                    raise PSGCSourceError(f"Two columns match {key!r}: {raw_for_key[key]!r} and {raw!r}")
                found[key] = Column(key, header)
                raw_for_key[key] = raw
                break
        else:
            unrecognised.append(header)
    missing = [k for k, _, req in COLUMN_PATTERNS if req and k not in found]
    if missing:
        raise PSGCSourceError(f"PSGC sheet is missing required column(s): {missing}; headers={headers}")

    # The unnamed column right after the population column holds population
    # qualifiers / footnote markers ("(excluding CITY OF BAGUIO)", "1/").
    pop_note_col = None
    if "population" in raw_for_key:
        idx = headers.index(raw_for_key["population"])
        if idx + 1 < len(headers) and str(headers[idx + 1]).startswith("Unnamed"):
            pop_note_col = headers[idx + 1]
    for key, col in found.items():
        col.raw = raw_for_key[key]  # type: ignore[attr-defined]
    return found, pop_note_col, unrecognised


def read_metadata(xls: pd.ExcelFile) -> Dict[str, Optional[str]]:
    meta = pd.read_excel(xls, "Metadata", header=None)
    fields: Dict[str, str] = {}
    last_key = None
    for _, row in meta.iterrows():
        key = clean_text(row.iloc[0])
        value = row.iloc[1] if len(row) > 1 else None
        if key:
            last_key = key.rstrip(":").strip().lower()
            if pd.notna(value):
                fields[last_key] = value
        elif last_key and pd.notna(value):  # continuation line (e.g. Disclaimer)
            prev = clean_text(fields.get(last_key)) or ""
            fields[last_key] = f"{prev} {clean_text(value)}".strip()
    return fields


def read_notes(xls: pd.ExcelFile) -> Tuple[List[str], Dict[str, str], Dict[str, str], Dict[str, List[str]]]:
    """Return (general notes A.*, footnotes {marker: text}, level legend,
    all sections {section title: [lines as published]})."""
    df = pd.read_excel(xls, "Notes", header=None)
    general: List[str] = []
    footnotes: Dict[str, str] = {}
    legend: Dict[str, str] = {}
    sections: Dict[str, List[str]] = {}
    section = None
    for _, row in df.iterrows():
        cells = [clean_text(v) for v in row.values]
        cells = [c for c in cells if c]
        if not cells:
            continue
        if re.fullmatch(r"[A-Z]\.", cells[0]):
            title = cells[1] if len(cells) > 1 else ""
            section = title.lower()
            sections[title] = []
            continue
        text = " ".join(cells)
        if section is not None:
            sections[list(sections)[-1]].append(text)
        if section == "general notes" and re.match(r"\d+\.\s", text):
            general.append(re.sub(r"^\d+\.\s*", "", text))
        m = re.match(r"^((?:[a-z]|\d{1,2})/)\s*(.+)$", text)
        if m:
            footnotes[m.group(1)] = m.group(2)
        if section and "geographic level" in section:
            m = re.match(r"^(\w+)\s+-\s+(.+)$", text)
            if m:
                legend[m.group(1)] = m.group(2)
    return general, footnotes, legend, sections


def read_national_summary(xls: pd.ExcelFile) -> Tuple[Optional[str], Dict[str, Dict[str, int]]]:
    """Return (as-of date ISO, {region code or 'PH': {Prov, City, Mun, Bgy, Population}})."""
    df = pd.read_excel(xls, "National Summary", header=None, dtype=object)
    as_of = None
    header_row = None
    for i, row in df.iterrows():
        cells = [clean_text(v) for v in row.values]
        for c in cells:
            if c and c.lower().startswith("as of"):
                as_of = parse_date(c)
        if cells and cells[0] == "CODE":
            header_row = i
            break
    if header_row is None:
        raise PSGCSourceError("National Summary: header row starting with 'CODE' not found")
    hdr = [clean_text(v) or "" for v in df.iloc[header_row].values]

    def col(prefix, required=True):
        for j, h in enumerate(hdr):
            if h.upper().startswith(prefix):
                return j
        if required:
            raise PSGCSourceError(f"National Summary: column {prefix!r} not found in {hdr}")
        return None

    cols = {"Prov": col("PROV"), "City": col("CITIES"), "Mun": col("MUN"), "Bgy": col("BGY"),
            "Population": col("POPULATION", required=False), "Region": col("REGION")}
    cols = {k: j for k, j in cols.items() if j is not None}
    out: Dict[str, Dict[str, int]] = {}
    for _, row in df.iloc[header_row + 1:].iterrows():
        code = clean_text(row.iloc[0])
        label = clean_text(row.iloc[cols["Region"]])
        key = None
        if code and CODE_RE.fullmatch(code):
            key = code.zfill(10)
        elif not code and label and label.upper() == "PHILIPPINES":
            key = "PH"
        if key:
            counts = {}
            for k, j in cols.items():
                if k == "Region":
                    continue
                n = strict_int(row.iloc[j], f"National Summary {key} {k}")
                if n is None:
                    raise PSGCSourceError(f"National Summary {key} {k}: blank count")
                counts[k] = n
            out[key] = counts
    if "PH" not in out or len(out) < 2:
        raise PSGCSourceError("National Summary: could not read national/regional totals")
    return as_of, out


# --------------------------------------------------------------------------
# Main loader
# --------------------------------------------------------------------------

def load_publication(path: str) -> Publication:
    version = version_from_filename(path)
    with pd.ExcelFile(path) as xls:
        return _load(path, version, xls)


def _load(path: str, version: str, xls: pd.ExcelFile) -> Publication:
    for sheet in ("PSGC", "Metadata", "National Summary", "Notes"):
        if sheet not in xls.sheet_names:
            raise PSGCSourceError(f"Workbook is missing sheet {sheet!r}; has {xls.sheet_names}")

    meta = read_metadata(xls)
    general_notes, footnotes, legend, note_sections = read_notes(xls)
    summary_as_of, summary = read_national_summary(xls)

    date = parse_date(meta.get("publication date"))
    if not date:
        raise PSGCSourceError(f"Metadata 'Publication date' unreadable: {meta.get('publication date')!r}")
    if quarter_of(date) != version:
        raise PSGCSourceError(
            f"Filename says {version} but Metadata publication date {date} is in {quarter_of(date)}")
    if not summary_as_of:
        raise PSGCSourceError("National Summary: 'As of <date>' line missing or unreadable")
    if summary_as_of != date:
        raise PSGCSourceError(
            f"National Summary 'As of' {summary_as_of} differs from Metadata publication date {date}")

    df = pd.read_excel(xls, "PSGC", dtype=object)
    columns, pop_note_col, unrecognised = _map_columns(df)
    if unrecognised:
        raise PSGCSourceError(
            f"PSGC sheet has unrecognised column(s) {unrecognised}. Map them in COLUMN_PATTERNS "
            "so no published data is silently dropped.")

    c = {k: col.raw for k, col in columns.items()}  # type: ignore[attr-defined]
    raw_codes = df[c["code"]].map(lambda v: clean_text(v) or "")
    is_code = raw_codes.map(lambda s: bool(CODE_RE.fullmatch(s)))

    # Non-code rows that carry entity data = malformed code, never a footnote.
    entity_cols = [c[k] for k in ("geographicLevel", "correspondenceCode") if k in c]
    bad = df[~is_code & df[entity_cols].notna().any(axis=1)]
    if not bad.empty:
        raise PSGCSourceError(
            "Rows with data but an invalid 10-digit PSGC: "
            + "; ".join(f"row {i + 2}: {raw_codes[i]!r} {clean_text(df.at[i, c['name']])!r}" for i in bad.index))

    # Name markers: only those declared in footnote rows of the PSGC sheet
    # itself (3Q-2026: "a/" -> Lucena HUC note). Notes-sheet footnotes such
    # as "1/" are population qualifiers and are never stripped from names.
    sheet_footnotes: Dict[str, str] = {}
    for i in df.index[~is_code]:
        cells = [x for x in (clean_text(v) for v in df.loc[i].values) if x]
        if len(cells) >= 2 and MARKER_RE.fullmatch(cells[0]):
            sheet_footnotes[cells[0]] = cells[1]
    name_markers = sorted(sheet_footnotes, key=len, reverse=True)

    areas: List[Area] = []
    for i in df.index[is_code]:
        row = df.loc[i]
        code = raw_codes[i].zfill(10)
        name = clean_text(row[c["name"]])
        notes: List[str] = []
        if name:
            for mk in name_markers:
                if name.endswith(mk):
                    name = name[: -len(mk)].rstrip()
                    notes.append(sheet_footnotes[mk])
                    break
        if not name:
            raise PSGCSourceError(f"{code}: empty Name")
        # No PSGC name legitimately ends in "/" ("Tondo I/II" does not); a
        # trailing slash means a footnote marker the sheet never declared.
        if name.endswith("/"):
            raise PSGCSourceError(f"{code}: name {name!r} ends with an undeclared footnote marker")

        level = clean_text(row[c["geographicLevel"]])
        if level is not None and level not in KNOWN_LEVELS:
            raise PSGCSourceError(f"{code}: unknown Geographic Level {level!r} (known: {KNOWN_LEVELS})")

        attrs: Dict[str, object] = {}
        for key in ("correspondenceCode", "oldName", "cityClass", "incomeClassification",
                    "urbanRural", "status"):
            if key in c:
                v = clean_text(row[c[key]])
                if v is not None:
                    attrs[key] = v
        if "correspondenceCode" in attrs and not re.fullmatch(r"\d{9}", str(attrs["correspondenceCode"])):
            raise PSGCSourceError(f"{code}: unexpected Correspondence Code {attrs['correspondenceCode']!r}")
        if "population" in c:
            n = strict_int(row[c["population"]], f"{code} population")
            if n is not None:
                attrs["population"] = n
        if pop_note_col is not None:
            pn = clean_text(row[pop_note_col])
            if pn:
                if MARKER_RE.fullmatch(pn):
                    if pn not in footnotes:
                        raise PSGCSourceError(f"{code}: population footnote {pn!r} not declared in Notes")
                    attrs["populationNote"] = footnotes[pn]
                elif re.fullmatch(r"\(.+\)", pn):
                    attrs["populationNote"] = pn[1:-1].strip()
                else:
                    raise PSGCSourceError(
                        f"{code}: unexpected value {pn!r} in the column after population "
                        "(expected a footnote marker or a parenthesised qualifier)")
        # General notes that name this code explicitly (e.g. FVR 0301413033).
        for note in general_notes:
            if f"({code})" in note or re.search(rf"\b{code}\b", note):
                notes.append(note)
        areas.append(Area(code, name, level, attributes=attrs, notes=notes))

    _assign_parents(areas)
    _validate(areas, summary)

    return Publication(
        version=version,
        date=date,
        title=clean_text(meta.get("title")) or "Philippine Standard Geographic Code (PSGC)",
        originator=clean_text(meta.get("originator")) or clean_text(meta.get("organization")) or "",
        abstract=clean_text(meta.get("abstract")),
        process=clean_text(meta.get("process")),
        progress=clean_text(meta.get("progress")),
        use_constraints=clean_text(meta.get("use constraints")),
        disclaimer=clean_text(meta.get("disclaimer")),
        contact_name=clean_text(meta.get("contact name")),
        contact_org_unit=clean_text(meta.get("primary contact")),
        contact_phone=clean_text(meta.get("contact telephone number")),
        contact_email=clean_text(meta.get("contact email address")),
        general_notes=general_notes,
        note_sections=note_sections,
        level_legend=legend,
        columns=columns,
        areas=areas,
        national_population=summary["PH"].get("Population"),
    )


# --------------------------------------------------------------------------
# Hierarchy + validation
# --------------------------------------------------------------------------

def structural_ancestors(code: str) -> List[str]:
    """RRPPPMM000, RRPPP00000, RR00000000 — nearest first, excluding self."""
    out = []
    for cand in (code[:7] + "000", code[:5] + "00000", code[:2] + "00000000"):
        if cand != code and cand not in out:
            out.append(cand)
    return out


def _assign_parents(areas: List[Area]) -> None:
    codes = {a.code for a in areas}
    for a in areas:
        if a.level == "Reg":
            a.parent = None
            continue
        a.parent = next((p for p in structural_ancestors(a.code) if p in codes), None)
        if a.parent is None:
            raise PSGCSourceError(f"{a.code} {a.name!r}: no ancestor code exists in the sheet")


def _validate(areas: List[Area], summary: Dict[str, Dict[str, int]]) -> None:
    by_code: Dict[str, Area] = {}
    for a in areas:
        if a.code in by_code:
            raise PSGCSourceError(f"Duplicate PSGC code {a.code}")
        if a.code == ROOT_CODE:
            raise PSGCSourceError(f"{ROOT_CODE} is reserved for the CodeSystem root; PSA row {a.name!r} uses it")
        by_code[a.code] = a

    errors = []
    for a in areas:
        if a.level is None and a.code[5:] != "00000":
            errors.append(f"{a.code} {a.name!r}: blank Geographic Level on a non province-shaped code")
        parent_level = "<top>" if a.parent is None else by_code[a.parent].level
        if parent_level not in ALLOWED_PARENT_LEVELS[a.level]:
            errors.append(f"{a.code} {a.name!r} ({a.level}) under {a.parent} ({parent_level})")
        if a.level != "Reg" and a.code[:2] != (a.parent or "")[:2]:
            errors.append(f"{a.code}: parent {a.parent} is in another region")
    if errors:
        raise PSGCSourceError("Hierarchy check failed:\n  " + "\n  ".join(errors[:50]))

    # Cross-check against the National Summary sheet (PSA's own totals).
    def region_of(a: Area) -> str:
        return a.code[:2] + "00000000"

    got: Dict[str, Counter] = defaultdict(Counter)
    for a in areas:
        if a.level in ("Prov", "City", "Mun", "Bgy"):
            got[region_of(a)][a.level] += 1
            got["PH"][a.level] += 1
    mismatches = []
    by_code = {a.code: a for a in areas}
    for key, expected in summary.items():
        for lvl, n in expected.items():
            if lvl == "Population":
                region = by_code.get(key)
                if region is not None and region.attributes.get("population") != n:
                    mismatches.append(f"{key} population: sheet {region.attributes.get('population')} "
                                      f"vs National Summary {n}")
                continue
            if got[key][lvl] != n:
                mismatches.append(f"{key} {lvl}: sheet rows {got[key][lvl]} vs National Summary {n}")
    regions = {a.code for a in areas if a.level == "Reg"}
    if regions != set(summary) - {"PH"}:
        mismatches.append(f"Region set differs from National Summary: {sorted(regions ^ (set(summary) - {'PH'}))}")
    if mismatches:
        raise PSGCSourceError("National Summary cross-check failed:\n  " + "\n  ".join(mismatches))
