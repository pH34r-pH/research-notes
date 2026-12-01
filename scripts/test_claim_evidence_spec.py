"""Independent cases for the claim evidence specification (spec/features/claim-evidence).

Cases are named ``test_ce_<nnn>_...`` after the cases in ``build/claim-evidence/tests.md``. Everything is synthetic:
a temporary repository with an invented article, invented claims, repository names under the public organization
and made-up digests. The published claim record is deliberately not used.
"""
import copy
import json
import re
import tempfile
import unittest
from pathlib import Path

from claim_evidence import RECORD, load_claims, review_impact

SHA = "a" * 40
SHA_B = "b" * 40
DIGEST = "d" * 64
DIGEST_B = "e" * 64
LIBRARY = "pH34r-pH/theorem-library"
COMPILER = "pH34r-pH/experiment-compiler"
SOURCE_REPOSITORY = "pH34r-pH/research-notes"
PACKAGE_DIGESTS = ("planSha256", "attemptSha256", "resultSha256", "protocolSha256", "decisionSha256", "reviewSha256",
                   "finalizationSha256", "evaluatorSha256")


def targets(text):
    """A deliberately plain link extractor, independent of the repository's own."""
    return re.findall(r"\]\(([^)\s]+)\)", text)


def blob(repository, revision, path="docs/evidence.md"):
    return f"https://github.com/{repository}/blob/{revision}/{path}"


def document_claim(claim_id="document-claim", anchor="document-claim", path="articles/sample.md"):
    return {"id": claim_id, "kind": "conclusion", "status": "documented", "statement": "An invented conclusion.",
            "assumptions": ["invented-premise"], "limitations": ["invented-limit"], "supersedes": [],
            "passage": {"path": path, "anchor": anchor},
            "evidence": {"kind": "source-document", "repository": SOURCE_REPOSITORY, "revision": SHA,
                         "url": blob(SOURCE_REPOSITORY, SHA), "sourceSha256": DIGEST}}


def formal_claim(claim_id="formal-claim", anchor="formal-claim", formal_id="FRM-000001"):
    return {"id": claim_id, "kind": "formal", "status": "proved-under-assumptions", "assumptions": ["invented-premise"],
            "limitations": ["invented-limit"], "supersedes": [], "passage": {"path": "articles/sample.md", "anchor": anchor},
            "evidence": {"kind": "lean", "repository": LIBRARY, "revision": SHA, "url": blob(LIBRARY, SHA, "Lean/Example.lean"),
                         "declaration": "Example.theorem", "sourceSha256": DIGEST, "formalId": formal_id,
                         "applicabilityRevision": SHA_B, "applicabilityUrl": blob(LIBRARY, SHA_B, "docs/applicability.md")}}


def experiment_claim(claim_id="experiment-claim", anchor="experiment-claim"):
    finalization = "invented-final-01"
    evidence = {"kind": "compiled-experiment", "repository": COMPILER, "revision": SHA,
                "url": blob(COMPILER, SHA, "packages/result.json"), "requestId": "invented-request", "attemptId": "invented-attempt",
                "finalizationId": finalization, "comparison": "invented-comparison",
                "readerUrl": f"https://experiments.tyharbin.com/experiments/{finalization}/",
                "evaluatorUrl": blob(COMPILER, SHA, "evaluators/compare.py")}
    evidence.update({field: DIGEST for field in PACKAGE_DIGESTS})
    return {"id": claim_id, "kind": "observation", "status": "mixed-inconclusive", "assumptions": ["invented-premise"],
            "limitations": ["invented-limit"], "supersedes": [], "observations": {"primary": {"favored": "invented-arm"}},
            "passage": {"path": "articles/sample.md", "anchor": anchor}, "evidence": evidence}


def expected_links(claim):
    evidence = claim["evidence"]
    record = "../reference/claim-evidence.json"
    links = {evidence["url"], record}
    if evidence["kind"] == "lean":
        links.add(evidence["applicabilityUrl"])
    if evidence["kind"] == "compiled-experiment":
        links.update({evidence["readerUrl"], evidence["evaluatorUrl"]})
    return links


class EvidenceCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.use(document_claim())

    def section(self, claim, links=None):
        links = expected_links(claim) if links is None else links
        anchor = claim["passage"]["anchor"]
        links_text = " ".join(f"[link]({url})" for url in sorted(links))
        return f"({anchor})=\n## Heading for {anchor}\n\nInvented prose. {links_text}\n\n"

    def use(self, *claims):
        """Adopt valid baseline claims; the article always carries the links of the baseline, not of later mutations."""
        self.claims = list(claims)
        self.article = "# Invented article\n\n" + "".join(self.section(claim) for claim in claims)
        self.write()

    def write(self, document=None, article=None):
        document = {"schema": "research-notes-claim-evidence/v1", "claims": self.claims} if document is None else document
        (self.root / "reference").mkdir(exist_ok=True)
        (self.root / "articles").mkdir(exist_ok=True)
        (self.root / RECORD).write_text(json.dumps(document), encoding="utf-8")
        (self.root / "articles" / "sample.md").write_text(self.article if article is None else article, encoding="utf-8")

    def load(self):
        return load_claims(self.root, targets)

    def refuses(self, message, claims=None, **write):
        if claims is not None:
            self.claims = claims
        self.write(**write)
        with self.assertRaisesRegex(ValueError, message):
            self.load()

    def mutated(self, claim, mutate):
        claim = copy.deepcopy(claim)
        mutate(claim)
        return claim


class RecordTests(EvidenceCase):
    def test_ce_001_the_record_is_a_unique_keyed_v1_list_of_distinct_claims(self):
        self.assertEqual(list(self.load()), ["document-claim"])
        (self.root / RECORD).unlink()
        self.assertEqual(self.load(), {})
        for text in ('{"schema": "research-notes-claim-evidence/v1", "schema": "x", "claims": []}',
                     '{"schema": "research-notes-claim-evidence/v1", "claims": [{"id": "a", "id": "b"}]}'):
            with self.subTest(text=text[:50]):
                (self.root / RECORD).write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "duplicate claim evidence key"):
                    self.load()
        for document in ([], "text", {"claims": [document_claim()]}, {"schema": "other/v1", "claims": [document_claim()]},
                         {"schema": "research-notes-claim-evidence/v2", "claims": [document_claim()]}):
            with self.subTest(document=str(document)[:30]):
                self.refuses("unsupported claim evidence schema", document=document)
        for rows in ([], None, "text", {"id": "x"}):
            with self.subTest(rows=str(rows)[:20]):
                self.refuses("must name at least one claim", document={"schema": "research-notes-claim-evidence/v1", "claims": rows})
        for row in ("text", None, [], {"kind": "x"}, {**document_claim(), "id": "Upper"}, {**document_claim(), "id": "under_score"},
                    {**document_claim(), "id": "-lead"}, {**document_claim(), "id": ""}, {**document_claim(), "id": 5}):
            with self.subTest(row=str(row)[:30]):
                self.refuses("invalid or duplicate claim ID", document={"schema": "research-notes-claim-evidence/v1", "claims": [row]})
        first, second = document_claim(), document_claim(anchor="document-claim")
        self.claims = [first, second]
        self.refuses("invalid or duplicate claim ID")
        self.use(document_claim("alpha-1", "alpha"), document_claim("beta-2", "beta"))
        self.assertEqual(list(self.load()), ["alpha-1", "beta-2"])

    def test_ce_002_a_claim_passage_is_the_section_below_one_anchored_heading(self):
        claim = self.claims[0]
        for passage in ("text", None, {"path": "articles/sample.md"}, {"path": "articles/sample.md", "anchor": "a", "extra": 1}):
            with self.subTest(passage=str(passage)[:30]):
                self.refuses("a claim needs a passage path and anchor", claims=[self.mutated(claim, lambda c: c.update(passage=passage))])
        for path in ("notes/sample.md", "articles/sample.txt", "articles/../sample.md", "/articles/sample.md", "articles/sample.md/", "articles/",
                     "articles//sample.md", "articles/sam ple.md", None, 5):
            with self.subTest(path=path):
                self.refuses("invalid claim passage path or anchor",
                             claims=[self.mutated(claim, lambda c: c["passage"].update(path=path))])
        for anchor in ("Upper", "under_score", "-lead", "trail-", "", None, 5):
            with self.subTest(anchor=anchor):
                self.refuses("invalid claim passage path or anchor",
                             claims=[self.mutated(claim, lambda c: c["passage"].update(anchor=anchor))])
        self.refuses("claim passage is missing at articles/absent.md",
                     claims=[self.mutated(claim, lambda c: c["passage"].update(path="articles/absent.md"))])
        self.claims = [claim]
        for article in ("# Title\n\n## Heading without marker\n\ntext\n", f"({claim['passage']['anchor']})=\n\nno heading follows\n",
                        "(document-claim)=\n## One\n\n(document-claim)=\n## Two\n"):
            with self.subTest(article=article[:20]):
                self.refuses("must precede exactly one heading", article=article)
        links = " ".join(f"[l]({url})" for url in sorted(expected_links(claim)))
        nested = f"(document-claim)=\n## Top\n\ntext\n\n### Sub\n\n{links}\n\n#### Deeper\n\nmore\n"
        self.write(article=nested)
        self.assertIn("document-claim", self.load())
        for heading in ("## Same level", "# Higher level"):
            with self.subTest(heading=heading):
                self.refuses("passage must link", article=f"(document-claim)=\n## Top\n\ntext\n\n{heading}\n\n{links}\n")
        self.write(article=f"(document-claim)=\n#### Deep\n\ntext\n\n##### Deeper\n\n{links}\n\n### Shallower stops here\n")
        self.assertIn("document-claim", self.load())
        self.refuses("passage must link", article=f"(document-claim)=\n#### Deep\n\ntext\n\n### Shallower stops here\n\n{links}\n")
        nested_file = self.root / "reference" / "deeper" / "page.md"
        nested_file.parent.mkdir(parents=True)
        nested_file.write_text(f"(document-claim)=\n## Heading\n\n" + " ".join(f"[l]({url})" for url in sorted({claim["evidence"]["url"], "../claim-evidence.json"})) + "\n", encoding="utf-8")
        self.claims = [self.mutated(claim, lambda c: c["passage"].update(path="reference/deeper/page.md"))]
        self.write()
        self.assertEqual(list(self.load()), ["document-claim"])


class EvidenceTests(EvidenceCase):
    def test_ce_003_each_claim_binds_evidence_pinned_to_an_exact_public_revision(self):
        claim = self.claims[0]
        for evidence in (None, "text", [], {}):
            with self.subTest(evidence=str(evidence)):
                self.refuses("requires an evidence URL pinned to its exact revision",
                             claims=[self.mutated(claim, lambda c: c.update(evidence=evidence))])
        main = blob(SOURCE_REPOSITORY, "main")
        short = blob(SOURCE_REPOSITORY, "a" * 39)
        upper = blob(SOURCE_REPOSITORY, "A" * 40)
        other = blob("pH34r-pH/other", SHA)
        for url in (main, short, upper, other, f"http://github.com/{SOURCE_REPOSITORY}/tree/{SHA}/x.md", "https://example.org/", None, 5,
                    f"https://github.com/{SOURCE_REPOSITORY}/blob/{SHA}/"):
            with self.subTest(url=str(url)[:60]):
                self.refuses("requires an evidence URL pinned to its exact revision",
                             claims=[self.mutated(claim, lambda c: c["evidence"].update(url=url))])
        for field, value in (("revision", SHA_B), ("repository", "pH34r-pH/other"), ("repository", None), ("revision", None)):
            with self.subTest(field=field):
                self.refuses("requires an evidence URL pinned to its exact revision",
                             claims=[self.mutated(claim, lambda c: c["evidence"].update({field: value}))])
        ok = self.mutated(claim, lambda c: c["evidence"].update(url=blob(SOURCE_REPOSITORY, SHA, "a/b/c.md")))
        self.use(ok)
        self.assertEqual(list(self.load()), ["document-claim"])

    def test_ce_004_each_claim_states_premises_limits_status_kind_and_a_known_evidence_kind(self):
        claim = self.claims[0]
        for field in ("assumptions", "limitations"):
            for value in (None, [], "text", ["Upper"], ["under_score"], [5], ["good", ""], {"a": 1}):
                with self.subTest(field=field, value=str(value)):
                    self.refuses(f"document-claim requires explicit {field}",
                                 claims=[self.mutated(claim, lambda c: c.update({field: value}))])
        for value in ("Upper", "", None, 5, "under_score"):
            with self.subTest(status=value):
                self.refuses("document-claim requires an evidence status", claims=[self.mutated(claim, lambda c: c.update(status=value))])
            with self.subTest(kind=value):
                self.refuses("document-claim has an unknown evidence kind", claims=[self.mutated(claim, lambda c: c.update(kind=value))])
        for value in ("git", "Lean", "", None, 5, ["lean"]):
            with self.subTest(evidence_kind=value):
                self.refuses("document-claim has an unknown evidence kind",
                             claims=[self.mutated(claim, lambda c: c["evidence"].update(kind=value))])

    def test_ce_005_a_documented_claim_needs_a_status_for_its_kind_a_statement_and_a_digest(self):
        allowed = {"assumption": ("design-premise", "historical-premise"), "conclusion": ("documented",),
                   "correction": ("empirical-evidence-unverified",), "counterexample": ("illustrative",), "formal": ("documented",),
                   "hypothesis": ("open",), "limitation": ("documented",), "observation": ("empirical-evidence-unverified",)}
        base = self.claims[0]
        for kind, statuses in allowed.items():
            for status in statuses:
                with self.subTest(kind=kind, status=status):
                    claim = self.mutated(base, lambda c: c.update(kind=kind, status=status, supersedes=["document-claim-earlier"] if kind == "correction" else []))
                    earlier = document_claim("document-claim-earlier", "document-claim-earlier")
                    self.claims = [earlier, claim]
                    self.write(article="# Invented article\n\n" + self.section(earlier) + self.section(claim))
                    self.assertIn("document-claim", self.load())
            with self.subTest(kind=kind, status="wrong"):
                self.refuses("document-claim has an invalid status for a documented claim",
                             claims=[self.mutated(base, lambda c: c.update(kind=kind, status="proved-elsewhere"))])
        self.refuses("document-claim has an invalid status for a documented claim",
                     claims=[self.mutated(base, lambda c: c.update(kind="unlisted-kind", status="documented"))])
        for value in ("", "  ", None, 5):
            with self.subTest(statement=value):
                self.refuses("document-claim needs a statement that identifies the claim",
                             claims=[self.mutated(base, lambda c: c.update(statement=value))])
        for value in ("A" * 64, "d" * 63, "d" * 65, None, 5):
            with self.subTest(digest=value):
                self.refuses("document-claim requires a pinned source document digest",
                             claims=[self.mutated(base, lambda c: c["evidence"].update(sourceSha256=value))])
        self.refuses("document-claim must identify the earlier claim it corrects",
                     claims=[self.mutated(base, lambda c: c.update(kind="correction", status="empirical-evidence-unverified"))])

    def test_ce_006_a_formal_claim_names_a_lean_declaration_with_an_exact_applicability_link(self):
        formal = formal_claim()
        self.use(formal)
        self.assertEqual(list(self.load()), ["formal-claim"])
        message = "formal claim needs a Lean declaration and source digest"
        for mutate in (lambda c: c.update(kind="conclusion", status="documented"), lambda c: c["evidence"].update(repository=COMPILER),
                       lambda c: c["evidence"].pop("declaration"), lambda c: c["evidence"].update(declaration=5),
                       lambda c: c["evidence"].update(sourceSha256="A" * 64), lambda c: c["evidence"].pop("sourceSha256"),
                       lambda c: c["evidence"].update(formalId="FRM-12345"), lambda c: c["evidence"].update(formalId="frm-000001"),
                       lambda c: c["evidence"].update(formalId="FRM-0000011"), lambda c: c["evidence"].pop("formalId")):
            with self.subTest(mutate=mutate):
                claim = self.mutated(formal, mutate)
                claim["evidence"]["url"] = blob(claim["evidence"]["repository"], SHA, "Lean/Example.lean")
                self.refuses(message, claims=[claim])
        for url in (blob(LIBRARY, "main"), blob(LIBRARY, SHA), blob("pH34r-pH/other", SHA_B), None):
            with self.subTest(applicability=str(url)[:50]):
                self.refuses("theorem applicability link must use an exact public revision",
                             claims=[self.mutated(formal, lambda c: c["evidence"].update(applicabilityUrl=url))])
        self.refuses("theorem applicability link must use an exact public revision",
                     claims=[self.mutated(formal, lambda c: c["evidence"].pop("applicabilityRevision"))])
        special = formal_claim(formal_id="FRM-000133")
        special["assumptions"] = ["nonzero-input"]
        special["evidence"]["declaration"] = "TheoremLibrary.Geometry.Sphere.normalization_singularValues"
        special.update(scope="one-local-derivative", runtimeApplicability="unmeasured")
        self.use(special)
        self.assertEqual(list(self.load()), ["formal-claim"])
        self.refuses("FRM-000133 requires the nonzero-input premise", claims=[self.mutated(special, lambda c: c.update(assumptions=["other"]))])
        for mutate in (lambda c: c["evidence"].update(declaration="Other.name"), lambda c: c.update(scope="other"),
                       lambda c: c.pop("scope"), lambda c: c.update(runtimeApplicability="measured"),
                       lambda c: c.pop("runtimeApplicability")):
            with self.subTest(mutate=mutate):
                self.refuses("FRM-000133 requires its local derivative and unmeasured runtime scope", claims=[self.mutated(special, mutate)])
        named = self.mutated(formal, lambda c: c.update(id="normalization-spectrum-local-derivative"))
        self.refuses("FRM-000133 requires the nonzero-input premise", claims=[named])
        named["assumptions"] = ["nonzero-input"]
        self.refuses("FRM-000133 requires its local derivative and unmeasured runtime scope", claims=[named])

    def test_ce_007_an_experiment_claim_pins_compiler_evidence_a_reader_link_and_an_evaluator(self):
        experiment = experiment_claim()
        self.use(experiment)
        self.assertEqual(list(self.load()), ["experiment-claim"])
        digest_message = "empirical claim requires exact Compiler evidence digests"
        for field in PACKAGE_DIGESTS:
            for value in (None, "A" * 64, "d" * 63):
                with self.subTest(field=field, value=str(value)[:8]):
                    self.refuses(digest_message, claims=[self.mutated(experiment, lambda c: c["evidence"].update({field: value}))])
        self.refuses(digest_message, claims=[self.mutated(experiment, lambda c: c["evidence"].update(
            repository=LIBRARY, url=blob(LIBRARY, SHA, "x.json"), evaluatorUrl=blob(LIBRARY, SHA, "y.py")))])
        self.refuses(digest_message, claims=[self.mutated(experiment, lambda c: c.update(kind="conclusion", status="documented"))])
        for field in ("requestId", "attemptId", "finalizationId", "comparison"):
            for value in (None, "", "Upper", "under_score", 5):
                with self.subTest(field=field, value=value):
                    claim = self.mutated(experiment, lambda c: c["evidence"].update({field: value}))
                    self.refuses(f"empirical claim is missing a stable {field}", claims=[claim])
        for url in ("https://experiments.tyharbin.com/experiments/other/", "https://experiments.tyharbin.com/experiments/invented-final-01",
                    "http://experiments.tyharbin.com/experiments/invented-final-01/", None):
            with self.subTest(reader=str(url)[-30:]):
                self.refuses("empirical reader link disagrees with the finalization ID",
                             claims=[self.mutated(experiment, lambda c: c["evidence"].update(readerUrl=url))])
        for observations in (None, {}, [], "text"):
            with self.subTest(observations=str(observations)):
                self.refuses("empirical claim needs a source observation record",
                             claims=[self.mutated(experiment, lambda c: c.update(observations=observations))])
        for url in (blob(COMPILER, "main", "x.py"), blob(COMPILER, SHA_B, "x.py"), blob("pH34r-pH/other", SHA, "x.py"), None,
                    experiment["evidence"]["url"]):
            with self.subTest(evaluator=str(url)[-30:]):
                self.refuses("empirical claim requires an evaluator pinned to the exact Compiler revision",
                             claims=[self.mutated(experiment, lambda c: c["evidence"].update(evaluatorUrl=url))])

    def test_ce_008_the_passage_must_link_to_the_claim_record_and_every_exact_evidence_link(self):
        for builder in (document_claim, formal_claim, experiment_claim):
            claim = builder()
            needed = sorted(expected_links(claim))
            self.use(claim)
            self.assertEqual(len(self.load()), 1)
            for missing in needed:
                with self.subTest(claim=claim["id"], missing=missing[-30:]):
                    self.write(article="# Invented article\n\n" + self.section(claim, set(needed) - {missing}))
                    with self.assertRaisesRegex(ValueError, f"{claim['id']} passage must link to its claim record and exact evidence"):
                        self.load()
            extra = self.section(claim, set(needed) | {"https://example.org/extra"})
            self.write(article="# Invented article\n\n" + extra)
            self.assertEqual(len(self.load()), 1)
        claim = document_claim()
        self.claims = [claim]
        self.write(article="# Invented article\n\n(document-claim)=\n## Heading\n\nNo links here, only the bare text "
                           + " ".join(expected_links(claim)) + "\n")
        with self.assertRaisesRegex(ValueError, "passage must link"):
            self.load()
        self.write(article="# Invented article\n\n(document-claim)=\n## Heading\n\n" + " ".join(f"[l]({url})" for url in expected_links(claim) if "/reference/" not in url and not url.startswith("../")) + "\n")
        with self.assertRaisesRegex(ValueError, "passage must link"):
            self.load()

    def test_ce_009_supersession_names_at_most_one_known_earlier_claim_and_never_loops(self):
        first, second, third = (document_claim(f"claim-{n}", f"claim-{n}") for n in (1, 2, 3))
        article = "# Invented article\n\n" + "".join(self.section(c) for c in (first, second, third))

        def check(claims, message):
            self.claims = claims
            self.write(article=article)
            if message is None:
                self.assertEqual(len(self.load()), len(claims))
            else:
                with self.assertRaisesRegex(ValueError, message):
                    self.load()

        check([first, second, third], None)
        chain = [first, self.mutated(second, lambda c: c.update(supersedes=["claim-1"])),
                 self.mutated(third, lambda c: c.update(supersedes=["claim-2"]))]
        check(chain, None)
        check([self.mutated(first, lambda c: c.update(supersedes=["claim-1"])), second, third], "claim supersession has a cycle at claim-1")
        check([self.mutated(first, lambda c: c.update(supersedes=["claim-2"])), self.mutated(second, lambda c: c.update(supersedes=["claim-1"])), third],
              "claim supersession has a cycle")
        check([first, self.mutated(second, lambda c: c.update(supersedes=["claim-1", "claim-3"])), third], "claim-2 supersedes at most one immediate claim")
        for value in (None, "claim-1", {"a": 1}, 5):
            with self.subTest(value=str(value)):
                check([first, self.mutated(second, lambda c: c.update(supersedes=value)), third], "supersedes at most one immediate claim")
        check([first, self.mutated(second, lambda c: c.pop("supersedes")), third], "claim-2 supersedes at most one immediate claim")
        check([first, self.mutated(second, lambda c: c.update(supersedes=["unknown-claim"])), third], "unknown superseded claim in the chain for claim-2")
        check([first, self.mutated(second, lambda c: c.update(supersedes=[5])), third], "unknown superseded claim")


class ImpactTests(EvidenceCase):
    def setUp(self):
        super().setUp()
        self.document = document_claim("document-claim", "document-claim")
        self.formal = formal_claim()
        self.experiment = experiment_claim()
        self.claims = [self.document, self.formal, self.experiment]
        self.write(article="# Invented article\n\n" + "".join(self.section(c) for c in self.claims))
        self.loaded = self.load()

    def test_ce_010_review_impact_reports_each_claim_whose_retained_evidence_identity_differs(self):
        for proposed in ("", "x", "A" * 40, "a" * 39, "a" * 41, "d" * 63, "d" * 65, None, 5):
            with self.subTest(proposed=str(proposed)):
                with self.assertRaisesRegex(ValueError, "proposed evidence identity must be an exact commit or SHA-256 digest"):
                    review_impact(self.loaded, self.formal["evidence"]["formalId"], proposed)
        formal_id, url = self.formal["evidence"]["formalId"], self.document["evidence"]["url"]
        finalization, evaluator = self.experiment["evidence"]["finalizationId"], self.experiment["evidence"]["evaluatorUrl"]
        self.assertEqual(review_impact(self.loaded, formal_id, DIGEST), [])
        self.assertEqual(review_impact(self.loaded, "unrelated-id", DIGEST_B), [])
        affected = review_impact(self.loaded, formal_id, DIGEST_B)
        self.assertEqual(affected, [{"claimId": "formal-claim", "passage": self.formal["passage"], "retainedIdentity": DIGEST,
                                     "reason": "upstream evidence identity changed"}])
        self.assertEqual(review_impact(self.loaded, formal_id, SHA), [])
        self.assertEqual([row["retainedIdentity"] for row in review_impact(self.loaded, formal_id, SHA_B)], [SHA])
        self.assertEqual([row["claimId"] for row in review_impact(self.loaded, url, SHA_B)], ["document-claim"])
        self.assertEqual([row["retainedIdentity"] for row in review_impact(self.loaded, url, DIGEST_B)], [DIGEST])
        self.assertEqual(review_impact(self.loaded, url, DIGEST), [])
        self.assertEqual([row["retainedIdentity"] for row in review_impact(self.loaded, finalization, DIGEST_B)], [DIGEST])
        self.assertEqual(review_impact(self.loaded, finalization, DIGEST), [])
        self.assertEqual([row["retainedIdentity"] for row in review_impact(self.loaded, evaluator, DIGEST_B)], [DIGEST])
        self.assertEqual(review_impact(self.loaded, evaluator, DIGEST), [])
        self.assertEqual([row["retainedIdentity"] for row in review_impact(self.loaded, evaluator, SHA_B)], [SHA])
        shared = {name: copy.deepcopy(claim) for name, claim in self.loaded.items()}
        shared["experiment-claim"]["evidence"]["evaluatorSha256"] = DIGEST_B
        self.assertEqual(review_impact(shared, evaluator, DIGEST_B), [])
        self.assertEqual([row["retainedIdentity"] for row in review_impact(shared, evaluator, DIGEST)], [DIGEST_B])
        self.assertEqual([row["retainedIdentity"] for row in review_impact(shared, finalization, DIGEST_B)], [DIGEST])
        twin = copy.deepcopy(self.loaded["document-claim"])
        twin["id"] = "twin-claim"
        both = {"document-claim": self.loaded["document-claim"], "twin-claim": twin}
        self.assertEqual([row["claimId"] for row in review_impact(both, url, DIGEST_B)], ["document-claim", "twin-claim"])


if __name__ == "__main__":
    unittest.main()
