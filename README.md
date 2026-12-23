# Cognitive Radar

A research project investigating a peripheral intellectual information channel between humans and AI. The active conversation is the focus; background discovery surfaces candidates for deliberate human inspection. Nothing is silently added to a conversation.

## Status: RADAR-CR-02 — conditional proceed to labelled qualification

A local, bounded historical-reference retrieval proxy is complete. It does **not** validate intelligence augmentation or the visual interface. See [results](docs/results/radar-cr-02.md), [protocol](docs/research/radar-cr-02-protocol.md), [independent review](docs/research/independent-review-cr02.md), [concept](docs/concept.md), [hypotheses](docs/research-hypotheses.md), [claim boundaries](docs/research/claims-register.md), and [technology inventory](docs/research/technology-inventory.md).

## Reproduction

Python 3.11+; no third-party dependencies. Use a quiescent, authorised History SQLite archive. Read-only access is required; outputs contain only aggregate data and local row references. The experiment refuses journals/SHM and checks file metadata, but this is not a substitute for an atomic source snapshot.

```powershell
python -m unittest discover -s tests -v
python experiments/cr02.py --archive C:\Projects\history\var\history.sqlite
```

The local receipts under `experiments/local-results/` must not be committed or shared. The historical data, prompts and text remain local; no inference calls are made. The repository has no production service or UI.

## CR-02A — ready for human assessment

A guarded byte-verified snapshot and blinded 40-context assessment package are prepared locally. No human labels or utility results yet. See [CR-02A report](docs/results/radar-cr-02a.md), [frozen protocol](docs/research/radar-cr-02a-protocol.md), and [assessment guide](docs/research/cr02a-assessment-instructions.md). Private materials stay in ignored `experiments/local-results/`; do not commit them. No CR-03 or visual implementation until assessment gates are decided.

### Development-only assessor calibration

25 blinded findings in private `experiments/local-results/cr02a/calibration-v2/index.html`. See [calibration protocol](docs/research/cr02a-calibration-protocol.md) and [calibration readiness report](docs/results/cr02a-calibration.md). Human and local-AI labels pending; local gateway unavailable. No changes to held-out retrieval or label procedure.

### OpenCode assessor backend investigation

Exact model listed but Worker pricing unknown; qualification blocked before inference. See [integration report](docs/results/cr02a-opencode-assessor.md). `python -B experiments/cr02a_calibrate.py opencode-qualify` is synthetic-only; external historical runs remain blocked pending privacy and transport qualification, with the local path preserved.
