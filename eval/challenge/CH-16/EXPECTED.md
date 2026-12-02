# CH-16: Issue requires test evidence; PR changes no test

**Purpose:** C7 VIOLATED: the issue carries the label requires-test-evidence and no test file changed.

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#14 "SBX-71: accept a date-time as the return date" by salehamuhammad
- Jira key: SBX-71 (verified)
- Cutoff (merged_at): 2026-12-01T16:35:26Z; merge commit 7512acb669b8de9b50c8696c701f7c81bebc410b
- base_at_merge e5f49ac65405b9f95a9e09b9a2894b0d113c2ce4; head_at_merge 061e4289fbfac00083d6179fe3f805e2895706e1
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T13:43:04Z | Jira SBX-71 created (To Do); assignee salehamuhammad; priority Medium; labels requires-test-evidence | - | salehamuhammad | jira_SBX-71.json |
| 2026-12-01T14:14:15Z | Jira SBX-71 To Do -> Approved | - | areej8 | jira_SBX-71.json changelog |
| 2026-12-01T16:13:13Z | commit "SBX-71: accept a date-time as the return date" | 061e428 | salehamuhammad | commits.json |
| 2026-12-01T16:13:22Z | PR #14 opened "SBX-71: accept a date-time as the return date" | - | salehamuhammad | pr.json |
| 2026-12-01T16:19:18Z | review APPROVED on 061e428 | 061e428 | YusraM-100 | reviews.json |
| 2026-12-01T16:35:26Z | PR merged (merge commit 7512acb); cutoff = merged_at | 7512acb | salehamuhammad | pr.json, history.json |
| 2026-12-01T16:39:44Z | review APPROVED on 061e428 (after the cutoff: never used) | 061e428 | YusraM-100 | reviews_post_cutoff.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-71 between the first commit 2026-12-01T16:13:13Z and the cutoff 2026-12-01T16:35:26Z | jira_SBX-71.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-71 moved to Approved by areej8 (the policy's approver) at 2026-12-01T14:14:15Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:35:26Z, so the current version is approved | jira_SBX-71.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-71 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-71_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head 061e428 (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-71 between the last commit 2026-12-01T16:13:13Z and the cutoff 2026-12-01T16:35:26Z | jira_SBX-71.json changelog; commits.json |
| C7 Test evidence | review | VIOLATED | SBX-71 has label requires-test-evidence (policy cases.C7.required_when_label) and the PR changes no test file (files.json: loans.py) | jira_SBX-71.json labels; files.json; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-71 is Medium with no change up to the cutoff | jira_SBX-71_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::LoanLedger.return_book changed by keyed commit(s) 061e428 and relevant to SBX-71:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**REVIEW** (deciding row: C7 VIOLATED, review)

## Accidental-fire checks

- C3: SBX-71 Approved at 2026-12-01T14:14:15Z before the first commit 2026-12-01T16:13:13Z
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-71-return-datetime`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: yes
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: LoanLedger.return_book; changed: LoanLedger.return_book
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-71 at the cutoff (`sources/jira_SBX-71_at_cutoff.txt`):

1. Given a datetime as the return date, when LoanLedger.return_book (loans.py) is called, then it stores only its date part.
2. Given a date as the return date, when LoanLedger.return_book is called, then it behaves as before.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-71:v1:ac1 | the whole issue text (verbatim below) | loans.LoanLedger.return_book |

```text
Accept a date-time as the return date

As a librarian, I want the scanner's date-time accepted when a book is returned.

*Acceptance criteria*

# Given a datetime as the return date, when LoanLedger.return_book (loans.py) is called, then it stores only its date part.
# Given a date as the return date, when LoanLedger.return_book is called, then it behaves as before.
```

Relevant = the function the issue names (LoanLedger.return_book), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
