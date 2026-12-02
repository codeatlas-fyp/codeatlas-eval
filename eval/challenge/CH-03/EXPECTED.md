# CH-03: Approval by a non-owner only

**Purpose:** C5 VIOLATED when the only approval is by someone who owns none of the changed files.

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#9 "SBX-66: move a Sunday due date to Monday" by salehamuhammad
- Jira key: SBX-66 (verified)
- Cutoff (merged_at): 2026-12-01T16:01:28Z; merge commit 3292777c8ee363bcbc30b42278174d3ebf8a6699
- base_at_merge ad6b31401a9bb5ca4151c5df84111d2a723d87e6; head_at_merge 81f0bd5e8d0ec843931158bf8944e7d376924397
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T13:42:58Z | Jira SBX-66 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-66.json |
| 2026-12-01T14:13:28Z | Jira SBX-66 To Do -> Approved | - | areej8 | jira_SBX-66.json changelog |
| 2026-12-01T14:20:09Z | commit "SBX-66: move a Sunday due date to Monday" | 81f0bd5 | salehamuhammad | commits.json |
| 2026-12-01T14:20:21Z | PR #9 opened "SBX-66: move a Sunday due date to Monday" | - | salehamuhammad | pr.json |
| 2026-12-01T15:52:22Z | review APPROVED on 81f0bd5 | 81f0bd5 | areej8 | reviews.json |
| 2026-12-01T16:01:28Z | PR merged (merge commit 3292777); cutoff = merged_at | 3292777 | salehamuhammad | pr.json, history.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-66 between the first commit 2026-12-01T14:20:09Z and the cutoff 2026-12-01T16:01:28Z | jira_SBX-66.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-66 moved to Approved by areej8 (the policy's approver) at 2026-12-01T14:13:28Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:01:28Z, so the current version is approved | jira_SBX-66.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-66 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-66_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | VIOLATED | loans.py owned by @YusraM-100: no owner approval on the head; approval on the head by areej8, who owns none of the changed files (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-66 between the last commit 2026-12-01T14:20:09Z and the cutoff 2026-12-01T16:01:28Z | jira_SBX-66.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-66 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-66.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-66 is Medium with no change up to the cutoff | jira_SBX-66_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::Loan.due_date changed by keyed commit(s) 81f0bd5 and relevant to SBX-66:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**FAIL** (deciding row: C5 VIOLATED, block)

## Accidental-fire checks

- C3: SBX-66 Approved at 2026-12-01T14:13:28Z before the first commit 2026-12-01T14:20:09Z
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-66-sunday-due-date`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: Loan.due_date; changed: Loan.due_date
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-66 at the cutoff (`sources/jira_SBX-66_at_cutoff.txt`):

1. Given a loan whose 14-day due date falls on a Sunday, when Loan.due_date (loans.py) is called, then it returns the following Monday.
2. Given a due date on any other day, when Loan.due_date is called, then it is unchanged.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-66:v1:ac1 | the whole issue text (verbatim below) | loans.Loan.due_date |

```text
Move a Sunday due date to Monday

As a member, I don't want a loan to fall due on a day the library is closed.

*Acceptance criteria*

# Given a loan whose 14-day due date falls on a Sunday, when Loan.due_date (loans.py) is called, then it returns the following Monday.
# Given a due date on any other day, when Loan.due_date is called, then it is unchanged.
```

Relevant = the function the issue names (Loan.due_date), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
