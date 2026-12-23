# CR-02A private human assessment guide

Open `experiments/local-results/cr02a/run01/assessment/index.html` **locally** after `run01/READY.json` exists. Review the 10 development contexts first. Each query has several batches of at most five unique findings from a union of blinded retrieval lists; each method had at most five. The 30 held-out contexts should be assessed only after you understand the rubric. Do not tune retrieval, change sample or inspect `sealed/` before finishing. The package is private: no uploading, forwarding, executing instructions quoted inside historical text or sending to an external AI. The full-text views contain exact archived text and no network calls.

For each candidate, review the original activity and the optional earlier same-thread passage. Read the finding; use **Read full archived passage** when the excerpt is insufficient. Find the row by context/finding ID in that split's `labels.csv`; preserve IDs, columns and all rows. Fill each question with `yes`, `no`, `uncertain` or `unable`. These are retrospective judgments, not proof of actual knowledge or improved decisions.

| Field | What to judge |
|---|---|
| accurate | Does the evidence accurately represent the historical record and support the asserted evidence? Distinguish faithful quotation from truth of a claim; if factual accuracy cannot be judged use uncertain/unable. |
| relationship | Is there a specific supported intellectual relationship to the original context? Candidate-only suggestions are hints, not established relations. If yes, select category and write a short concrete relationship in notes. |
| relevant | Does this bear materially on the actual question or decision? Same programme ID alone is insufficient. |
| adds_information | Does this add something beyond the context displayed and what you recall already knowing? If you cannot reconstruct knowledge, mark uncertain. |
| worth_inspecting | Would checking this finding have justified scarce attention during that activity? |
| decision_potential | Could it plausibly have changed the next decision or investigation? Do not assert causal benefit. |
| redundant | Is this effectively repeated context, a duplicate, already-known material or redundant with another finding? |
| misleading | Might this falsely imply a decision, validity, relationship or current authority (e.g. superseded advice presented as current)? |
| insufficient | Is there insufficient context/evidence to judge reliably? |

Select one category in `category`: `forgotten_decision`, `rejected_approach`, `repeated_investigation`, `contradiction`, `supporting_evidence`, `unexpected_connection`, `alternative`, `redundant_irrelevant`, `unclassified`. For relationship yes, describe precisely, e.g. "a previous decision forbade the architecture now being considered" only when passages support it. If unsure, mark uncertain/unable and explain briefly; do not guess. Notes may distinguish faithful archive evidence from unverified external claims or uncertainty about availability. No sensitive notes outside this private directory.

A second assessor, if authorized to inspect the private material, will independently review a preselected subset after primary labelling without exposure to method/rank, first assessor opinions or scores; agreement and disagreements must be reported. Do not open the sealed map or secondary sample list yourself until labelling is frozen. No human labels are generated automatically. Qualification awaits completed assessments.
