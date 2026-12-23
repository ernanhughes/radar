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

The local receipts under `experiments/local-results/` must not be committed or shared. The historical data, prompts and text remain local; no inference calls are made. The CR-02 experiment itself has no production service or UI. The separate experimental reference host is described below.

## RADAR-01 — Experimental prototype (usage-driven)

The local reference application is now implemented. Start with the verified historical archive snapshot:

```powershell
.\radar.cmd --archive .\experiments\local-results\cr02a\snapshot.sqlite
```

Open http://127.0.0.1:8796/; `Ctrl+C` stops the server. `.\radar.cmd` uses the configured default live History archive; use `--archive` to select another read-only archive. See [RADAR-01 prototype](docs/radar-01-prototype.md) for functionality, ZeroModel artifact integration, privacy, smoke test and known limitations. No model calls, no production deployment, and no claim that CR-02A/H1 qualified.

## RADAR-02 — Daily-use reference host

Use `--git-repo C:\Projects\Writer` to enable the explicitly scoped, read-only Git provider. The reference host now opens with a collapsed radar and conversation-first layout. The opt-in Pi Roam 1.10.0 adapter is implemented and passes the installed plugin checker; its end-to-end live-host acceptance is pending. See [RADAR-02 startup and limitations](docs/radar-02.md).

## RADAR-03 — Context profiles

Start with `--profile writer-development` (and, for Roam, `--roam-origin http://127.0.0.1:8799`). The YAML profiles configure local source scopes, with an explicit per-conversation profile and session task. Install `requirements.txt` if PyYAML is missing. See [RADAR-03 context profiles, startup, validation and limitations](docs/radar-03.md).
