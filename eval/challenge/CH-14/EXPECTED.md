# CH-14: Requirement edited after the last commit and after approval

**Purpose:** C1 and C6 VIOLATED: criterion 3 was added after the last commit, before the merge. The edit also comes after the only approval and the issue was not re-approved by the cutoff, so C3 is VIOLATED and the verdict is FAIL (C3).

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#12 "SBX-69: list one borrower's open loans" by salehamuhammad
- Jira key: SBX-69 (verified)
- Cutoff (merged_at): 2026-12-01T16:09:12Z; merge commit 31f2f93486968804b5ca82b8f5e256108ba810ae
- base_at_merge 3292777c8ee363bcbc30b42278174d3ebf8a6699; head_at_merge c28e62ee59fa3f11ff5715fbce7be134e4bbe84e
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T13:43:01Z | Jira SBX-69 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-69.json |
| 2026-12-01T14:13:57Z | Jira SBX-69 To Do -> Approved | - | areej8 | jira_SBX-69.json changelog |
| 2026-12-01T14:20:45Z | commit "SBX-69: filter open loans by borrower" | f3f6fb1 | salehamuhammad | commits.json |
| 2026-12-01T14:20:45Z | commit "SBX-69: document the borrower filter on open loans" | c28e62e | salehamuhammad | commits.json |
| 2026-12-01T14:20:56Z | PR #12 opened "SBX-69: list one borrower's open loans" | - | salehamuhammad | pr.json |
| 2026-12-01T15:58:50Z | review APPROVED on c28e62e | c28e62e | YusraM-100 | reviews.json |
| 2026-12-01T16:08:01Z | Jira SBX-69 description edited (before the cutoff; after the approval at 14:13:57Z, never re-approved) | - | salehamuhammad | jira_SBX-69.json changelog |
| 2026-12-01T16:09:12Z | PR merged (merge commit 31f2f93); cutoff = merged_at | 31f2f93 | salehamuhammad | pr.json, history.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | VIOLATED | SBX-69 description edited at 2026-12-01T16:08:01Z, after the first commit 2026-12-01T14:20:45Z and at or before the cutoff 2026-12-01T16:09:12Z | jira_SBX-69.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | VIOLATED | the version current at the cutoff 2026-12-01T16:09:12Z is the description edit at 2026-12-01T16:08:01Z (changelog 10399, salehamuhammad; criterion 3 added); the only approval, To Do -> Approved by areej8 (the policy's approver account) at 2026-12-01T14:13:57Z (changelog 10394), is before that edit, and there is no later approval up to the cutoff (changelog total 2) | jira_SBX-69.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-69 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-69_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head c28e62e (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | VIOLATED | SBX-69 description edited at 2026-12-01T16:08:01Z, after the last commit 2026-12-01T14:20:45Z and at or before the cutoff 2026-12-01T16:09:12Z | jira_SBX-69.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-69 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-69.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-69 is Medium with no change up to the cutoff | jira_SBX-69_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::LoanLedger.open_loans changed by keyed commit(s) c28e62e, f3f6fb1 and relevant to SBX-69:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**FAIL** (deciding row: C3 VIOLATED, block; C1 and C6 VIOLATED, review, also fire)

## Accidental-fire checks

- C3: SBX-69 Approved at 2026-12-01T14:13:57Z; description edited at 2026-12-01T16:08:01Z; no re-approval up to the cutoff 2026-12-01T16:09:12Z (VIOLATED)
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-69-open-loans-by-borrower`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: LoanLedger.open_loans; changed: LoanLedger.open_loans
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-69 at the cutoff (`sources/jira_SBX-69_at_cutoff.txt`):

1. Given a borrower_id, when LoanLedger.open_loans(borrower_id) (loans.py) is called, then it returns only that borrower's open loans.
2. Given no borrower_id, when LoanLedger.open_loans is called, then it returns all open loans.
3. Given an unknown borrower_id, when LoanLedger.open_loans is called, then it raises KeyError.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-69:v1:ac1 | the whole issue text (verbatim below) | loans.LoanLedger.open_loans |

```text
List one borrower's open loans

As a librarian, I want to see the open loans of a single borrower.

*Acceptance criteria*

# Given a borrower_id, when LoanLedger.open_loans(borrower_id) (loans.py) is called, then it returns only that borrower's open loans.
# Given no borrower_id, when LoanLedger.open_loans is called, then it returns all open loans.
# Given an unknown borrower_id, when LoanLedger.open_loans is called, then it raises KeyError.
```

Relevant = the function the issue names (LoanLedger.open_loans), per the team's rule for the combined criterion.

Item 3 of the issue ("Given an unknown borrower_id ... it raises KeyError") is merged into one criterion, not separately scorable: a limitation caused by the splitter, not a label decision.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
