"""Read-only Notes preflight for the Portfolio v2 Compiler handoff."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
from pathlib import Path

import yaml
from claim_evidence import (
    COMMIT,
    DIGEST,
    RECORD,
    SLUG,
    _check_supersession,
    _matches,
    _unique_object,
)

ROOT = Path(__file__).resolve().parents[1]
COMPILER = "pH34r-pH/experiment-compiler"
PROJECT = {"name": "Experiment Compiler", "repository": "https://github.com/" + COMPILER}
ARTICLE = re.compile(r"articles/([a-z0-9-]+)\.md")
REFERENCE = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
PROFILES = {"compiled-experiment-v1", "compiled-experiment-lifecycle-v1"}


def _require(value, message):
    if not value:
        raise ValueError(message)


def _finite(value):
    number = float(value)
    _require(math.isfinite(number), "Non-finite publication input")
    return number


def _json(raw):
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_finite, parse_float=_finite)
    _require(isinstance(data, dict), "Expected a JSON object")
    return data


def _read(path, limit):
    _require(path.is_file() and not path.is_symlink(), f"Expected a regular publication input: {path.name}")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    _require(len(raw) <= limit, f"Publication input exceeds its read budget: {path.name}")
    return raw


def _version(value, version):
    return type(value.get("schemaVersion")) is int and value["schemaVersion"] == version


def _git(root, *args):
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(root), *args],
                            env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
                            capture_output=True, timeout=30, check=False)
    _require(result.returncode == 0, "Exact Notes objects are unavailable locally")
    return result.stdout


class _Frontmatter(yaml.SafeLoader):
    """Use a safe YAML loader, refusing ambiguous article identities."""

    def construct_mapping(self, node, deep=False):
        values = {}
        for key, value in node.value:
            name = self.construct_object(key, deep=deep)
            _require(isinstance(name, str) and name not in values, "Invalid or duplicate article frontmatter key")
            values[name] = self.construct_object(value, deep=deep)
        return values


def _validate_package(expected, path):
    _require(isinstance(expected, dict) and set(expected) == {"sha256", "profile", "source"}
             and _matches(DIGEST, expected["sha256"])
             and isinstance(expected["profile"], str) and expected["profile"] in PROFILES,
             f"Expected a complete package identity in {path}")
    source = expected["source"]
    _require(isinstance(source, dict) and set(source) == {"repository", "commit"}
             and _matches(re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"), source["repository"])
             and _matches(COMMIT, source["commit"]), f"Expected a pinned experiment source in {path}")


def _reference(raw, path):
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", raw.decode("utf-8"), re.DOTALL)
    _require(match, f"Missing article frontmatter in {path}")
    fields = yaml.load(match[1], Loader=_Frontmatter)
    _require(isinstance(fields, dict), f"Malformed frontmatter in {path}")
    if "compiled_experiment" not in fields:
        return None
    ref = fields["compiled_experiment"]
    _require(isinstance(ref, dict) and set(ref) == {"ref", "expected"} and isinstance(ref["ref"], str)
             and REFERENCE.fullmatch(ref["ref"]) and "latest" not in ref["ref"].split("-"),
             f"Expected one exact compiled_experiment reference in {path}")
    _validate_package(ref["expected"], path)
    return ref


def _claims(raw, articles):
    doc = _json(raw)
    _require(doc.get("schema") == "research-notes-claim-evidence/v1" and isinstance(doc.get("claims"), list),
             "Unsupported claim evidence")
    claims = {row["id"]: row for row in doc["claims"]}
    _require(len(claims) == len(doc["claims"]) and all(_matches(SLUG, key) for key in claims),
             "Invalid or duplicate claim identity")
    _check_supersession(claims)
    for row in claims.values():
        evidence = row["evidence"]
        if evidence["kind"] != "compiled-experiment":
            continue
        article = articles.get(row["passage"]["path"])
        _require(article and evidence["repository"] == COMPILER and _matches(COMMIT, evidence["revision"])
                 and _matches(SLUG, row["status"])
                 and evidence["finalizationId"] == article["ref"]
                 and evidence["finalizationSha256"] == article["expected"]["sha256"],
                 "Claim evidence differs from the article's exact finalization")
        article["claims"].append({"id": row["id"], "status": row["status"],
                                  "evidenceRevision": evidence["revision"], "supersedes": row["supersedes"]})
    _require(all(article["claims"] for article in articles.values()),
             "A referenced article has no matching compiled-experiment claim in the ledger")


def source_references(root: Path, revision: str, *, allow_legacy_no_ledger=False) -> dict:
    """Read committed articles and their evidence ledger, never working-tree overrides."""
    _require(COMMIT.fullmatch(revision), "Expected an exact Notes commit")
    _require(_git(root, "cat-file", "-t", revision).strip() == b"commit", "Expected a Notes commit object")
    listing = _git(root, "ls-tree", "-rz", revision, "--", "articles", RECORD)
    articles = {}
    claims = None
    for item in listing.rstrip(b"\0").split(b"\0"):
        header, _, path = item.decode("utf-8").partition("\t")
        if not path.endswith(".md") and path != RECORD:
            continue
        mode, kind, oid = header.split()
        _require(mode in {"100644", "100755"} and kind == "blob", "Indirect Notes article or evidence ledger")
        raw = _git(root, "cat-file", "blob", oid)
        if path == RECORD:
            claims = raw
            continue
        match = ARTICLE.fullmatch(path)
        _require(match and SLUG.fullmatch(match[1]), f"Noncanonical article name: {path}")
        ref = _reference(raw, path)
        if ref is not None:
            articles[path] = {**ref, "articleSha256": hashlib.sha256(raw).hexdigest(),
                              "url": f"https://tyharbin.com/articles/{match[1]}/", "claims": []}
    _require(articles, "No article references found for this Compiler handoff")
    _require(claims is not None or allow_legacy_no_ledger, "Missing claim ledger on Notes candidate")
    if claims is not None:
        _claims(claims, articles)
    return {"schemaVersion": 1, "scope": "source-references-only", "researchNotes": revision,
            "claimLedger": "absent" if claims is None else hashlib.sha256(claims).hexdigest(),
            "articles": articles}


def _projection(locks, path, revision):
    sources = _json(_read(locks / "public-sources.lock.json", 16_384))
    _require(_version(sources, 1) and set(sources) == {"schemaVersion", "researchNotes", "theoremLibrary"}
             and sources["researchNotes"] == revision and COMMIT.fullmatch(sources["theoremLibrary"]),
             "Notes commit or source lock differs from the publication candidate")
    pin = _json(_read(locks / "compiler-projection.lock.json", 16_384))
    _require(_version(pin, 1) and set(pin) == {"schemaVersion", "repository", "commit", "projectionSha256"}
             and pin["repository"] == COMPILER and COMMIT.fullmatch(pin["commit"]), "Invalid Compiler projection lock")
    raw = _read(path, 8 * 1024 * 1024)
    digest = hashlib.sha256(raw).hexdigest()
    _require(pin["projectionSha256"] == digest, "Projection bytes differ from the pinned SHA-256")
    doc = _json(raw)
    _require(_version(doc, 2) and doc.get("project") == PROJECT and isinstance(doc.get("experiments"), list),
             "Invalid Compiler public projection authority")
    records = {}
    for entry in doc["experiments"]:
        identifier = entry["id"]
        _require(isinstance(identifier, str) and identifier not in records, "Invalid or ambiguous experiment ID")
        records[identifier] = entry
    return sources, {"schemaVersion": 2, "repository": COMPILER, "commit": pin["commit"], "sha256": digest}, records


def _check_bundle(bundle, sources, projection):
    doc = _json(_read(bundle / "publication.json", 8 * 1024 * 1024))
    _require(_version(doc, 2) and doc.get("compilerProjection") == projection
             and _version(doc["compilerProjection"], 2), "Bundle Compiler receipt differs")
    for key, name in (("researchNotes", "research-notes"), ("theoremLibrary", "theorem-library")):
        _require(doc["sources"][key] == {"repository": "pH34r-pH/" + name, "commit": sources[key]},
                 f"Bundle {key} identity differs from candidate lock")


def _resolve(article, record, revision):
    identifier = article["ref"]
    expected = article["expected"]
    package = record.get("package")
    _require(record.get("detailUrl") == f"/experiments/{identifier}/" and isinstance(package, dict)
             and type(package.get("size")) is int and package["size"] > 0
             and package.get("sha256") == expected["sha256"] and record.get("profile") == expected["profile"]
             and record.get("source") == expected["source"], f"Compiler identity differs for {identifier}")
    links = record.get("backlinks")
    _require(isinstance(links, list), "Missing reciprocal Compiler links")
    for link in links:
        _require(isinstance(link, dict) and set(link) == {"url", "title", "sourceCommit"}
                 and isinstance(link["title"], str) and link["title"].strip()
                 and re.fullmatch(r"https://tyharbin\.com/articles/[a-z0-9-]+/", link["url"])
                 and COMMIT.fullmatch(link["sourceCommit"]), "Invalid Compiler backlink")
    _require(sum(link["url"] == article["url"] and link["sourceCommit"] == revision for link in links) == 1,
             f"Missing or ambiguous exact Compiler backlink for {identifier} at Notes {revision}")


def check_candidate(root, revision, locks, *, projection=None, bundle=None, allow_legacy_no_ledger=False):
    _require((projection is None) != (bundle is None), "Supply one projection or one Portfolio bundle")
    source = source_references(root, revision, allow_legacy_no_ledger=allow_legacy_no_ledger)
    path = bundle / "publication/compiler-projection.json" if bundle else projection
    sources, receipt, records = _projection(locks, path, revision)
    if bundle:
        _check_bundle(bundle, sources, receipt)
    for article in source["articles"].values():
        _require(article["ref"] in records, "Referenced finalization is missing from Compiler")
        _resolve(article, records[article["ref"]], revision)
    return {**source, "scope": "offline-candidate-relationships", "theoremLibrary": sources["theoremLibrary"],
            "compilerProjection": receipt, "bundleChecked": bundle is not None,
            "scientificAcceptance": "outside-this-check", "publication": "outside-this-check"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--notes-revision", required=True)
    parser.add_argument("--locks", type=Path, help="directory holding the Portfolio source and projection locks")
    parser.add_argument("--allow-legacy-no-ledger", action="store_true", help="inspect a release predating claim evidence")
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--projection", type=Path)
    inputs.add_argument("--bundle", type=Path)
    inputs.add_argument("--source-only", action="store_true")
    args = parser.parse_args()
    if args.source_only != (args.locks is None):
        parser.error("--locks is required for a candidate and unavailable for a source-only check")
    try:
        if args.source_only:
            report = source_references(args.root, args.notes_revision, allow_legacy_no_ledger=args.allow_legacy_no_ledger)
        else:
            report = check_candidate(args.root, args.notes_revision, args.locks, projection=args.projection,
                                     bundle=args.bundle, allow_legacy_no_ledger=args.allow_legacy_no_ledger)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, yaml.YAMLError,
            subprocess.SubprocessError) as exc:
        parser.exit(1, f"Compiler candidate check failed: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
