# RADAR-CR-02 results — 2026-12-23

## Decision: CONDITIONAL PROCEED (labelled discovery qualification only)

The predefined proxy gate is met: 40 queries (minimum 30), 26 opportunity-bearing (minimum 10), at least one retrieval method with opportunity hit rate >= 50%, and every emitted candidate passes the structural source/time predicates. This is **not** a gate to production, UI, ZeroModel integration or cognitive augmentation. H1 is unvalidated. Independent critical review agrees, with substantial caveats.

## Repository and data

Initially clean `main` at `eef5bd0`; other repository HEADs and actual interfaces recorded in the [inventory](../research/technology-inventory.md). This environment explicitly protects `.git` against writes, so branch creation and commit are not performed; the research deliverables remain working-tree changes. No merge, push, publish or deployment.

History archive observed: 4,914 threads; 630,635 items; 9,209 user messages and 7,682 final answers. Of these message rows, 12,782 pass the combined role, type, text length, timestamp, thread-update, redaction flag, hash and revision filters. 492 unique threads have a qualifying query. Query sampling does not depend on prior matches; 40 sampled, of which 26 have at least one earlier exact programme-identifier match (65%). Candidate pool sizes 1,597–12,413. No source text, identifiers from message content, or external provider IDs were exported. Local row IDs are in ignored receipt only. Separate filter reason counts and source-wise exclusions were not computed.

Archive size 4,136,808,448 bytes. Guarded immutable read followed failure of normal read-only SQLite access; no WAL/SHM/journal observed and file stat unchanged over the read. Eligible-row metadata identity SHA-256: `a999ce3efaa549e31227357bf987a0eb481e58fa3cd6edfa37b2c936fb121ecd` (not a full database checksum). Request-time availability is not established by present-day event timestamps, and no atomic snapshot seal or pre-run commit timestamp seal exists. See [protocol](../research/radar-cr-02-protocol.md).

## Results (proxy labels only)

| Method | Matches / 200 | P@5 fixed slots | Macro recall on 26 opportunities | Hit / 40 | Hit / 26 opportunities | Nonmatch of emitted | Structural checks passed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random | 0 | 0% | 0% | 0 | 0 | 100% | 200/200 |
| Recency | 56 | 28% | 15.43% | 17 | 17 | 72% | 200/200 |
| Lexical Jaccard | 72 | 36% | 23.34% | 21 | 21 | 64% | 200/200 |
| Decision-marker bonus | 72 | 36% | 23.34% | 21 | 21 | 64% | 200/200 |

No method had zero-result queries or unfilled slots in this sample. Lexical hit rates: 52.5% overall, 80.77% on opportunity-bearing queries. Recency: 42.5% overall, 65.38% conditional. The 4-hit difference is descriptive, not an independently established significant improvement. Equal aggregate numbers for the decision proxy don't establish equal ranked lists. A nonmatch is not necessarily irrelevant or false evidence, and a match is not necessarily useful. Actual precision/recall for intellectual discoveries, source-passage validity, user novelty, decision impact, redundancy, abstention calibration and false-positive rates are unmeasured.

Load 2.744 s, ranking 3.566 s on the execution host. Inference requests 0; inference expenditure $0. No external provider or paid inference used. Raw History content processed only inside local Python. No verified reusable embedding/hybrid index for this corpus was found; no relation-specific readout prerequisites. No such comparisons executed.

## Verification

3 original synthetic tests passed both implementation and independent reviewer runs: strict earlier cutoff/cross-thread exclusion and deduplication, sampling without conditioning on a positive, abstention/fixed-slot precision. See `tests/test_cr02.py`. Exact commands:

```powershell
python -m unittest discover -s tests -v
python experiments/cr02.py --archive C:\Projects\history\var\history.sqlite
git status --short
git check-ignore experiments/local-results/cr02-receipts.json
```

The receipt is local only and references rows, not their content. Protocol drafting preceded execution, but neither a commit-timestamp seal nor independent label set is available.

## Next assignment: RADAR-CR-02A — discovery qualification

Build a verified quiescent snapshot with source timestamp semantics, source-specific availability and provenance; freeze a human-labelled sample of earlier candidate opportunities (not conditioned on identifier match). Distinguish duplicate copies, relevance, evidence accuracy, usefulness, novelty, decision impact and contradictory evidence. Use blind review where possible. Exact-ID retrieval, identifier-masked retrieval, near-duplicate controls, lexical, recency and random are mandatory. Add authorized frozen embeddings/hybrid only if feasible. Include negative/no-opportunity queries, independent source re-resolution, paired results and uncertainty. Use explicit usefulness labels and a fixed display budget; preregister thresholds before held-out inspection. Stop if review is impossible without disclosing private records. Do not start CR-03 or a visual prototype merely because the CR-02 proxy threshold passed.

### Post-review fixture correction and repeat

Added `tests/test_archive_fixture.py` covering database filter behavior (redactions, revisions, invalid time, non-message/empty/NULL text), journal guard, deterministic repeat and zero-opportunity/zero-result handling. All **5/5** tests passed after this addition; the independent reviewer had verified the original 3 only. Full archive rerun reproduced all retrieval counts, metrics and eligible-row identity digest exactly (load 2.617 s, rank 3.602 s). No ranking or gate changes. Atomic snapshot and independently verified event availability remain unresolved.

### Publication-status correction (2026-12-23)

The preceding repository-status paragraph records the state during CR-02 execution. Subsequently the owner authorized publication, and remote `main` was updated to commit `c404c30a8c554c5eef68d91d26214f0f0c051057` through GitHub. All 13 changed files were independently compared byte-for-byte to the local working copy at the beginning of CR-02A. Local Git metadata remains protected; the local HEAD still points to the initial commit. The frozen experiment results and interpretation above are unchanged.
