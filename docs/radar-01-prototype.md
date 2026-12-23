# RADAR-01 — Experimental reference host

**Status: working prototype, not research qualification.** CR-02's reference-recovery gate and CR-02A's incomplete assessment remain unchanged. The owner paused calibration; no calibration was restarted, no model inference was performed, and no private evidence was exported.

## Start on Windows

From `C:\Projects\radar`:

```powershell
.\radar.cmd --archive .\experiments\local-results\cr02a\snapshot.sqlite
```

Open <http://127.0.0.1:8796/>. Ctrl+C stops the process. This command uses the existing real CR-02A archive snapshot (not its labels or retrieval outputs). For daily live archive reads, use ` .\radar.cmd ` (default `C:\Projects\history\var\history.sqlite`) or `--archive PATH`. The sandbox could not open the live History database in normal SQLite read-only mode; the snapshot worked. No silent fallback occurs. Change the ZeroModel checkout with `ZEROMODEL_ROOT`; port with `--port`. Python 3.11+ and the local ZeroModel core/artifacts packages and their existing dependencies are needed. No install or external service is required on the verified machine.

Example: record a turn about Cognitive Radar, ZeroModel, Workbench, Sidecar and context incorporation. The search runs asynchronously; the small radar and expanded panel resolve one canonical evidence snapshot. Click a point or list item, inspect full archived source and exact span, then select **Add to context**. Remove the attachment using its ×, copy the explicitly staged context into another host, or record the next local turn to incorporate it. No model is invoked. Feedback is append-only locally in ignored `radar-local/feedback.jsonl`, including explicit incorporation. Refresh preserves the browser session while the server runs; restart does not preserve conversations (a deliberate first-slice limitation).

## Existing implementations inspected

- Workbench `c838b9c`: `src/workbench/sidecar.py`, `service.py` (`sidecar_view`, `add_sidecar_finding_to_tray`), `context.py` (`Tray.add_note`, `remove`), and Sidecar bridge notes. No direct ZeroModel package dependency identified. Reused the semantics of session-bound independent observation, source-bound notes, stale rejection and explicit removable attachments, not the Workbench service or its dependencies.
- ZeroModel `84218d0`: `packages/artifacts` public `InMemoryArtifactStore`, `ArtifactRef`, `canonical_json_bytes`, and core content identities. The actual store constructs SHA-256 reference IDs; the client receives data decoded from the store's `resolve_canonical_bytes`. Radar's namespaced `radar.evidence.snapshot` is an application artifact, not a compiled ZeroModel VPM or a learnt representation. SVG uses the canonical state; no alternative artifact identity is invented.
- History `cedc8bd`: schema, read-only SQLite access pattern, `var/history.sqlite`; CR-02A exact message schema/filter, Jaccard, normalized hashes and duplicate logic reused. No archive or external repository edits. Worker `c953f9f` availability/routing documentation inspected; no inference route needed.
- Pi installed via `~/.pi/agent/bin/pi.ps1`, with `opencode-pi` and `pi-opencode-bridge` installed. Pi Roam's public page (<https://pi.dev/roam>) describes browser/desktop/server use, but no verified installed Roam UI plugin contract was identified. Pi Durable is unnecessary for two bounded local background workers. Host-independent evidence and retrieval modules make later integration feasible without inventing extension APIs.

## How the evidence state works

Each local conversation has a random identity and monotonically increasing turn revision. A new turn cancels older searches and immediately clears stale points. Search takes a read-only SQLite transaction, with a 15-second deadline and at most 3,000 newest matching rows from an eight-term prefilter. Only eligible user/final-assistant messages with valid raw hashes, valid timestamps, no redaction flags or recorded revisions are considered. At least two informative terms and Jaccard >= .025 are required. Suppress near-copies of the query, near-duplicates of prior selected findings and additional results from the same thread. Maximum five. This is a bounded baseline, not an exhaustive search, not an intellectual usefulness claim. Archive event time is not historical availability.

Snapshot includes conversation identity/revision, status, source type, exact normalized source and passage offsets, provider/thread/item and raw/text digests, event and ingestion times, actual Jaccard/shared terms, unexplained relationship labelled candidate, unknown confidence/usefulness, inspection and disposition, attachment state and display-policy version. Inspection and attachment actions are bound to the exact current snapshot reference. Attach and incorporate re-resolve the source row and compare the archived digests and span; changed evidence is refused. No arbitrary filesystem source access is exposed. Source text is rendered as text, not markup; loopback server requires exact Host and same-origin action header. Session state is memory-only (up to 16 sessions), private feedback does not contain evidence text. No external network or model calls. This is local single-user software, not a multi-user authentication/security product.

Radial distance encodes lexical overlap (closer = higher), angle derives from stable source identity, colour encodes source category, dimming marks defer. Both views use identical point geometry. Other categories are filterable legends only until corresponding sources are integrated. `--colors PATH` accepts a JSON mapping such as `{"history":"#62aaff","science":"#b694ff"}`. Empty, disabled, failed and searching states are distinct; stale actions fail and late search results are ignored.

## Verification

- 26 total automated unit tests passed (including earlier frozen-research tests and three focused prototype tests). `node --check radar_app/app.js` passed.
- Real archive snapshot search: five actual candidates in approximately 3.0 seconds; no source text exposed in test output.
- Chrome headless browser smoke via `python -B -m radar_app.smoke --archive experiments/local-results/cr02a/snapshot.sqlite` (set `PYTHONPATH` to ZeroModel `packages/core/src;packages/artifacts/src`): five actual historical candidates; expanded/collapsed navigation, source selection, attachment removal/re-addition, explicit incorporation, disabled discovery, no page errors. Synthetic fixture screenshot visually reviewed.
- Git branch creation refused by protected `.git` metadata, so changes remain uncommitted in the local working copy. No public push or merge. No private data is tracked.

## Next

Use this host in daily work first. RADAR-02 should connect an actual active host conversation and expand retrieval once usage demonstrates a need. RADAR-03 should implement a Pi Roam adapter only after its installed extension seam is verified. H1 remains unvalidated; further calibration is deferred. No claims of decision improvement.
