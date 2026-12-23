# CR-02A results — READY FOR HUMAN ASSESSMENT

## Scope

No intellectual usefulness ratings or outcomes yet. Historical availability not established; retrospective event-time reconstruction only. See [frozen protocol](../research/radar-cr-02a-protocol.md), [corpus manifest](../research/cr02a-corpus-manifest.md), [assessment instructions](../research/cr02a-assessment-instructions.md), [independent review](../research/independent-review-cr02a.md).

Remote baseline `c404c30a8c554c5eef68d91d26214f0f0c051057`; all 13 files matched byte-for-byte before edits; local HEAD initial and protected. Local baseline content verified without overwriting existing files/receipts. Branch and commit are blocked by explicit local .git write protection. No remote branch, publication or merge authorized/performed. CR-02 publication-status correction appended without changing pre-existing record.

## Sampling and findings

12,782 eligible messages, 1,532 distinct candidate query threads (decision 1,012; repeat/conflict 32; research 183; other 305). Sample 40 distinct contexts, balanced 10 per marker stratum; randomized thread-disjoint 10 development (159 candidate occurrences) / 30 held-out (504). Five queries have earlier exact-ID opportunity; 35 do not. Six query pools have exact normalized query copies; ten have near copies; all pools have at least one conflict/supersession marker, which does not establish actual relation. No verified ground-truth positive, supersession, contradiction or hard-negative labels: examiner must determine whether opportunities are genuinely useful. 663 pooled candidate occurrences across 40 contexts, 625 distinct source locators (including context sources); 48 context passages; 101 candidate occurrences preselected for independent second assessment. All emitted items checked against earlier event cutoff and fresh SQLite source resolution. Zero human labels.

| Arm | Emitted / 200 | Empty queries | Exact query copies | Near query copies including exact | Within-list near pairs |
|---|---:|---:|---:|---:|---:|
| Random | 200 | 0 | 0 | 0 | 0 |
| Recency | 200 | 0 | 3 | 7 | 14 |
| Lexical | 200 | 0 | 16 | 33 | 72 |
| Exact ID | 19 | 35 | 1 | 1 | 0 |
| Identifier-masked | 200 | 0 | 16 | 33 | 72 |
| Decision marker | 200 | 0 | 16 | 33 | 73 |
| Duplicate-controlled | 200 | 0 | 0 | 0 | 0 |

Duplicate-controlled lexical removes measured near-copy pairs by construction; whether it removes useful discoveries is unknown. Masking and ordinary lexical have equal aggregate duplicate results, not necessarily equal rankings. Exact ID abstains when no matching ID; no claim it is inferior in utility. Ranking elapsed seconds: random .022, recency .151, lexical 1.985, exact ID .018, masked 2.117, decision .188 and duplicate-controlled .012 (last two share lexical ranking computation). End-to-end generation 23.591 s; independent capture and full-source postprocessing extra. Zero inference requests or spend. Embedding/hybrid and ZeroModel arms unqualified and not attempted.

## Gate

30–50 contexts, frozen split and mapping, all candidate and contextual checks pass, private package and blank labels prepared. **READY FOR HUMAN ASSESSMENT** only. Utility, evidence truth, supported relationship, novelty, decision potential, misleading rate, assessor agreement and uncertainty metrics await labels. No H1 validation or CR-03 advance. All 663 candidates were ingested after query event; no historical availability or causal benefit guarantee.

## Verification

Baseline 5/5, combined 10/10 tests passed on independent rerun; separate synthetic end-to-end generation test by reviewer passed. Readiness validator confirms blank CSV rows, mapping/arm budgets, verified full record views and successfully sealed protocol/snapshot. Private path `experiments/local-results/cr02a/run01/assessment/index.html`. Do not upload. Review development split first, then hold-out; second assessor after primary labeling. No changes to historical source or other repos. See assessment rubric. To reproduce using a fresh ignored private snapshot folder, capture with `experiments/capture-cr02a.ps1`, run `python -B experiments/cr02a.py`, and `python -B experiments/prepare_cr02a_review.py`; inspect `READY.json` before assessing. Scripts refuse overwrite of snapshot/run data; preserve prior assessment folders and use new isolated run rather than re-running against existing labels. `python -B -m unittest discover -s tests -v`. Next assignment: complete human labels and independent secondary assessment, then score the frozen lists and decide under predeclared thresholds. No production code, Pi Roam or ZeroModel integration.
