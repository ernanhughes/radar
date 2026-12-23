# Technology inventory — 2026-12-23

Read-only inspection; no other repository changed. Repository names, HEADs, file/package paths below were observed. Runtime integration has not been qualified.

| Repository | HEAD | Observed interface/capability | Radar disposition |
|---|---|---|---|
| radar | eef5bd0 | Initial commit, README, Apache license, gitignore; initially clean main | New research files only |
| history | cedc8bd | `history/schema.sql`, provider adapters, normalized items/turns/threads, source snapshots, item revisions, objective/claim/evidence extraction, read-only reporting; `var/history.sqlite` present | Initial corpus; use exact source items, not retrospectively derived objectives as-of features |
| zeromodel | 84218d0 | `packages/artifacts`, `core`, `navigation`, `search`, `critic`, `trust`; package tests and claims audit | Representation candidate after labelled qualification; no integration now |
| writer | 8e8549bcd | `packages/writer-data/writer_data/services/research_source_service.py` expansion/import, `search_result_ranking_service.py` ranks title/snippet; separate `writer-ai` | Possible document provider; no verified History embedding index or narrow production API established |
| worker | c953f9f | README canonical `POST /v1/work`, `GET /health`, `GET /v1/work/:request_id`, versioned work contracts, free-first documented routing | Potential access to separately authorized local inference; do not assume free-first means private. No requests sent |
| stephanie | 18175a64 | Local-first research pipeline described; `stephanie/memory/chat_store.py`, `context_store.py`, `embedding_store.py`, `source_store.py`, `vpm_store.py` present | Potential context provider; schema/API authorization and local running state unqualified |

## ZeroModel evidence boundary

`docs/claims-audit.md` explicitly distinguishes synthetic validated search ranking, VPM inspection and receipt replay from semantic retrieval, automatic relation discovery or superiority over cosine. The critic claims are bounded to declared schemas and deterministic linear critic fixtures, not hallucination detection or general correctness. `packages/search/README.md` requires a frozen representation contract, measured relation-coordinate batch, fitting specification and identified artifact store. Search does not generate embeddings. Deterministic identities and provenance records do not establish external truth. Repository test files include `test_projection_and_ranking.py`, `test_readout_receipt_vpm_navigation.py`, `test_relation_contract.py` and `test_representation_contract.py`; these were inspected as inventory, not rerun. No valid Radar representation/coordinate dataset exists yet. The initial benchmark does not include ZeroModel. H6 needs a plain structured-data control plus equivalent candidate reference and replay tests.

## Pi and portability

Official documentation checked 2026-12-23:

- [Pi CLI](https://pi.dev/), [extension docs](https://docs.earendil.com/pi/latest/extensions), [terminal UI](https://docs.earendil.com/pi/latest/tui), [RPC](https://docs.earendil.com/pi/latest/rpc): extension registration, custom terminal widgets/overlays, events and JSON-line process integration. TUI features are not all available in RPC. The public [Pi repository](https://github.com/earendil-works/pi) is MIT-licensed. A local `pi.ps1` command was found but not run or modified.
- [Pi Roam](https://pi.dev/roam), [Roam documentation](https://docs.earendil.com/pi/latest/roam): alpha/open-source product with plugin apps, owner-installed plugins and shared/permission-aware state. A specific placement hook beside an existing conversation usage indicator is **unverified**; an independent plugin app or panel may be the first viable prototype. Exact package/license and extension API must be verified against a pinned release before adoption.
- [Pi Durable](https://pi.dev/durable), [Durable package docs](https://docs.earendil.com/pi/latest/durable): documented durable harness storage/checkpointing, multiple conversations and extensions, a potential asynchronous host. Not a qualified Radar scheduler. Verify package-specific license, retention, privacy and restart tests before adoption.

Keep discovery, policy and the snapshot contract separate from host adapters. Codex, Claude Code and OpenCode UI extension hooks are not presumed available. No prior `opencode-radar` code was used. No service or plugin installation attempted.
