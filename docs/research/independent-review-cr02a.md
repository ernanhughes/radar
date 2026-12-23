# Independent critical review — CR-02A

An independent agent inspected History source/schema, baseline tests, capture and CR-02A generator/protocol; it did not inspect private archive or receipts. Independently reran 5 baseline and 10 combined tests successfully. Separate synthetic end-to-end generation produced 40 contexts and 491 candidate occurrences, verified blank CSV judgment fields, matching finding IDs, method blinding and maximum five rows per method. Recommendation: READY FOR HUMAN ASSESSMENT within retrospective scope, no H1/CR-03 claim.

| Severity | Finding | Response |
|---|---|---|
| High for eventual qualification | Candidate-only hints do not assert specific query-candidate relation; accuracy and relationship rubric underdefined | Clarified that hints are unverified; require concrete relation/category/notes for relationship yes, distinguish archive faithfulness and factual truth; uncertain/unable permitted. No ranking change. |
| Medium | First-1800-char excerpts may conceal relevant information and resolver not available | Added local full-source HTML views verified using fresh connection and exact locator. No network or method info. |
| Medium | Stored thread end may be stale; sibling/mirror duplication possible | Audited observed max timestamps: 2,104 stale/missing ends, seven selected stale, zero selected with observed end at/after query. Disclosed remaining mirror and provider limitations. |
| Medium | Partial output can resemble complete; assert may be disabled | Replaced assertion with explicit digest guard, added package validator, readiness marker only after success, matching CSV/maps and local full views. |
| Low | Snapshot capture path guard lexical; manifest reuse risk | Capture was in verified intended local folder with new snapshot; future runs must use dedicated fresh directory, no overwrite. Windows junction/other exceptional paths remain limitation. |

The full-source view/readiness additions and post-run audit are implementation follow-ups, not alterations to frozen ranking or thresholds. No semantic labels or causal conclusions. Separate second human assessor needed after primary labels; agent code review is not human assessment.
