# Research Notes architecture and first use

**Why do two articles rank the same models differently?** Start with [milestone 005](../articles/005-unit-hypersphere-anomaly.md#frozen-endpoint) and [milestone 006](../articles/006-endpoint-can-mislead.md#what-changed). Each reports validation loss in nats per byte. Lower is better. You can follow the comparison in a browser without running any code.

| Which model state was compared? | Shared recurrence | Unit hypersphere | Lower reported loss |
| --- | ---: | ---: | --- |
| 005, after 128 training updates | 5.1569 | 3.6584 | Unit hypersphere |
| 006, under a common checkpoint-selection policy | 3.3760 | 3.6205 | Shared recurrence |

The first question fixes the training endpoint. The second fixes the rule for choosing a saved model state and includes the cost of selection. In the second comparison the unit model used about 3.44 times the training-plus-selection operation budget of shared recurrence. Cite the comparison rule alongside the number.

## Trace a passage to its evidence

1. Open [the claim ledger](../reference/claim-evidence.json) and search for `unit-recurrence-frozen-endpoint` and `shared-recurrence-common-selection`. Each `passage` identifies an article and anchor. Its `evidence` records a specific source revision and digest.
2. Follow the sources to [notebook 005](../notebooks/005_unit_hypersphere_anomaly.ipynb) and [notebook 006](../notebooks/006_endpoint_can_mislead.ipynb). Both claims carry `empirical-evidence-unverified`. The historical accounts are available, but the original run packages are unavailable.
3. Find `checkpoint-source-independence-correction`. Its `supersedes` field points to the earlier assumption that rows were independent. Related rows could come from one source article. The correction concerns how to count independent observations. The two loss comparisons remain separate records.

**Try the teaching example.** Copy the four Python statements from [006's small example](../articles/006-endpoint-can-mislead.md#try-a-small-example) into Python 3. The best toy losses are `3.0` and `3.2`, while the last losses are `3.4` and `3.2`. The change in ranking is the lesson. These synthetic sequences cannot reproduce the table above.

## How the publication fits together

```mermaid
flowchart TD
    Article["MyST article"] -->|source_notebook| Notebook["Preserved notebook"]
    Article -->|depends_on| Earlier["Earlier articles"]
    Article --> Build["MyST HTML build"]
    Toc["myst.yml and bibliography"] --> Build
```

The article points to the original notebook and earlier articles. MyST uses the article, table of contents and bibliography to build the reader. The [publication map](../PUBLICATION-DISPOSITIONS.md) identifies which version to read for each source.

To audit a claim, start with its ledger entry. Follow the passage link to see exactly what was said. Then check which kind of evidence the entry actually cites.

```mermaid
flowchart LR
    Ledger["Claim ledger"] -->|passage and anchor| Article["Article"]
    Ledger -->|source revision| Notebook["Notebook"]
    Ledger -->|formal evidence| Lean["Theorem Library proof"]
    Ledger -->|package identity| Package["Compiler record"]
```

- **Follow the argument.** The [dependency map](article-dependencies.md) explains why both 006 and [007](../articles/007-derive-before-training.md) follow 005. Article 007 asks a mathematical question about normalization. The [formal checkpoint](../reference/formal-methods/checkpoints.md#lib-sph-002--frm-000020--normalization-derivative-anisotropy) links to [Theorem Library](https://github.com/pH34r-pH/theorem-library). The proof concerns a local derivative and leaves the training comparison open.
- **Inspect a package.** The [later Muon comparison](../articles/005-unit-hypersphere-anomaly.md#later-muon-comparison) in 005 links to a [specific Experiment Compiler record](https://github.com/pH34r-pH/experiment-compiler/blob/a471d390a81193324098abb1fc85324c7f0f894c/docs/real-study-walkthrough.md). It compares optimizers and records a mixed conclusion. Its package cannot fill the missing evidence for the earlier architecture comparison.
- **Read in time order.** The [chronology](../CHRONOLOGY.md) distinguishes research dates from publication dates. The [evidence guide](../reference/reading-evidence.md) explains review, disclosure and replay limits.

## Check the local sources

Run from the repository root with Python 3.12. The first command needs only the standard library.

```sh
python scripts/validate_publication.py
```

The [validator](../scripts/validate_publication.py) returns JSON with schema `research-notes-publication-validation/v2`, counts of articles and notebooks, claim coverage and a source digest. A successful check can include `unverifiedEmpiricalClaims`. It checks local structure and references without running notebook cells or independently reproducing experiments.

To check the packaged experiment references, use a Git checkout and install the [CI dependency](../.github/workflows/publication-validation.yml) in a virtual environment.

```sh
python -m pip install PyYAML==6.0.3
python scripts/check_compiler_candidate.py --notes-revision "$(git rev-parse HEAD)" --source-only
```

Expect `scope` to be `source-references-only` and the entry for 005 to identify `historical-muon-optimizer-comparison`. The command reads committed Git objects. If an edit appears in the first check and disappears in the second, compare your working files with `HEAD`. Checking a reciprocal link requires the [publication candidate inputs](compiler-candidate.md).

## Render the articles

Use Node.js 22 and npm from the repository root. The initial install and [pinned theme](../myst.yml) download need network access.

```sh
npm ci
npm run validate:articles
python -m http.server 8000 --bind 127.0.0.1 --directory _build/html
```

The [build script](../package.json) runs MyST in strict mode. The last command serves the generated pages locally. Open `http://127.0.0.1:8000/` and follow the first milestone link. Press Ctrl+C in the terminal to stop the preview.

If a page is missing, check the table of contents in [myst.yml](../myst.yml). For a theme error, verify that the pinned theme archive is reachable and that npm used the [lockfile](../package-lock.json). The notebook packages in [requirements.txt](../requirements.txt) are for running examples separately.

When sharing a result, include the article, the passage, its claim ID and any later qualification. [Contributing](../CONTRIBUTING.md) explains how to retain the earlier account when adding a correction.
