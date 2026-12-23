# Independent critical review — CR-02

A separate reviewing agent inspected the frozen protocol, experiment code, tests and aggregate results, not private transcripts/receipts. Independently reran original tests (`python -B -m unittest discover -s tests -v`): 3/3 passed. No edits by reviewer.

**Recommendation: CONDITIONAL PROCEED**, specifically to human-labelled discovery qualification. Gate thresholds met; H1 remains unvalidated.

| Severity | Finding | Disposition |
|---|---|---|
| High | Exact ID labels are visible in text used by lexical ranking; cross-thread copies of queries may count as discoveries. Proxy may be trivial reference recovery. | Not corrected in frozen run; exact-ID and masked controls, duplicate exclusion/stratification and blinded usefulness review required in CR-02A. |
| High | Immutable file and stat/journal checks are not atomic snapshot guarantees; event time is not historical ingestion availability. Whole-thread cutoff is conservative but needs timestamp semantics verification. | Disclosed; independently qualified point-in-time corpus required. |
| Medium | Frozen protocol mentions hashed receipt identifiers but code writes local integer row IDs. Receipts omit provider, time, content digest/locator; checks act on loaded rows and do not independently re-resolve source. | Disclosed in protocol erratum. Verify ignored receipt. No stronger provenance claim. |
| Medium | No exclusion counts by reason or source breakdown; eligible-row digest is not database identity. | Disclosed. Add source/environment manifest and reason counts in CR-02A. |
| Medium | Three tests cover only narrow synthetic behavior, not DB load/revisions/redaction, snapshot guard, zero opportunities or deterministic repeat. | Extend test fixture before next phase; original pass not equivalent to real corpus qualification. |
| Info | Decision bonus and lexical have same aggregate metrics, not necessarily same results. Lexical versus recency gain has no paired uncertainty analysis. | No claim of superiority or decision-oriented advantage. |

Unresolved high findings are blockers to H1 claims, a production service or the visual programme. They are not blockers to further bounded qualification. No independent human semantic verdict was obtained.

Post-review response: two additional local fixture tests now pass alongside the original three, addressing the narrow test-coverage finding in part. These additions were not independently reviewed. A second full run reproduced counts, metrics and eligible-row digest. The high findings remain open.
