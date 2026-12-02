# CH-13: Requirement edited after the first commit, before the last

**Purpose:** C1 VIOLATED (edit after work began) while C6 stays SATISFIED (the last commit follows the edit). The edit also comes after the only approval and the issue was not re-approved by the cutoff, so C3 is VIOLATED and the verdict is FAIL (C3).

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#11 "SBX-68: limit open loans per borrower" by salehamuhammad
- Jira key: SBX-68 (verified)
- Cutoff (merged_at): 2026-12-01T16:12:32Z; merge commit 4ce4c7b9bf02d066dd2cc3f2849cc169384af808
- base_at_merge 32d987d1d2e21d7b960b56a52cc5ed07ec399550; head_at_merge 9140bfc2dd184bc5c1a0156fd8ed7ba41d21b8f7
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T13:43:00Z | Jira SBX-68 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-68.json |
| 2026-12-01T14:13:50Z | Jira SBX-68 To Do -> Approved | - | areej8 | jira_SBX-68.json changelog |
| 2026-12-01T14:20:33Z | commit "SBX-68: limit a borrower to 3 open loans" | 2531a84 | salehamuhammad | commits.json |
| 2026-12-01T14:20:44Z | PR #11 opened "SBX-68: limit open loans per borrower" | - | salehamuhammad | pr.json |
| 2026-12-01T14:30:26Z | Jira SBX-68 description edited (before the cutoff; after the approval at 14:13:50Z, never re-approved) | - | salehamuhammad | jira_SBX-68.json changelog |
| 2026-12-01T15:42:34Z | commit "SBX-68: raise the open-loan limit to 5" | 9140bfc | salehamuhammad | commits.json |
| 2026-12-01T15:57:59Z | review APPROVED on 9140bfc | 9140bfc | YusraM-100 | reviews.json |
| 2026-12-01T16:12:32Z | PR merged (merge commit 4ce4c7b); cutoff = merged_at | 4ce4c7b | salehamuhammad | pr.json, history.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | VIOLATED | SBX-68 description edited at 2026-12-01T14:30:26Z, after the first commit 2026-12-01T14:20:33Z and at or before the cutoff 2026-12-01T16:12:32Z | jira_SBX-68.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | VIOLATED | the version current at the cutoff 2026-12-01T16:12:32Z is the description edit at 2026-12-01T14:30:26Z (changelog 10398, salehamuhammad; "3 open loans" -> "5 open loans"); the only approval, To Do -> Approved by areej8 (the policy's approver account) at 2026-12-01T14:13:50Z (changelog 10393), is before that edit, and there is no later approval up to the cutoff (changelog total 2) | jira_SBX-68.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-68 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-68_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head 9140bfc (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | the edit at 2026-12-01T14:30:26Z is before the last commit 2026-12-01T15:42:34Z | jira_SBX-68.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-68 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-68.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-68 is Medium with no change up to the cutoff | jira_SBX-68_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::LoanLedger.borrow changed by keyed commit(s) 2531a84, 9140bfc and relevant to SBX-68:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**FAIL** (deciding row: C3 VIOLATED, block; C1 VIOLATED, review, also fires)

## Accidental-fire checks

- C3: SBX-68 Approved at 2026-12-01T14:13:50Z; description edited at 2026-12-01T14:30:26Z; no re-approval up to the cutoff 2026-12-01T16:12:32Z (VIOLATED)
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-68-open-loan-limit`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: LoanLedger.borrow; changed: LoanLedger.borrow
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-68 at the cutoff (`sources/jira_SBX-68_at_cutoff.txt`):

1. Given a borrower with 5 open loans, when LoanLedger.borrow (loans.py) is called, then it raises ValueError.
2. Given a borrower with fewer than 5 open loans, when LoanLedger.borrow is called, then it creates the loan as before.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-68:v1:ac1 | the whole issue text (verbatim below) | loans.LoanLedger.borrow |

```text
Limit open loans per borrower

As a librarian, I want a cap on how many books one borrower can hold.

*Acceptance criteria*

# Given a borrower with 5 open loans, when LoanLedger.borrow (loans.py) is called, then it raises ValueError.
# Given a borrower with fewer than 5 open loans, when LoanLedger.borrow is called, then it creates the loan as before.
```

Relevant = the function the issue names (LoanLedger.borrow), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
