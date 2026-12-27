"""Exercise candidate identities in disposable Git history, with no network access."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from check_compiler_candidate import (
    COMPILER,
    PROJECT,
    check_candidate,
    source_references,
)

ARTICLE = """---
title: "Retained result"
description: "Synthetic evidence"
date: 2026-10-01
compiled_experiment:
  ref: synthetic-final-a
  expected:
    sha256: {digest}
    profile: compiled-experiment-lifecycle-v1
    source:
      repository: example/study
      commit: {source}
---
# Retained result
"""
PACKAGE = "a" * 64
SOURCE = "b" * 40
URL = "https://tyharbin.com/articles/retained-result/"
SLUG = "articles/retained-result.md"


def write(path, data):
    raw = (json.dumps(data, sort_keys=True) + "\n").encode()
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


class CandidateTests(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), "-c", "user.name=Fixture",
                                        "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
                                        "-c", "core.autocrlf=false",
                                        *args], text=True).strip()

    def commit(self, message):
        self.git("add", "--", "articles", "reference")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-q")
        self.locks = self.root / "locks"
        self.bundle = self.root / "bundle"
        for directory in (self.locks, self.bundle / "publication", self.root / "articles", self.root / "reference"):
            directory.mkdir(parents=True)
        self.article = self.root / SLUG
        self.article.write_bytes(ARTICLE.format(digest=PACKAGE, source=SOURCE).encode())
        self.claim = {"id": "retained-result", "passage": {"path": SLUG}, "status": "mixed-inconclusive",
                      "evidence": {"kind": "compiled-experiment", "repository": COMPILER, "revision": "1" * 40,
                                   "finalizationId": "synthetic-final-a", "finalizationSha256": PACKAGE},
                      "supersedes": ["prior-claim"]}
        self.ledger = self.root / "reference/claim-evidence.json"
        self.prior = {"id": "prior-claim", "supersedes": [], "evidence": {"kind": "source-document"}}
        write(self.ledger, {"schema": "research-notes-claim-evidence/v1", "claims": [self.prior, self.claim]})
        self.notes = self.commit("Author a source revision")
        self.sources = {"schemaVersion": 1, "researchNotes": self.notes, "theoremLibrary": "c" * 40}
        self.lock = self.locks / "public-sources.lock.json"
        write(self.lock, self.sources)
        self.record = {"id": "synthetic-final-a", "detailUrl": "/experiments/synthetic-final-a/",
                       "package": {"sha256": PACKAGE, "size": 100}, "profile": "compiled-experiment-lifecycle-v1",
                       "source": {"repository": "example/study", "commit": SOURCE},
                       "backlinks": [{"url": URL, "sourceCommit": self.notes, "title": "Retained result"}]}
        self.catalog = {"schemaVersion": 2, "project": PROJECT, "experiments": [self.record]}
        self.projection = self.bundle / "publication/compiler-projection.json"
        self.pin()

    def pin(self):
        digest = write(self.projection, self.catalog)
        receipt = {"schemaVersion": 2, "repository": COMPILER, "commit": "d" * 40, "sha256": digest}
        write(self.locks / "compiler-projection.lock.json", {"schemaVersion": 1, "repository": COMPILER,
                                                           "commit": receipt["commit"], "projectionSha256": digest})
        self.manifest = {"schemaVersion": 2, "compilerProjection": receipt, "sources": {
            "researchNotes": {"repository": "pH34r-pH/research-notes", "commit": self.sources["researchNotes"]},
            "theoremLibrary": {"repository": "pH34r-pH/theorem-library", "commit": self.sources["theoremLibrary"]},
        }}
        write(self.bundle / "publication.json", self.manifest)

    def check(self):
        return check_candidate(self.root, self.notes, self.locks, bundle=self.bundle)

    def test_report_binds_committed_article_and_preserves_scoped_conclusion(self):
        self.article.write_bytes(b"Uncommitted unrelated bytes")
        result = self.check()
        self.assertEqual(result["compilerProjection"], self.manifest["compilerProjection"])
        self.assertEqual(result["articles"][SLUG]["claims"], [{"id": "retained-result",
                         "status": "mixed-inconclusive", "evidenceRevision": "1" * 40, "supersedes": ["prior-claim"]}])
        self.assertEqual(result["scientificAcceptance"], "outside-this-check")
        self.assertEqual(source_references(self.root, self.notes)["scope"], "source-references-only")

    def test_one_sided_notes_or_compiler_update_is_rejected(self):
        self.article.write_bytes(self.article.read_bytes() + b"Updated article.\n")
        self.notes = self.commit("Change the public explanation")
        with self.assertRaisesRegex(ValueError, "source lock"):
            self.check()
        self.sources["researchNotes"] = self.notes
        write(self.lock, self.sources)
        with self.assertRaisesRegex(ValueError, "backlink"):
            check_candidate(self.root, self.notes, self.locks, projection=self.projection)
        self.record["backlinks"][0]["sourceCommit"] = self.notes
        write(self.projection, self.catalog)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.check()
        self.pin()
        self.assertEqual(self.check()["researchNotes"], self.notes)

    def test_rehashed_projection_must_still_match_exact_article_and_evidence(self):
        for changed in (
            {"source": {"repository": "other/study", "commit": SOURCE}},
            {"package": {"sha256": "0" * 64, "size": 100}},
            {"profile": "compiled-experiment-v1"},
            {"detailUrl": "/experiments/latest/"},
            {"backlinks": []},
            {"backlinks": self.record["backlinks"] * 2},
            {"backlinks": [{**self.record["backlinks"][0], "url": "https://tyharbin.com/articles/other/"}]},
        ):
            self.catalog["experiments"] = [{**self.record, **changed}]
            self.pin()
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.check()
        self.catalog["experiments"] = [self.record, self.record]
        self.pin()
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.check()

    def test_rejects_substituted_bundle_identity_and_duplicate_lock_fields(self):
        for key in ("compilerProjection", "sources"):
            manifest = copy.deepcopy(self.manifest)
            if key == "sources":
                manifest[key]["researchNotes"]["commit"] = "f" * 40
            else:
                manifest[key]["commit"] = "f" * 40
            write(self.bundle / "publication.json", manifest)
            with self.assertRaisesRegex(ValueError, "Bundle"):
                self.check()
        self.lock.write_bytes(b'{"schemaVersion":1,' + self.lock.read_bytes()[1:])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.check()

    def test_requested_claim_digest_and_duplicate_yaml_fields_fail_before_projection(self):
        self.claim["evidence"]["finalizationSha256"] = "0" * 64
        write(self.ledger, {"schema": "research-notes-claim-evidence/v1", "claims": [self.prior, self.claim]})
        revision = self.commit("Misbind a claim")
        with self.assertRaisesRegex(ValueError, "Claim evidence"):
            source_references(self.root, revision)
        self.article.write_bytes(self.article.read_bytes().replace(b"  ref:", b"  ref: other\n  ref:"))
        revision = self.commit("Duplicate a frontmatter key")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            source_references(self.root, revision)

    def test_ledger_cannot_drop_the_claim_or_its_predecessor(self):
        for claims in ([self.prior], [self.claim], [self.prior, self.claim, self.claim]):
            write(self.ledger, {"schema": "research-notes-claim-evidence/v1", "claims": claims})
            revision = self.commit("Break the evidence history")
            with self.subTest(claims=claims), self.assertRaises(ValueError):
                source_references(self.root, revision)
        self.ledger.unlink()
        historical = self.commit("Represent a historical source without a ledger")
        with self.assertRaisesRegex(ValueError, "Missing claim ledger"):
            source_references(self.root, historical)
        report = source_references(self.root, historical, allow_legacy_no_ledger=True)
        self.assertEqual(report["claimLedger"], "absent")
