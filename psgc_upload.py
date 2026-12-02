#!/usr/bin/env python3
"""
Upload (or remove) one PSGC release on a FHIR terminology server.

A release is a directory such as dist/3Q-2026/ holding CodeSystem-PSGC.json and
the five ValueSet-*.json files. Resources are uploaded exactly as generated:
canonical URLs, versions, titles and content are never rewritten.

Targets
  production  ids as generated (CodeSystem/PSGC, ValueSet/regions, ...)
  staging     same resources under ids prefixed "test-" (CodeSystem/test-PSGC, ...)
              for a look on the server before production. The canonical URL and
              version stay the same, so remove staging before the production
              upload of the same version (the preflight refuses otherwise).

Safety
  * Every file is validated offline before any network call.
  * Preflight (read-only) refuses when another resource already holds the same
    canonical url|version (terminology servers then fail with multiple matches)
    and, for production, when the server already has a newer PSGC version.
  * Production writes ask for confirmation unless --yes.
  * After upload the server is checked: CodeSystem version/count, $lookup of the
    root concept, and $expand totals of every ValueSet resolved by url|version.

Usage
  python3 psgc_upload.py upload --release dist/3Q-2026 --target staging
  python3 psgc_upload.py upload --release dist/3Q-2026 --target production --dry-run
  python3 psgc_upload.py undo   --target staging --version 3Q-2026

Authentication: optional bearer token from FHIR_SERVER_API_KEY.
Exit codes: 0 ok, 1 server/upload failure, 2 invalid release or refused preflight.
"""

from __future__ import annotations

import argparse
import glob
import json
import logging
import os
import re
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from urllib.parse import urljoin, urlsplit

from psgc_fhir_converter import (
    CODESYSTEM_ID,
    CODESYSTEM_URL,
    ROOT_DISPLAY,
    validate_against_fhir_terminology_server_requirements,
    validate_fhir_codesystem_structure,
)
from psgc_source import ROOT_CODE
from psgc_valueset_emitter import VALUE_SET_DEFS, VALUESET_BASE

DEFAULT_SERVER = "https://tx.fhirlab.net/fhir"
STAGING_PREFIX = "test-"
# The complete CodeSystem is ~25 MB; the server can take minutes to index it.
REQUEST_TIMEOUT = 300
FHIR_JSON = "application/fhir+json"

log = logging.getLogger("psgc_upload")


class ReleaseError(Exception):
    """The release files are not fit to upload."""


class PreflightError(Exception):
    """The server state makes the upload unsafe."""


# --------------------------------------------------------------------------
# Release loading + offline validation
# --------------------------------------------------------------------------

@dataclass
class Release:
    codesystem: Dict[str, Any]
    valuesets: List[Dict[str, Any]]

    @property
    def version(self) -> str:
        return self.codesystem["version"]

    def resources(self) -> List[Dict[str, Any]]:
        # CodeSystem first: the ValueSets are defined against it.
        return [self.codesystem] + self.valuesets


def _reject_constant(name: str):
    raise ValueError(f"non-JSON number {name}")


def load_json(path: str) -> Dict[str, Any]:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f, parse_constant=_reject_constant)
    except (OSError, ValueError) as e:
        raise ReleaseError(f"{path}: {e}") from e


def version_key(version: str) -> Tuple[int, int]:
    m = re.fullmatch(r"([1-4])Q-(\d{4})", version or "")
    if not m:
        raise ReleaseError(f"version {version!r} is not <n>Q-<yyyy>")
    return int(m.group(2)), int(m.group(1))


def expected_expansion_total(vs: Dict[str, Any], cs: Dict[str, Any]) -> int:
    """Codes the server must return for this ValueSet."""
    if "expansion" in vs:
        return vs["expansion"]["total"]
    # all-codes ValueSet: every concept except the excluded grouping root
    excluded = sum(len(x.get("concept", [])) for x in vs["compose"].get("exclude", []))
    return cs["count"] - excluded


def validate_release(rel: Release) -> None:
    cs = rel.codesystem
    errors: List[str] = []
    if cs.get("resourceType") != "CodeSystem":
        raise ReleaseError("CodeSystem-PSGC.json is not a CodeSystem")
    if cs.get("url") != CODESYSTEM_URL:
        errors.append(f"CodeSystem.url {cs.get('url')!r} != {CODESYSTEM_URL}")
    version_key(cs.get("version"))
    if not (validate_fhir_codesystem_structure(cs) and validate_against_fhir_terminology_server_requirements(cs)):
        errors.append("CodeSystem failed structural/terminology validation (see messages above)")
    if cs.get("id") != CODESYSTEM_ID:
        errors.append(f"CodeSystem.id {cs.get('id')!r} != {CODESYSTEM_ID}")
    if cs.get("content") != "complete":
        errors.append(f"CodeSystem.content {cs.get('content')!r} != 'complete'")
    if "valueSet" in cs:
        errors.append("CodeSystem.valueSet must be absent (the all-codes ValueSet excludes the root)")
    codes = set(_all_codes(cs.get("concept", [])))
    if cs.get("count") != len(codes):
        errors.append(f"CodeSystem.count {cs.get('count')!r} != {len(codes)} concepts")
    tops = cs.get("concept", [])
    if len(tops) != 1 or tops[0].get("code") != ROOT_CODE or tops[0].get("display") != ROOT_DISPLAY:
        errors.append(f"CodeSystem must have the single root {ROOT_CODE} {ROOT_DISPLAY!r} as its top concept")
    elif {"code": "notSelectable", "valueBoolean": True} not in tops[0].get("property", []):
        errors.append(f"root {ROOT_CODE} must carry notSelectable = true")

    ids = sorted(vs.get("id") for vs in rel.valuesets)
    if ids != sorted(VALUE_SET_DEFS):
        errors.append(f"ValueSet ids {ids} != expected {sorted(VALUE_SET_DEFS)}")
    for vs in rel.valuesets:
        vid = vs.get("id")
        if vs.get("resourceType") != "ValueSet":
            errors.append(f"{vid}: not a ValueSet")
            continue
        if vs.get("url") != VALUESET_BASE + str(vid):
            errors.append(f"{vid}: url {vs.get('url')!r} != {VALUESET_BASE}{vid}")
        if vs.get("version") != rel.version:
            errors.append(f"{vid}: version {vs.get('version')!r} != CodeSystem {rel.version}")
        parts = vs.get("compose", {}).get("include", []) + vs.get("compose", {}).get("exclude", [])
        if not vs.get("compose", {}).get("include"):
            errors.append(f"{vid}: compose.include is empty")
        for part in parts:
            if part.get("system") != CODESYSTEM_URL or part.get("version") != rel.version:
                errors.append(f"{vid}: compose system {part.get('system')}|{part.get('version')} "
                              f"!= {CODESYSTEM_URL}|{rel.version}")
        excluded = [c.get("code") for x in vs.get("compose", {}).get("exclude", []) for c in x.get("concept", [])]
        if VALUE_SET_DEFS.get(vid, {}).get("levels", ()) is None and excluded != [ROOT_CODE]:
            errors.append(f"{vid}: compose must exclude exactly the root {ROOT_CODE}, found {excluded}")
        exp = vs.get("expansion")
        if exp is not None:
            unknown = {c.get("code") for c in exp.get("contains", [])} - codes
            if unknown:
                errors.append(f"{vid}: expansion has {len(unknown)} code(s) not in the CodeSystem, e.g. {sorted(unknown)[:3]}")
            if exp.get("total") != len(exp.get("contains", [])):
                errors.append(f"{vid}: expansion.total {exp.get('total')} != {len(exp.get('contains', []))} contains")
            if any(c.get("system") != CODESYSTEM_URL for c in exp.get("contains", [])):
                errors.append(f"{vid}: expansion contains a code from another system")
            if any(c.get("code") == ROOT_CODE for c in exp.get("contains", [])):
                errors.append(f"{vid}: expansion contains the grouping root {ROOT_CODE}")
    if errors:
        raise ReleaseError("release validation failed:\n  " + "\n  ".join(errors))


def _all_codes(concepts):
    for c in concepts:
        yield c.get("code")
        yield from _all_codes(c.get("concept", []))


def load_release(directory: str) -> Release:
    cs_path = os.path.join(directory, "CodeSystem-PSGC.json")
    if not os.path.isfile(cs_path):
        raise ReleaseError(f"{cs_path} not found")
    vs_paths = sorted(glob.glob(os.path.join(directory, "ValueSet-*.json")))
    rel = Release(load_json(cs_path), [load_json(p) for p in vs_paths])
    validate_release(rel)
    return rel


def for_target(resource: Dict[str, Any], target: str) -> Dict[str, Any]:
    """Only the resource id differs between targets; content is never rewritten."""
    if target == "production":
        return resource
    return {**resource, "id": STAGING_PREFIX + resource["id"]}


# --------------------------------------------------------------------------
# Server access
# --------------------------------------------------------------------------

class FhirClient:
    def __init__(self, base: str):
        parts = urlsplit(base)
        if parts.scheme not in ("https", "http") or not parts.hostname:
            raise ReleaseError(f"server URL {base!r} is not an http(s) URL")
        if parts.username or parts.password:
            raise ReleaseError("server URL must not embed credentials; use FHIR_SERVER_API_KEY")
        token = os.getenv("FHIR_SERVER_API_KEY")
        if token and parts.scheme != "https" and parts.hostname not in ("localhost", "127.0.0.1"):
            raise ReleaseError("refusing to send FHIR_SERVER_API_KEY over plain http")
        self.base = base.rstrip("/")
        self.session = requests.Session()
        retry = Retry(total=3, backoff_factor=2, status_forcelist=(502, 503, 504),
                      allowed_methods=frozenset({"GET", "PUT", "DELETE"}))
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.session.mount("http://", HTTPAdapter(max_retries=retry))
        self.session.headers.update({"Accept": FHIR_JSON})
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"

    def _url(self, path: str) -> str:
        return f"{self.base}/{path.lstrip('/')}"

    def get(self, path: str, **params) -> requests.Response:
        return self.session.get(self._url(path), params=params or None, timeout=REQUEST_TIMEOUT)

    def put(self, resource: Dict[str, Any]) -> requests.Response:
        path = f"{resource['resourceType']}/{resource['id']}"
        body = json.dumps(resource, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return self.session.put(self._url(path), data=body, timeout=REQUEST_TIMEOUT,
                                headers={"Content-Type": f"{FHIR_JSON}; charset=utf-8"})

    def delete(self, path: str) -> requests.Response:
        return self.session.delete(self._url(path), timeout=REQUEST_TIMEOUT)

    def search_ids(self, rtype: str, url: str, version: Optional[str] = None) -> List[Tuple[str, str]]:
        """(id, version) of every rtype with this canonical (and version), all pages.

        Results are re-checked client-side, so a server that ignores a search
        parameter can neither hide a conflict nor invent one.
        """
        params = {"url": url, "_elements": "id,url,version", "_count": "100"}
        if version:
            params["version"] = version
        r = self.get(rtype, **params)
        out: List[Tuple[str, str]] = []
        for _ in range(100):   # page limit
            r.raise_for_status()
            bundle = r.json()
            for e in bundle.get("entry", []):
                res = e.get("resource", {})
                if (res.get("resourceType") == rtype and res.get("url") == url
                        and (version is None or res.get("version") == version)):
                    out.append((res["id"], res.get("version")))
            nxt = next((l["url"] for l in bundle.get("link", []) if l.get("relation") == "next"), None)
            if not nxt:
                return out
            nxt = urljoin(self.base + "/", nxt)
            if urlsplit(nxt).netloc != urlsplit(self.base).netloc:
                raise PreflightError(f"search paging left the server: {nxt}")
            r = self.session.get(nxt, timeout=REQUEST_TIMEOUT)
        raise PreflightError(f"{rtype} search for {url} has more than 100 pages")


def _brief(r: requests.Response) -> str:
    try:
        issues = r.json().get("issue", [])
        text = "; ".join(i.get("diagnostics") or i.get("details", {}).get("text", "") for i in issues)
    except ValueError:
        text = r.text
    return f"HTTP {r.status_code}: {text[:300]}"


# --------------------------------------------------------------------------
# Upload
# --------------------------------------------------------------------------

def preflight(client: FhirClient, rel: Release, target: str, allow_downgrade: bool) -> None:
    problems: List[str] = []
    for res in rel.resources():
        mine = for_target(res, target)["id"]
        rtype = res["resourceType"]
        others = [i for i, _ in client.search_ids(rtype, res["url"], res["version"]) if i != mine]
        if others:
            other_target = "staging" if target == "production" else "production"
            problems.append(f"{rtype} {res['url']}|{res['version']} already exists as "
                            f"{', '.join(f'{rtype}/{o}' for o in others)}; a second copy breaks url|version "
                            f"resolution. Remove it first (e.g. psgc_upload.py undo --target {other_target}).")
    if target == "production":
        newer = [v for _, v in client.search_ids("CodeSystem", CODESYSTEM_URL)
                 if v and re.fullmatch(r"[1-4]Q-\d{4}", v) and version_key(v) > version_key(rel.version)]
        if newer and not allow_downgrade:
            problems.append(f"server already has newer PSGC version(s) {sorted(set(newer))}; "
                            f"use --allow-downgrade to upload {rel.version} anyway")
    if problems:
        raise PreflightError("preflight refused:\n  " + "\n  ".join(problems))


def verify(client: FhirClient, rel: Release, target: str) -> List[str]:
    failures: List[str] = []
    cs_id = for_target(rel.codesystem, target)["id"]
    r = client.get(f"CodeSystem/{cs_id}", _summary="true")
    if not r.ok:
        return [f"read CodeSystem/{cs_id}: {_brief(r)}"]
    got = r.json()
    if got.get("version") != rel.version or got.get("count") != rel.codesystem["count"]:
        failures.append(f"CodeSystem/{cs_id}: server has version {got.get('version')} count {got.get('count')}, "
                        f"expected {rel.version} count {rel.codesystem['count']}")
    r = client.get("CodeSystem/$lookup", system=CODESYSTEM_URL, version=rel.version, code=ROOT_CODE)
    if not r.ok:
        failures.append(f"$lookup {ROOT_CODE}: {_brief(r)}")
    else:
        display = next((p.get("valueString") for p in r.json().get("parameter", []) if p["name"] == "display"), None)
        if display != ROOT_DISPLAY:
            failures.append(f"$lookup {ROOT_CODE}: display {display!r} != {ROOT_DISPLAY!r}")
    for vs in rel.valuesets:
        want = expected_expansion_total(vs, rel.codesystem)
        r = client.get("ValueSet/$expand", url=vs["url"], valueSetVersion=vs["version"], count="1")
        total = r.json().get("expansion", {}).get("total") if r.ok else None
        if total != want:
            failures.append(f"$expand {vs['url']}|{vs['version']}: total {total} expected {want}"
                            + ("" if r.ok else f" ({_brief(r)})"))
        else:
            log.info("  verified %s|%s: %d codes", vs["url"], vs["version"], total)
    return failures


def _landed(client: FhirClient, body: Dict[str, Any]) -> bool:
    try:
        r = client.get(f"{body['resourceType']}/{body['id']}", _elements="id,url,version")
        got = r.json() if r.ok else {}
    except (requests.RequestException, ValueError):
        return False
    return got.get("url") == body["url"] and got.get("version") == body["version"]


def confirm(prompt: str) -> bool:
    try:
        return input(f"{prompt} Type 'yes' to continue: ").strip().lower() == "yes"
    except EOFError:
        return False


def cmd_upload(args) -> int:
    rel = load_release(args.release)
    client = FhirClient(args.server_url)
    plan = [f"{r['resourceType']}/{for_target(r, args.target)['id']} ({r['url']}|{r['version']})"
            for r in rel.resources()]
    log.info("Release %s valid; target %s on %s:\n  %s", rel.version, args.target, client.base, "\n  ".join(plan))
    preflight(client, rel, args.target, args.allow_downgrade)
    log.info("Preflight OK")
    if args.dry_run:
        log.info("Dry run: nothing written")
        return 0
    if args.target == "production" and not args.yes:
        if not confirm(f"Upload PSGC {rel.version} to PRODUCTION ids on {client.base}?"):
            log.info("Cancelled")
            return 1
    done: List[str] = []
    for res in rel.resources():
        body = for_target(res, args.target)
        path = f"{body['resourceType']}/{body['id']}"
        try:
            r = client.put(body)
            ok, status = r.ok, (r.status_code if r.ok else _brief(r))
        except requests.RequestException as e:
            # The server may have applied the PUT before the connection dropped
            # (the CodeSystem takes minutes to index): read back to decide.
            ok, status = _landed(client, body), f"no response ({e.__class__.__name__}), read-back"
        if not ok:
            log.error("PUT %s failed: %s", path, status)
            log.error("Stopped. Already updated: %s. PUT is idempotent: fix the cause and re-run the "
                      "same command to finish the release.", ", ".join(done) or "nothing")
            return 1
        done.append(path)
        log.info("PUT %s %s", path, status)
    failures = verify(client, rel, args.target)
    if failures:
        log.error("Server verification failed:\n  %s", "\n  ".join(failures))
        return 1
    log.info("Upload verified on server")
    return 0


def cmd_undo(args) -> int:
    ids = ["CodeSystem/PSGC"] + [f"ValueSet/{v}" for v in VALUE_SET_DEFS]
    if args.target == "staging":
        ids = [p.replace("/", "/" + STAGING_PREFIX, 1) for p in ids]
    client = FhirClient(args.server_url)
    expected_url = {"CodeSystem/PSGC": CODESYSTEM_URL,
                    **{f"ValueSet/{v}": VALUESET_BASE + v for v in VALUE_SET_DEFS}}
    present = []
    for path in ids:
        r = client.get(path, _elements="id,url,version")
        if r.status_code in (404, 410):
            continue
        if not r.ok:
            log.error("read %s: %s", path, _brief(r))
            return 1
        got = r.json()
        want = expected_url[path.replace("/" + STAGING_PREFIX, "/", 1)]
        if got.get("url") != want:
            log.error("%s holds %s, not %s: refusing to delete a resource this tool did not upload",
                      path, got.get("url"), want)
            return 2
        if args.version and got.get("version") != args.version:
            log.error("%s is version %s, not --version %s: nothing deleted", path, got.get("version"), args.version)
            return 2
        present.append(path)
        log.info("found %s (%s|%s)", path, got.get("url"), got.get("version"))
    if not present:
        log.info("Nothing to delete for target %s", args.target)
        return 0
    if args.dry_run:
        log.info("Dry run: would delete %d resources", len(present))
        return 0
    if not args.yes and not confirm(f"Delete these {len(present)} {args.target} resources from {client.base}?"):
        log.info("Cancelled")
        return 1
    # ValueSets first: they are defined against the CodeSystem. Any failure stops
    # before the CodeSystem is deleted, so no ValueSet is left without it.
    for path in sorted(present, key=lambda p: p.startswith("CodeSystem")):
        r = client.delete(path)
        if not (r.ok or r.status_code in (404, 410)):
            log.error("DELETE %s failed: %s. Stopped; re-run undo after fixing the cause.", path, _brief(r))
            return 1
        log.info("DELETE %s %s", path, r.status_code)
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("upload", "undo"):
        p = sub.add_parser(name)
        p.add_argument("--target", choices=("staging", "production"), required=True)
        p.add_argument("--server-url", default=DEFAULT_SERVER)
        p.add_argument("--dry-run", action="store_true", help="validate and run read-only checks; write nothing")
        p.add_argument("--yes", action="store_true", help="skip the confirmation prompt")
        p.add_argument("--verbose", "-v", action="store_true")
        if name == "upload":
            p.add_argument("--release", required=True, help="release directory, e.g. dist/3Q-2026")
            p.add_argument("--allow-downgrade", action="store_true",
                           help="production: upload even if the server has a newer PSGC version")
        else:
            p.add_argument("--version", help="only delete if every resource is this version, e.g. 3Q-2026")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    try:
        return cmd_upload(args) if args.command == "upload" else cmd_undo(args)
    except (ReleaseError, PreflightError) as e:
        log.error("%s", e)
        return 2
    except requests.RequestException as e:
        log.error("server request failed: %s", e)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
