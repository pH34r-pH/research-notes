---
artifact: implementation-plan
revision: 1
acceptance: candidate-review
---

# Claim evidence implementation plan

This plan owns the technical choices for the claim evidence check. Behavior and acceptance live in the feature specification; requirements are referenced by ID. `README.md`, `CONTRIBUTING.md`, `PUBLICATION-DISPOSITIONS.md` and the claim-marking conventions in the articles stay the authority for what a claim is and how it is presented.

## Implementation targets and direct path

**Component and consumers.** `scripts/claim_evidence.py` implements CE-FR-001 through CE-FR-010 as one standard-library Python module. Its consumers are `scripts/validate_publication.py`, which calls `load_claims` with its own Markdown link extractor and requires every article to be annotated, `scripts/audit_claim_sources.py`, which reads the same record to audit pinned sources, and editors who call `review_impact` when an evidence identity may change.

**Current and target implementation.** The implementation is Python 3.12 using `json`, `posixpath`, `re` and `pathlib`, with no third-party package. This is the accepted implementation decision; no port is planned.

**Reuse.** The caller's Markdown link extractor decides which links a passage has, so the module needs no Markdown parser, and `re` finds the anchors and headings of a passage.

**Direct path and state.** `load_claims` reads the record once with a hook that refuses repeated keys, validates each claim in order (passage, evidence pin, qualifying lists, status and kind, then the evidence-kind rules and the passage links) and finally checks the supersession chains. `review_impact` is a pure function of the loaded claims. Nothing is written.

**Layer dispositions.**

| Layer | Disposition | Duty |
| --- | --- | --- |
| Record loading | Retain | CE-FR-001, CE-FR-009. |
| Passage and evidence pin | Retain | CE-FR-002 to CE-FR-004. |
| Evidence-kind rules and passage links | Retain | CE-FR-005 to CE-FR-008. |
| Review impact | Retain | CE-FR-010. |
| Markdown link extraction, article coverage and notebook validation | Preserve as an external boundary | Owned by `validate_publication.py` and its tests. |

**Objective and preserved acceptance.** Preserve every requirement. A claim whose evidence is not pinned to an exact revision, whose qualifications are missing or whose passage does not link to its evidence must never load; any doubt fails closed.

**Unresolved decisions and local discretion.** Local discretion covers helper names and the order of independent checks inside one claim, which only changes which of several simultaneous defects is reported. Four observations are left to the owner and are recorded rather than changed. First, the module hard-codes the one formal checkpoint `FRM-000133` and the claim id `normalization-spectrum-local-derivative`, so a second checkpoint with special scope needs a code change. Second, passage links are matched by exact string, so an equivalent address spelled differently (a trailing slash or an added query) does not satisfy the check. Third, the evidence-kind rules call for specific repositories (`pH34r-pH/theorem-library` and `pH34r-pH/experiment-compiler`) by name. Fourth, a claim's `scope`, `runtimeApplicability` and `observations` are free-form beyond the rules above and are not recorded in a schema.

## Public interface

Other code relies on these names and formats.

- **Functions and constants.** `load_claims(root, markdown_targets) -> dict[str, dict]`, `review_impact(claims, evidence_id, proposed) -> list[dict]` and `RECORD`. Other names are private.
- **Record format.** `research-notes-claim-evidence/v1` with the claim fields named in CE-FR-001 to CE-FR-009.
- **Error text.** The messages quoted in the feature specification, which tests and reviewers match by substring.
- **Change gate.** The `Research Notes publication validation` workflow runs `scripts/test_claim_evidence_spec.py`, which holds the specification cases, and checks the specification layout and onboarding record.

## Prior-art decisions

Pinning evidence by exact commit and digest, and requiring the prose to link to what it rests on, is the usual way to keep a published claim from drifting from its evidence; an explicit supersession chain keeps a correction visible. No code is copied. The claim kinds and evidence kinds are this repository's own.
