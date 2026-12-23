# RADAR-CR-02 protocol (frozen before ranked results)

## Question and bounds

Can existing historical messages recover earlier explicit programme references? This is a feasibility **proxy**, not a test of intellectual usefulness, novelty, reasoning or decision improvement. No semantic ground truth is currently available. The only positive label is an exact shared programme-like identifier, not a relevance judgement. We report the proxy even if it is weak; do not treat it as H1 confirmation.

## Inputs and selection

Use History's existing SQLite archive, no ingestion or updates. Open immutable only with no WAL/journal/SHM and unchanged file metadata before/after; this is a guarded best-effort snapshot, not an atomic snapshot. Exclude missing timestamps, secret-flagged items, actual recorded item revisions, empty text, non-user and non-final-answer messages. Use source item timestamps and conservative whole-thread `updated_at_ms < query.created_at_ms` for candidate threads; exclude same thread. This reconstructs event time, not historical ingestion availability. No titles, objectives derived later, future snippets, or current repository state enter scoring. Require candidate item timestamp strictly earlier than cutoff. No raw text or external IDs leave the local process. Hash identifiers in ignored local receipts; do not claim cryptographic validation of source authenticity.

Select at most 40 unique query threads: earliest eligible user message with a programme-like ID (uppercase dashed tokens, at least one numeric suffix) and 40–4000 characters; deterministic seeded sample from all such threads, no selection on presence of a positive. Include queries without any matching earlier candidate. Decision-bearing status is *not established* by this sampling rule. Report count, exclusions and opportunity coverage. Candidate messages are user/final-answer items up to 12,000 characters, same-project restriction not imposed. Deduplicate identical content hash within each eligible pool, retaining latest item (ties by ID). Candidate source references are local DB row IDs in ignored receipt only, not text.

## Comparison (budget k=5)

- Random: seeded per query; all eligible candidates.
- Recency: descending source item creation time.
- Lexical: lower-case word-token set Jaccard similarity, abstain on zero overlap.
- Decision-oriented proxy: lexical similarity plus a small fixed bonus proportional to lexical relevance for candidate text containing a decision marker (approved, rejected, decided, blocked, superseded, must not, do not); abstain at zero overlap. This is a deliberately bounded heuristic, not semantic relationship scoring.

Baseline ranking does not use proxy label explicitly. Lexical overlap may nevertheless favour shared identifier text; note this coupling. No embedding or hybrid arm absent a verified historical representation interface; no ZeroModel arm absent measured relation coordinates and frozen representations. No fitting or tuning against these queries.

Evaluate precision at 5 (fixed slots, including abstentions), recall where positives exist, hit rate (all and opportunity-bearing queries), proxy false discoveries (nonmatches, not actual falsehoods), abstention/underfilled slots, source/cutoff checks, performance time and zero inference expenditure. Macro average per query. Count label-positive opportunities, not true recall. A valid row and cutoff are structural provenance only. Record per-query aggregate counts and local item references for inspection; no raw content in version-controlled reports. No human judgement or model inference.

## Gate fixed in advance

PROCEED with interface research only if independently judged useful discovery is demonstrated, which this proxy cannot establish. CONDITIONAL PROCEED to a **human-labelled discovery qualification** if there are at least 30 queries and at least 10 positive-opportunity queries, at least one retrieval method has positive-opportunity hit rate >= 0.50 and all emitted candidate references pass time/source checks. REDIRECT if reliable labels show a narrower problem preferable; STOP if no viable corpus or no useful results after adequate independent evaluation. If thresholds fail or labels remain insufficient, report blocked/conditional evidence without upgrading H1. Independent review must assess the protocol and results, with no private transcript transfer.

## Post-run erratum (does not change frozen ranking or thresholds)

Implementation retained plain integer database row IDs in the ignored local receipt, rather than hashing IDs as initially stated. No message text or identifiers extracted from text were persisted or sent. The printed SHA-256 covers selected eligible-row metadata, not the database bytes. Source checks are structural, not independent source re-resolution. The protocol was written before ranking but is not independently timestamp-sealed. These differences are limitations, not grounds for upgrading claims.
