"""Regression tests for the PSA workbook, FHIR artifacts, and upload helpers."""

import json
import io
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

from psgc_fhir_converter import (
    build_codesystem,
    validate_against_fhir_terminology_server_requirements,
    validate_fhir_codesystem_structure,
)
from psgc_ig_fragments import (
    areas_as_entities,
    build_subset,
    emit_codesystem_fsh,
    extract_fsh_codes,
    fsh_string,
)
from psgc_source import PSGCSourceError, load_publication
from psgc_valueset_emitter import VALUE_SET_DEFS, emit_value_set
import psgc_upload
from psgc_upload import PreflightError, Release, ReleaseError, for_target, validate_release, version_key


WORKBOOK_NAME = "PSGC-3Q-2026-Publication-Datafile.xlsx"
REAL_WORKBOOK = Path(__file__).with_name(WORKBOOK_NAME)
PUBLISHER = "Philippine Statistics Authority (PSA)"
PSGC_URL = "https://psa.gov.ph/classification/psgc"
BLANK_LEVEL_CODES = {"1999900000", "0990100000"}


def walk_concepts(concepts, parent=None):
    for concept in concepts:
        yield concept, parent
        yield from walk_concepts(concept.get("concept", []), concept["code"])


@unittest.skipUnless(REAL_WORKBOOK.is_file(), f"{WORKBOOK_NAME} is missing")
class TestPublishedWorkbook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.publication = load_publication(REAL_WORKBOOK)
        cls.areas_by_code = cls.publication.by_code
        cls.codesystem = build_codesystem(cls.publication)
        cls.concepts = list(walk_concepts(cls.codesystem["concept"]))
        cls.concepts_by_code = {concept["code"]: concept for concept, _ in cls.concepts}

    def test_area_counts_and_blank_levels(self):
        self.assertEqual(len(self.publication.areas), 43768)
        self.assertEqual(
            Counter(area.level for area in self.publication.areas),
            {"Reg": 18, "Prov": 82, "City": 149, "Mun": 1493,
             "SubMun": 14, "Bgy": 42010, None: 2},
        )
        self.assertEqual(
            {area.code for area in self.publication.areas if area.level is None},
            BLANK_LEVEL_CODES,
        )

    def test_hierarchy_for_special_areas(self):
        expected_parents = {
            "1999900000": "1900000000",
            "1999901000": "1999900000",
            "1999901001": "1999901000",
            "0990101000": "0990100000",
            "0990100000": "0900000000",
            "1381701000": "1300000000",
            "1380601001": "1380601000",
        }
        for code, parent in expected_parents.items():
            with self.subTest(code=code):
                self.assertEqual(self.areas_by_code[code].parent, parent)
        for area in self.publication.areas:
            if area.level == "Reg":
                self.assertIsNone(area.parent, area.code)

    def test_lucena_display_and_name_footnote(self):
        lucena = self.areas_by_code["0431200000"]
        self.assertEqual(lucena.name, "City of Lucena")
        self.assertTrue(any("treated as an HUC for statistical purposes" in note
                            for note in lucena.notes), lucena.notes)
        concept = self.concepts_by_code[lucena.code]
        self.assertEqual(concept["display"], "City of Lucena")
        self.assertEqual(
            [prop["valueString"] for prop in concept["property"] if prop["code"] == "note"],
            lucena.notes,
        )

    def test_general_note_attaches_to_fvr(self):
        area = self.areas_by_code["0301413033"]
        fvr_notes = [note for note in self.publication.general_notes
                     if "(0301413033)" in note and "Barangay FVR" in note]
        self.assertEqual(len(fvr_notes), 1)
        self.assertIn(fvr_notes[0], area.notes)

    def test_population_qualifier_and_resolved_footnote(self):
        expected = {
            "1401100000": "excluding CITY OF BAGUIO",
            "0401007019": (
                "including the population count of Barangay San Rafael per G.R. No. "
                "234228 issued on 25 February 2025"
            ),
        }
        for code, note in expected.items():
            with self.subTest(code=code):
                self.assertEqual(self.areas_by_code[code].attributes["populationNote"], note)
                self.assertIn({"code": "populationNote", "valueString": note},
                              self.concepts_by_code[code]["property"])

    def test_publication_and_codesystem_metadata(self):
        self.assertEqual(self.publication.version, "3Q-2026")
        self.assertEqual(self.publication.date, "2026-09-30")
        self.assertEqual(self.publication.originator, PUBLISHER)
        self.assertEqual(self.codesystem["version"], "3Q-2026")
        self.assertEqual(self.codesystem["date"], "2026-09-30")
        self.assertEqual(self.codesystem["publisher"], PUBLISHER)
        self.assertEqual(self.codesystem["url"], PSGC_URL)
        self.assertIs(self.codesystem["caseSensitive"], True)
        self.assertNotIn("valueSet", self.codesystem)  # psgc ValueSet excludes the root

    def test_codesystem_coverage_and_properties(self):
        self.assertEqual(self.codesystem["count"], 43769)
        self.assertEqual(len(self.concepts), 43769)
        self.assertEqual(self.concepts_by_code.keys() - {"0000000000"}, self.areas_by_code.keys())
        declarations = {prop["code"] for prop in self.codesystem["property"]}
        for concept, parent in self.concepts:
            code = concept["code"]
            props = concept.get("property", [])
            self.assertFalse({prop["code"] for prop in props} - declarations, code)
            parent_props = [prop["valueCode"] for prop in props if prop["code"] == "parent"]
            self.assertEqual(parent_props, [parent] if parent is not None else [], code)
            if code == "0000000000":
                continue
            self.assertEqual(parent, self.areas_by_code[code].parent or "0000000000", code)
            if code in BLANK_LEVEL_CODES:
                self.assertNotIn("geographicLevel", {prop["code"] for prop in props})

    def test_single_root_groups_the_regions(self):
        self.assertEqual(len(self.codesystem["concept"]), 1)
        root = self.codesystem["concept"][0]
        self.assertEqual((root["code"], root["display"]), ("0000000000", "Philippine Standard Geographic Code"))
        props = {p["code"]: p for p in root["property"]}
        self.assertIs(props["notSelectable"]["valueBoolean"], True)
        self.assertEqual(props["population"]["valueInteger"], self.publication.national_population)
        self.assertNotIn("parent", props)
        self.assertNotIn("geographicLevel", props)
        regions = sorted(c["code"] for c in root["concept"])
        self.assertEqual(regions, sorted(a.code for a in self.publication.areas if a.level == "Reg"))
        declared = {p["code"]: p for p in self.codesystem["property"]}
        self.assertEqual(declared["notSelectable"]["uri"], "http://hl7.org/fhir/concept-properties#notSelectable")
        self.assertEqual(declared["notSelectable"]["type"], "boolean")

    def test_codesystem_passes_both_validators(self):
        self.assertIs(validate_fhir_codesystem_structure(self.codesystem), True)
        self.assertIs(validate_against_fhir_terminology_server_requirements(self.codesystem), True)

    def test_valueset_membership_and_version_pins(self):
        expected_level_sets = {
            "regions": (18, {"Reg"}),
            "provinces": (82, {"Prov"}),
            "cities": (1656, {"City", "Mun", "SubMun"}),
            "barangays": (42010, {"Bgy"}),
        }
        self.assertEqual(set(VALUE_SET_DEFS), set(expected_level_sets) | {"psgc"})
        for vs_id in VALUE_SET_DEFS:
            with self.subTest(vs_id=vs_id):
                value_set = emit_value_set(vs_id, self.publication)
                self.assertEqual(value_set["url"], f"https://fhir.doh.gov.ph/phcore/ValueSet/{vs_id}")
                self.assertTrue(value_set["immutable"])
                includes = value_set["compose"]["include"]
                for include in includes:
                    self.assertEqual(include["system"], PSGC_URL)
                    self.assertEqual(include["version"], "3Q-2026")
                    self.assertNotIn("concept", include)
                if vs_id == "psgc":
                    self.assertEqual(len(includes), 1)
                    self.assertNotIn("filter", includes[0])
                    self.assertNotIn("expansion", value_set)
                    self.assertEqual(value_set["compose"]["exclude"], [{
                        "system": PSGC_URL, "version": "3Q-2026",
                        "concept": [{"code": "0000000000", "display": "Philippine Standard Geographic Code"}]}])
                else:
                    count, levels = expected_level_sets[vs_id]
                    filtered = {f["value"] for inc in includes for f in inc["filter"]
                                if f["property"] == "geographicLevel" and f["op"] == "="}
                    self.assertEqual(filtered, levels)
                    expansion = value_set["expansion"]
                    self.assertEqual(expansion["total"], count)
                    members = {c["code"] for c in expansion["contains"]}
                    self.assertEqual(len(members), count)
                    self.assertTrue(BLANK_LEVEL_CODES.isdisjoint(members))
                    self.assertEqual(members, {a.code for a in self.publication.areas
                                               if a.level in levels})
                    self.assertNotIn("version", expansion["contains"][0])
                    self.assertIn({"name": "version", "valueUri": f"{PSGC_URL}|3Q-2026"}, expansion["parameter"])

    def test_codesystem_fragment_has_root_then_regions(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            subset = build_subset(areas_as_entities(self.publication), output_dir / "ph-core")
            with redirect_stdout(io.StringIO()):
                emit_codesystem_fsh(output_dir, self.publication, subset)
            fragment = (output_dir / "codeSystems" / "psgc.fsh").read_text(encoding="utf-8")
        roots = [line.split()[1][1:] for line in fragment.splitlines() if line.startswith("* #")]
        self.assertEqual(roots, ["0000000000"])
        second = [line.split()[1][1:] for line in fragment.splitlines() if line.startswith("  * #")]
        regions = sorted(area.code for area in self.publication.areas if area.level == "Reg")
        self.assertEqual(second, regions)
        self.assertIn("\n    * #", fragment)


class TestWorkbookGuards(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.workbook = Path(directory.name) / WORKBOOK_NAME
        self.rows = [
            ["0100000000", "Region I", None, "Reg", None],
            ["0102800000", "Province", None, "Prov", None],
            ["0102801000", "Municipality", None, "Mun", None],
            ["0102801001", "Barangay", None, "Bgy", None],
        ]

    def write_workbook(self, *, date="30 September 2026", counts=(1, 0, 1, 1), extra_column=None):
        psgc = pd.DataFrame(self.rows, columns=[
            "10-digit PSGC", "Name", "Correspondence Code", "Geographic Level", "Status",
        ])
        if extra_column:
            psgc[extra_column] = "Unmapped data"
        metadata = pd.DataFrame([
            ["Title:", "Philippine Standard Geographic Code (PSGC)"],
            ["Originator:", PUBLISHER],
            ["Publication date:", date],
        ])
        summary = pd.DataFrame([
            ["As of " + date],
            ["CODE", "REGION", "PROV.", "CITIES", "MUN.", "BGY."],
            [None, "PHILIPPINES", *counts],
            ["0100000000", "Region I", *counts],
        ])
        notes = pd.DataFrame([["A.", "General Notes"],
                              ["E.", 'Column "Geographic Level"'],
                              ["Reg - Region", None]])
        with pd.ExcelWriter(self.workbook, engine="openpyxl") as writer:
            psgc.to_excel(writer, sheet_name="PSGC", index=False)
            for name, sheet in [("Metadata", metadata), ("National Summary", summary), ("Notes", notes)]:
                sheet.to_excel(writer, sheet_name=name, index=False, header=False)

    def assert_source_error(self, message):
        with self.assertRaisesRegex(PSGCSourceError, message):
            load_publication(self.workbook)

    def test_malformed_code_with_level(self):
        self.rows[-1][0] = "010280100X"
        self.write_workbook()
        self.assert_source_error("invalid 10-digit PSGC")

    def test_unknown_geographic_level(self):
        self.rows[-1][3] = "Village"
        self.write_workbook()
        self.assert_source_error("unknown Geographic Level")

    def test_duplicate_code(self):
        self.rows.append(self.rows[-1].copy())
        self.write_workbook()
        self.assert_source_error("Duplicate PSGC code")

    def test_filename_quarter_disagrees_with_publication_date(self):
        self.write_workbook(date="30 June 2026")
        self.assert_source_error("Filename says 3Q-2026.*2Q-2026")

    def test_national_summary_count_mismatch(self):
        self.write_workbook(counts=(1, 0, 1, 2))
        self.assert_source_error("National Summary cross-check failed")

    def test_unrecognised_extra_column(self):
        self.write_workbook(extra_column="Extra")
        self.assert_source_error("unrecognised column.*Extra")

    def test_fractional_summary_count(self):
        self.write_workbook(counts=(1, 0, 1, 1.9))
        self.assert_source_error("non-integer")

    def test_missing_summary_as_of_date(self):
        self.write_workbook()
        with pd.ExcelFile(self.workbook) as xls:
            sheets = {n: pd.read_excel(xls, n, header=None if n != "PSGC" else 0) for n in xls.sheet_names}
        sheets["National Summary"].iloc[0, 0] = "NATIONAL SUMMARY"
        with pd.ExcelWriter(self.workbook, engine="openpyxl") as writer:
            for name, sheet in sheets.items():
                sheet.to_excel(writer, sheet_name=name, index=False, header=(name == "PSGC"))
        self.assert_source_error("'As of <date>' line missing")

    def _with_population(self, values, note_values=None):
        self.write_workbook()
        with pd.ExcelFile(self.workbook) as xls:
            sheets = {n: pd.read_excel(xls, n, header=None if n != "PSGC" else 0) for n in xls.sheet_names}
        psgc = sheets["PSGC"]
        psgc["2024 Population"] = values
        if note_values is not None:
            psgc["Unnamed: 6"] = note_values
        with pd.ExcelWriter(self.workbook, engine="openpyxl") as writer:
            for name, sheet in sheets.items():
                sheet.to_excel(writer, sheet_name=name, index=False, header=(name == "PSGC"))

    def test_negative_population(self):
        self._with_population([10, 5, 3, -1])
        self.assert_source_error("negative")

    def test_garbled_population(self):
        self._with_population([10, 5, 3, "1,0,0"])
        self.assert_source_error("non-integer")

    def test_unexpected_population_qualifier(self):
        self._with_population([10, 5, 3, 1], [None, "Shifted data", None, None])
        self.assert_source_error("column after population")

    def test_undeclared_attached_name_footnote(self):
        self.rows[-1][1] = "Foob/"
        self.write_workbook()
        self.assert_source_error("undeclared footnote marker")

    def test_blank_level_on_non_province_shaped_code(self):
        self.rows[-1][3] = None
        self.write_workbook(counts=(1, 0, 1, 0))
        self.assert_source_error("blank Geographic Level on a non province-shaped code")

    def test_barangay_cannot_nest_directly_under_province(self):
        del self.rows[2]
        self.write_workbook(counts=(1, 0, 0, 1))
        self.assert_source_error(r"0102801001.*\(Bgy\) under 0102800000 \(Prov\)")

    def test_declared_name_footnote_is_stripped_and_attached(self):
        self.rows[-1][1] = "Barangaya/"
        note = "Text for the published name footnote."
        self.rows.append(["a/", note, None, None, None])
        self.write_workbook()
        barangay = load_publication(self.workbook).by_code["0102801001"]
        self.assertEqual(barangay.name, "Barangay")
        self.assertEqual(barangay.notes, [note])


class TestFSHHelpers(unittest.TestCase):
    def test_fsh_string_escapes_backslashes_and_double_quotes(self):
        self.assertEqual(fsh_string(r'Say "A\B"'), r'Say \"A\\B\"')

    def test_extract_fsh_codes_from_versioned_reference_and_definition(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "psgc.fsh"
            for line in ["* $PSGC|3Q-2026#0102801000", "* #0102801000"]:
                with self.subTest(line=line):
                    path.write_text(line + "\n", encoding="utf-8")
                    self.assertEqual(extract_fsh_codes(path), {"0102801000"})




class TestEmittedResourceChecks(unittest.TestCase):
    def test_validator_rejects_wrong_value_type_and_missing_parent(self):
        from psgc_fhir_converter import validate_against_fhir_terminology_server_requirements as check
        base = {
            "url": "https://psa.gov.ph/classification/psgc", "version": "x", "hierarchyMeaning": "part-of",
            "property": [{"code": "parent", "type": "code"}, {"code": "population", "type": "integer"}],
            "concept": [{"code": "0100000000", "display": "R", "concept": [
                {"code": "0102800000", "display": "P",
                 "property": [{"code": "parent", "valueCode": "0100000000"}]}]}],
        }
        self.assertTrue(check(base))
        wrong_type = json.loads(json.dumps(base))
        wrong_type["concept"][0]["concept"][0]["property"].append({"code": "population", "valueString": "5"})
        self.assertFalse(check(wrong_type))
        no_parent = json.loads(json.dumps(base))
        no_parent["concept"][0]["concept"][0]["property"] = []
        self.assertFalse(check(no_parent))


@unittest.skipUnless(REAL_WORKBOOK.is_file(), f"{WORKBOOK_NAME} is missing")
class TestUploadRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pub = load_publication(REAL_WORKBOOK)
        cls.release = Release(build_codesystem(pub), [emit_value_set(v, pub) for v in VALUE_SET_DEFS])

    def fresh(self):
        return Release(json.loads(json.dumps(self.release.codesystem)),
                       json.loads(json.dumps(self.release.valuesets)))

    def test_generated_release_is_valid(self):
        with redirect_stdout(io.StringIO()):
            validate_release(self.fresh())

    def test_release_rejects_rewritten_canonical_and_mismatched_versions(self):
        bad = self.fresh()
        bad.codesystem["url"] = "https://test.upmsilab.org/classification/psgc-test"
        bad.valuesets[0]["version"] = "2Q-2026"
        bad.valuesets[1]["compose"]["include"][0]["version"] = "2Q-2026"
        with redirect_stdout(io.StringIO()), self.assertRaises(ReleaseError) as ctx:
            validate_release(bad)
        msg = str(ctx.exception)
        self.assertIn("CodeSystem.url", msg)
        self.assertIn("version '2Q-2026' != CodeSystem 3Q-2026", msg)
        self.assertIn("compose system", msg)

    def test_release_requires_single_root(self):
        bad = self.fresh()
        bad.codesystem["concept"] = bad.codesystem["concept"][0]["concept"]
        with redirect_stdout(io.StringIO()), self.assertRaises(ReleaseError):
            validate_release(bad)

    def test_staging_changes_only_the_id(self):
        for res in self.release.resources():
            staged = for_target(res, "staging")
            self.assertEqual(staged["id"], "test-" + res["id"])
            self.assertEqual({k: v for k, v in staged.items() if k != "id"},
                             {k: v for k, v in res.items() if k != "id"})
            self.assertIs(for_target(res, "production"), res)

    def test_version_ordering(self):
        self.assertLess(version_key("4Q-2025"), version_key("1Q-2026"))
        self.assertLess(version_key("2Q-2026"), version_key("3Q-2026"))
        with self.assertRaises(ReleaseError):
            version_key("2026-Q3")

    def test_preflight_refuses_duplicate_canonical_and_downgrade(self):
        class FakeClient:
            def __init__(self, held):
                self.held = held   # (type, url, version) -> [ids]

            def search_ids(self, rtype, url, version=None):
                return [(i, v) for (t, u, v), ids in self.held.items() for i in ids
                        if t == rtype and u == url and (version is None or v == version)]

        rel = self.release
        cs_url = rel.codesystem["url"]
        clash = FakeClient({("CodeSystem", cs_url, "3Q-2026"): ["test-PSGC"]})
        with self.assertRaises(PreflightError) as ctx:
            psgc_upload.preflight(clash, rel, "production", allow_downgrade=False)
        self.assertIn("CodeSystem/test-PSGC", str(ctx.exception))
        psgc_upload.preflight(FakeClient({("CodeSystem", cs_url, "3Q-2026"): ["PSGC"]}),
                              rel, "production", allow_downgrade=False)
        newer = FakeClient({("CodeSystem", cs_url, "4Q-2026"): ["PSGC"]})
        with self.assertRaises(PreflightError):
            psgc_upload.preflight(newer, rel, "production", allow_downgrade=False)
        psgc_upload.preflight(newer, rel, "production", allow_downgrade=True)
        psgc_upload.preflight(newer, rel, "staging", allow_downgrade=False)


    def test_release_rejects_wrong_id_missing_exclude_and_foreign_expansion_code(self):
        bad = self.fresh()
        bad.codesystem["id"] = "other"
        bad.codesystem["content"] = "fragment"
        bad.codesystem["valueSet"] = "https://fhir.doh.gov.ph/phcore/ValueSet/psgc|3Q-2026"
        vs = {v["id"]: v for v in bad.valuesets}
        del vs["psgc"]["compose"]["exclude"]
        vs["regions"]["expansion"]["contains"][0]["code"] = "9999999999"
        with redirect_stdout(io.StringIO()), self.assertRaises(ReleaseError) as ctx:
            validate_release(bad)
        msg = str(ctx.exception)
        for part in ("CodeSystem.id", "CodeSystem.content", "CodeSystem.valueSet must be absent",
                     "psgc: compose must exclude exactly the root", "not in the CodeSystem"):
            self.assertIn(part, msg)


class FakeResponse:
    def __init__(self, status, body=None):
        self.status_code, self._body = status, body or {}
        self.ok = 200 <= status < 300
        self.text = json.dumps(self._body)

    def json(self):
        return self._body

    def raise_for_status(self):
        if not self.ok:
            raise AssertionError(self.status_code)


class TestFhirClientSafety(unittest.TestCase):
    def test_token_never_sent_over_plain_http_or_with_url_credentials(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"FHIR_SERVER_API_KEY": "secret"}):
            with self.assertRaises(ReleaseError):
                psgc_upload.FhirClient("http://tx.example.org/fhir")
            psgc_upload.FhirClient("http://localhost:8080/fhir")
        with self.assertRaises(ReleaseError):
            psgc_upload.FhirClient("https://user:pw@tx.example.org/fhir")

    def test_search_follows_pages_and_rechecks_identity(self):
        client = psgc_upload.FhirClient("https://tx.example.org/fhir")
        url = "https://psa.gov.ph/classification/psgc"
        page1 = {"entry": [{"resource": {"resourceType": "CodeSystem", "id": "PSGC", "url": url, "version": "3Q-2026"}},
                           {"resource": {"resourceType": "CodeSystem", "id": "x", "url": "https://other", "version": "3Q-2026"}}],
                 "link": [{"relation": "next", "url": "https://tx.example.org/fhir?page=2"}]}
        page2 = {"entry": [{"resource": {"resourceType": "CodeSystem", "id": "test-PSGC", "url": url, "version": "3Q-2026"}},
                           {"resource": {"resourceType": "CodeSystem", "id": "old", "url": url, "version": "2Q-2026"}}]}
        client.session.get = lambda *a, **k: FakeResponse(200, page2 if "page=2" in a[0] else page1)
        self.assertEqual(client.search_ids("CodeSystem", url, "3Q-2026"),
                         [("PSGC", "3Q-2026"), ("test-PSGC", "3Q-2026")])

    def test_undo_stops_before_codesystem_when_a_valueset_delete_fails(self):
        from unittest import mock
        deleted = []

        def fake_get(self, path, **params):
            rtype, rid = path.split("/")
            base = rid[len("test-"):]
            url = (PSGC_URL if rtype == "CodeSystem" else f"https://fhir.doh.gov.ph/phcore/ValueSet/{base}")
            return FakeResponse(200, {"id": rid, "url": url, "version": "3Q-2026"})

        def fake_delete(self, path):
            deleted.append(path)
            return FakeResponse(500 if path == "ValueSet/test-cities" else 204)

        args = psgc_upload.argparse.Namespace(target="staging", server_url="https://tx.example.org/fhir",
                                              dry_run=False, yes=True, version="3Q-2026")
        with mock.patch.object(psgc_upload.FhirClient, "get", fake_get), \
             mock.patch.object(psgc_upload.FhirClient, "delete", fake_delete), \
             self.assertLogs("psgc_upload", "ERROR"):
            self.assertEqual(psgc_upload.cmd_undo(args), 1)
        self.assertNotIn("CodeSystem/test-PSGC", deleted)

    def test_undo_refuses_foreign_canonical(self):
        from unittest import mock
        args = psgc_upload.argparse.Namespace(target="production", server_url="https://tx.example.org/fhir",
                                              dry_run=False, yes=True, version=None)
        foreign = lambda self, path, **p: FakeResponse(200, {"id": path.split("/")[1], "url": "https://someone.else/cs"})
        with mock.patch.object(psgc_upload.FhirClient, "get", foreign), \
             mock.patch.object(psgc_upload.FhirClient, "delete", side_effect=AssertionError("deleted")), \
             self.assertLogs("psgc_upload", "ERROR"):
            self.assertEqual(psgc_upload.cmd_undo(args), 2)


if __name__ == "__main__":
    unittest.main()
