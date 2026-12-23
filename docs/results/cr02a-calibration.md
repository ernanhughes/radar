# CR-02A-CAL — waiting for independent assessments

## Readiness

Calibration-only amendment frozen before labels. A 25-candidate subset from the development union of 159, covering eight distinct contexts, has been selected and blinded. Seed 20261224; five near-copy controls, four each conflict-marker, decision-marker, strongest non-near lexical, weakest remaining lexical, and random candidates. These are selection proxies, not verified intellectual relationships. The original 40-context/663-candidate retrieval lists and held-out labels remain unchanged. No AI or human labels generated. A first unlabelled sample was superseded after correcting the non-near stratum predicate; documented explicitly in [calibration protocol](../research/cr02a-calibration-protocol.md). No tuning against labels.

Private current package: `experiments/local-results/cr02a/calibration-v2/index.html`. Contains offline single-finding navigation, full context and source, nine dimension choices, category (including calibration-only reusable implementation), concrete relationship notes, approximate page elapsed time, private export and resume. No network connections, no model labels, producing arm or selection stratum shown. Any unexported answers will be lost on close. Static JS syntax check passed; no independent browser interaction test performed. Local shared browser state not used.

## Human procedure

```powershell
cd C:\Projects\radar
Start-Process '.\experiments\local-results\cr02a\calibration-v2\index.html'
```

Use Save and next; skip if needed, or explicitly mark uncertain/unable. Export saved labels periodically. Save the downloaded `human-labels.json` **in the private `calibration-v2` directory**; resume from that file if needed. Avoid sharing the evidence or label file. Actual human judgments only. Earlier ingestion vs event time distinction preserved. Do not review the held-out split or the private sample strata before calibration is finished.

## Independent AI

Local gateway `127.0.0.1:7320` connection refused, both llama endpoints 8088/8080 and Worker 7317 health unavailable. No historical evidence transmitted, no external fallback, no paid calls. No automatic startup attempted because Local owns model lifecycle and its service runtime is outside the writable workspace. Owner can start the existing service in a separate terminal:

```powershell
cd C:\Projects\local
.\local.cmd serve
```

Then in Radar terminal:

```powershell
cd C:\Projects\radar
python -B experiments/cr02a_calibrate.py ai
```

Runner enforces loopback direct HTTP (no proxies/redirect/fallback), verifies Local service identity, bind and enabled model `inkling-2-mini`, uses synthetic schema probe with expected model identity before historical evidence. It reads only blinded input, never human labels, preserves attempt records and stops on failure. No successful integration/AI assessor qualification claimed. Model completion is bounded and local, no paid inference. Actual response identity may differ; stop rather than accept unknown route. Review AI outputs only after both label sets frozen.

## Evaluation and disposition

```powershell
python -B experiments/cr02a_calibrate.py compare
```

Comparison is blocked until both independently completed label files exist. It validates sample identity and per-item labels, reports exact/decisive per-dimension agreement and matrices, useful composite disagreements, near-copy proxy vs redundancy, durations and uncertainty. AI-only/human-only useful judgments are disagreements, not validated factual errors. Detailed disagreement IDs private; human adjudication is required to identify actual false/missed usefulness. Fixed calibration thresholds documented before labels. No substitute AI judgment approved; no held-out labels or H1/CR-03 changes.

Automated tests: 13/13 (10 baseline + 3 calibration), static JavaScript parse pass. No private content printed or transmitted. Remote main unchanged; local Git metadata protected, so isolated research branch and commit not performed. No publication. No modification of other repositories.

**Decision: WAITING FOR HUMAN AND LOCAL AI ASSESSMENTS.** No comparison or reliable-assessor claim. Next: owner assesses 25 findings, activates Local gateway, run independent AI assessments, then evaluate disagreements and gate before any remaining assessment. The calibration sample is purposive and not a statistical qualification dataset.
