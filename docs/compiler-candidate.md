# Article and Compiler candidate checks

The article, its source revision and the reciprocal Compiler link travel
together. Preserve the earlier claim and identify what evidence changed the
explanation. Record a correction as a separate claim with `supersedes`.
An empirical result can remain inconclusive. A publication check never
changes that interpretation.

## Check the source revision

Use Python 3.12 with PyYAML 6.0.3. The check reads Git objects locally at
the exact Notes commit and ignores uncommitted working files. CI runs this
source check plus positive and negative candidate fixtures.

```sh
python scripts/check_compiler_candidate.py --notes-revision "$NOTES_SHA" --source-only
```

The report binds article byte digests to their exact finalization, package
digest, profile and upstream source. Each referenced article needs a
matching compiled-experiment claim. The check follows supersession chains
and rejects dangling or cyclic links. Only for a historical revision
predating the ledger, pass `--allow-legacy-no-ledger`. The report marks
the ledger as absent in that case. The historical evidence revision, the
candidate Compiler revision and the experiment's original source revision
are distinct. The source-only report makes no backlink claim.

## Check the publication candidate

Prepare both Portfolio proposal locks in one candidate directory. Use its
`public-sources.lock.json` and `compiler-projection.lock.json` with the
retained public projection. No public lock is rewritten by these commands.

```sh
python scripts/check_compiler_candidate.py --notes-revision "$NOTES_SHA" \
  --locks "$CANDIDATE_LOCKS" --projection "$COMPILER_SITE/data/experiments.json"
python scripts/check_compiler_candidate.py --notes-revision "$NOTES_SHA" \
  --locks "$CANDIDATE_LOCKS" --bundle "$PORTFOLIO_BUNDLE"
```

The first command checks the exact bytes against the projection lock and
checks one reciprocal canonical URL and Notes commit per article. The second
uses the retained `publication/compiler-projection.json` and checks the v2
`publication.json` Compiler receipt and both public input identities as well.
The input format follows the [Portfolio candidate contract](https://github.com/pH34r-pH/Portfolio/blob/bcb27326db891144f7d3458f2a361149690ad042/publication/README.md).
Only data crosses the repository boundary. The reader rejects duplicate
identities, stale backlinks and unrelated package or source assertions.

For a new revision, commit the article first, update its source-owned
Compiler backlink to that exact commit, regenerate the public projection,
then prepare the matching locks and rerun the checks. Keep previous release
locks and their archived bundles available for rollback. Owner review and
Fleet's acceptance of a deployment remain separate.
