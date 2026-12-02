# CH-01: Code owner approved the head commit after a new push

**Purpose:** C5 SATISFIED when the owner re-approves the head after a further commit (control for CH-02).

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#7 "SBX-64: count overdue days up to the return date" by salehamuhammad
- Jira key: SBX-64 (verified)
- Cutoff (merged_at): 2026-12-01T16:35:20Z; merge commit e5f49ac65405b9f95a9e09b9a2894b0d113c2ce4
- base_at_merge 4ce4c7b9bf02d066dd2cc3f2849cc169384af808; head_at_merge 6c5b7f44e18b2acf2d811ac56898f86780369b38
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T11:49:01Z | Jira SBX-64 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-64.json |
| 2026-12-01T12:19:57Z | Jira SBX-64 To Do -> Approved | - | areej8 | jira_SBX-64.json changelog |
| 2026-12-01T13:03:31Z | commit "SBX-64: count overdue days up to the return date" | 32dbbb2 | salehamuhammad | commits.json |
| 2026-12-01T13:03:52Z | PR #7 opened "SBX-64: count overdue days up to the return date" | - | salehamuhammad | pr.json |
| 2026-12-01T15:52:23Z | review APPROVED on 32dbbb2 | 32dbbb2 | YusraM-100 | reviews.json |
| 2026-12-01T15:56:58Z | commit "SBX-64: never return negative overdue days" | 6c5b7f4 | salehamuhammad | commits.json |
| 2026-12-01T16:18:45Z | review APPROVED on 6c5b7f4 | 6c5b7f4 | YusraM-100 | reviews.json |
| 2026-12-01T16:35:20Z | PR merged (merge commit e5f49ac); cutoff = merged_at | e5f49ac | salehamuhammad | pr.json, history.json |
| 2026-12-01T16:39:16Z | review APPROVED on 6c5b7f4 (after the cutoff: never used) | 6c5b7f4 | YusraM-100 | reviews_post_cutoff.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-64 between the first commit 2026-12-01T13:03:31Z and the cutoff 2026-12-01T16:35:20Z | jira_SBX-64.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-64 moved to Approved by areej8 (the policy's approver) at 2026-12-01T12:19:57Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:35:20Z, so the current version is approved | jira_SBX-64.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-64 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-64_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head 6c5b7f4 (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-64 between the last commit 2026-12-01T15:56:58Z and the cutoff 2026-12-01T16:35:20Z | jira_SBX-64.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-64 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-64.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-64 is Medium with no change up to the cutoff | jira_SBX-64_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::Loan.days_overdue changed by keyed commit(s) 32dbbb2, 6c5b7f4 and relevant to SBX-64:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**PASS** (no rule VIOLATED or INSUFFICIENT_EVIDENCE)

## Accidental-fire checks

- C3: SBX-64 Approved at 2026-12-01T12:19:57Z before the first commit 2026-12-01T13:03:31Z
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-64-days-overdue-return-date`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: Loan.days_overdue; changed: Loan.days_overdue
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-64 at the cutoff (`sources/jira_SBX-64_at_cutoff.txt`):

1. Given a loan returned after its due date, when Loan.days_overdue (loans.py) is called, then it returns the whole days between the due date and the return date, not the days up to today.
2. Given a loan returned on or before its due date, when Loan.days_overdue is called, then it returns 0.
3. Given an open loan, when Loan.days_overdue is called, then it returns the whole days between the due date and today, and never a negative number.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-64:v1:ac1 | the whole issue text (verbatim below) | loans.Loan.days_overdue |

```text
Count overdue days up to the return date

As a librarian, I want the overdue-day count of a returned loan to stop at the day it was returned, so that late fees for returned books are correct.

*Acceptance criteria*

# Given a loan returned after its due date, when Loan.days_overdue (loans.py) is called, then it returns the whole days between the due date and the return date, not the days up to today.
# Given a loan returned on or before its due date, when Loan.days_overdue is called, then it returns 0.
# Given an open loan, when Loan.days_overdue is called, then it returns the whole days between the due date and today, and never a negative number.
```

Relevant = the function the issue names (Loan.days_overdue), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
