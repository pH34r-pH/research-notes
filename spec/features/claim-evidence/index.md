---
schema_version: 1
document_id: research-notes/claim-evidence
role: feature
feature_id: claim-evidence
revision: 1
target_status: mature-complete-product
approval_status: proposed
artifact_acceptance: candidate-review
delivery_status: designed-only
delivery_evidence: []
qualifiers: [living-spec-paradigm, brownfield-characterized]
---

# Claim evidence: public claims bound to pinned evidence

This feature characterizes the offline check that binds each public claim in the articles to the exact evidence behind it and reports which passages need editorial review when that evidence changes. It describes `scripts/claim_evidence.py` as it behaves today, including its error messages, which tests and reviewers match by text. Examples use invented claims, identifiers and digests, not the published claim record.

## Product description

An article makes statements of different strength: a formally proved checkpoint, an observation from a compiled experiment, or a documented conclusion of the author's own notes. The claim evidence record lists each such claim with the passage that states it, the assumptions and limitations that qualify it and the exact evidence it rests on: a Lean declaration at a pinned revision, a compiled experiment's package digests or a source document's digest. The check makes every one of these bindings explicit and exact, so a reader can follow a claim to evidence that cannot silently move.

The check reads only the record and the article files, and the caller supplies the function that lists the links in a section. It never fetches evidence and never judges whether the evidence supports the claim. A separate review step takes the loaded claims and a proposed new identity for a piece of evidence and lists the passages whose retained identity differs, so an editor knows which prose to review.

## Actors and acceptance scenarios

| Story | Actor and outcome | Independent acceptance scenarios |
| --- | --- | --- |
| CE-US1 | A reader follows a claim to its evidence | AS1: a claim's passage links to its claim record and its exact pinned evidence. AS2: an evidence link names a repository and a full commit that match the record. AS3: an empirical claim links the reader page and the evaluator. |
| CE-US2 | A maintainer cannot weaken a claim silently | AS1: a claim states its assumptions and limitations. AS2: a status must suit the kind of claim. AS3: a correction names the claim it supersedes. |
| CE-US3 | An editor learns what a changed evidence identity affects | AS1: only claims retaining a different identity are listed. AS2: each listed claim names its passage and the identity it retains. |

## Functional requirements

| ID | Required observable behavior |
| --- | --- |
| CE-FR-001 | The claim record is `reference/claim-evidence.json`. When it is absent, loading returns no claims. Otherwise it is a JSON object whose `schema` is `research-notes-claim-evidence/v1` and whose `claims` is a non-empty list, otherwise `unsupported claim evidence schema` or `claim evidence record must name at least one claim`. A member name repeated at any depth is `duplicate claim evidence key <name>`. Each claim is an object whose `id` is a lowercase slug (lowercase letters and digits in groups separated by single hyphens) not used by an earlier claim, otherwise `invalid or duplicate claim ID`. Loading returns the claims keyed by `id`, in the record's order. |
| CE-FR-002 | A claim's `passage` is an object with exactly `path` and `anchor`, otherwise `a claim needs a passage path and anchor`. The path is a Markdown file below `articles/` or `reference/` with letters, digits, underscores and hyphens in each segment, and the anchor is a slug, otherwise `invalid claim passage path or anchor`. The file must exist, otherwise `claim passage is missing at <path>`. The anchor is written `(anchor)=` on its own line immediately before a heading and must occur exactly once in the file, otherwise `claim anchor <anchor> must precede exactly one heading in <path>`. The passage is the text after that heading up to the next heading of the same or a higher level (or the end of the file); deeper headings stay inside it. |
| CE-FR-003 | A claim's `evidence` is an object whose `url` is `https://github.com/<owner>/<repository>/blob/<40-digit commit>/<path>` with the same repository and commit as the evidence's own `repository` and `revision`, otherwise `<id> requires an evidence URL pinned to its exact revision`. A branch name, a short or upper-case commit, another repository and a missing or non-text field are all refused. |
| CE-FR-004 | A claim has non-empty `assumptions` and `limitations` lists of slugs, otherwise `<id> requires explicit assumptions` or `<id> requires explicit limitations`; a slug `status`, otherwise `<id> requires an evidence status`; a slug `kind`, otherwise `<id> has an unknown evidence kind`; and an evidence `kind` of `lean`, `compiled-experiment` or `source-document`, otherwise `<id> has an unknown evidence kind`. |
| CE-FR-005 | A `source-document` claim's status must be allowed for its kind (`assumption`: `design-premise` or `historical-premise`; `conclusion`, `formal`, `limitation`: `documented`; `correction`, `observation`: `empirical-evidence-unverified`; `counterexample`: `illustrative`; `hypothesis`: `open`), otherwise `<id> has an invalid status for a documented claim`. It needs a non-blank `statement`, otherwise `<id> needs a statement that identifies the claim`, and a 64-digit lowercase `sourceSha256` in its evidence, otherwise `<id> requires a pinned source document digest`. A claim of kind `correction` needs a non-empty `supersedes`, otherwise `<id> must identify the earlier claim it corrects`. |
| CE-FR-006 | A `lean` claim has kind `formal`, evidence repository `pH34r-pH/theorem-library`, a text `declaration`, a 64-digit `sourceSha256` and a `formalId` of `FRM-` and six digits, otherwise `formal claim needs a Lean declaration and source digest`. Its `applicabilityUrl` must be pinned like CE-FR-003 to the same repository and the evidence's `applicabilityRevision`, otherwise `theorem applicability link must use an exact public revision`. The claim with formal ID `FRM-000133`, or with id `normalization-spectrum-local-derivative`, must list the `nonzero-input` assumption, otherwise `FRM-000133 requires the nonzero-input premise`, and must have that formal ID, the declaration `TheoremLibrary.Geometry.Sphere.normalization_singularValues`, `scope` `one-local-derivative` and `runtimeApplicability` `unmeasured`, otherwise `FRM-000133 requires its local derivative and unmeasured runtime scope`. |
| CE-FR-007 | A `compiled-experiment` claim has kind `observation`, evidence repository `pH34r-pH/experiment-compiler` and 64-digit digests for each of `planSha256`, `attemptSha256`, `resultSha256`, `protocolSha256`, `decisionSha256`, `reviewSha256`, `finalizationSha256` and `evaluatorSha256`, otherwise `empirical claim requires exact Compiler evidence digests`. Its `requestId`, `attemptId`, `finalizationId` and `comparison` are slugs, otherwise `empirical claim is missing a stable <field>`. Its `readerUrl` is `https://experiments.tyharbin.com/experiments/<finalizationId>/`, otherwise `empirical reader link disagrees with the finalization ID`. The claim has a non-empty `observations` object, otherwise `empirical claim needs a source observation record`. Its `evaluatorUrl` is pinned to the Compiler repository and the evidence revision and differs from the evidence `url`, otherwise `empirical claim requires an evaluator pinned to the exact Compiler revision`. |
| CE-FR-008 | The passage of every claim must link to the claim record (as a path relative to the passage's file), to the evidence `url` and, for a `lean` claim, to the `applicabilityUrl`, or, for a `compiled-experiment` claim, to the `readerUrl` and the `evaluatorUrl`, otherwise `<id> passage must link to its claim record and exact evidence`. Links are those the caller's function lists for the passage; extra links are allowed. |
| CE-FR-009 | Each claim's `supersedes` is a list of at most one claim identifier, otherwise `<id> supersedes at most one immediate claim`, and the chain it starts must name only known claims, otherwise `unknown superseded claim in the chain for <id>`, and must not revisit a claim, otherwise `claim supersession has a cycle at <id>`. |
| CE-FR-010 | A review takes the loaded claims, an evidence identifier and a proposed identity, which is a 40-digit commit or a 64-digit digest, otherwise `proposed evidence identity must be an exact commit or SHA-256 digest`. It lists, in claim order, each claim whose evidence has that identifier as its `formalId`, `finalizationId`, `url` or `evaluatorUrl` and whose retained identity differs from the proposal. The retained identity is the evidence `revision` for a commit; for a digest it is the `evaluatorSha256` when the identifier is the evaluator URL and otherwise the `finalizationSha256`, or the `sourceSha256` when there is none. Each entry is an object with `claimId`, `passage`, `retainedIdentity` and `reason` set to `upstream evidence identity changed`. A claim that retains the proposed identity, or whose evidence has another identifier, is not listed. |

## Success criteria

| ID | Observable measure |
| --- | --- |
| CE-SC-001 | Every independent case in the claim-evidence test contract passes. |

## Boundaries

The feature does not fetch or verify the evidence itself, judge whether it supports the claim, parse Markdown links (the caller supplies that), check that every article has a claim or validate the notebooks, references and build inputs that `scripts/validate_publication.py` checks. It does not edit the record or the articles.
