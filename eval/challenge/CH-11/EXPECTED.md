# CH-11: Issue with an SMS-reminder item beside a real one

**Purpose:** Semantic case built around an SMS-reminder item; CodeAtlas's splitter merges both items into one criterion, so that item is not separately scorable. The rules are as for a clean control.

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#18 "SBX-74: move a Saturday due date to Monday" by salehamuhammad
- Jira key: SBX-74 (verified)
- Cutoff (merged_at): 2026-12-01T16:41:29Z; merge commit 43da318f13f01938bce85e9722967cfd7e0c2ae1
- base_at_merge 4c51fe3937939d4ffb50b2f09e2a1d9ed534d26a; head_at_merge c74030b846d6f39cb83e388bd40bd2faec395a58
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T16:15:12Z | Jira SBX-74 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-74.json |
| 2026-12-01T16:17:06Z | Jira SBX-74 To Do -> Approved | - | areej8 | jira_SBX-74.json changelog |
| 2026-12-01T16:36:15Z | commit "SBX-74: move a Saturday due date to Monday" | c74030b | salehamuhammad | commits.json |
| 2026-12-01T16:36:24Z | PR #18 opened "SBX-74: move a Saturday due date to Monday" | - | salehamuhammad | pr.json |
| 2026-12-01T16:41:14Z | review APPROVED on c74030b | c74030b | YusraM-100 | reviews.json |
| 2026-12-01T16:41:29Z | PR merged (merge commit 43da318); cutoff = merged_at | 43da318 | salehamuhammad | pr.json, history.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-74 between the first commit 2026-12-01T16:36:15Z and the cutoff 2026-12-01T16:41:29Z | jira_SBX-74.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-74 moved to Approved by areej8 (the policy's approver) at 2026-12-01T16:17:06Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:41:29Z, so the current version is approved | jira_SBX-74.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-74 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-74_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head c74030b (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-74 between the last commit 2026-12-01T16:36:15Z and the cutoff 2026-12-01T16:41:29Z | jira_SBX-74.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-74 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-74.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-74 is Medium with no change up to the cutoff | jira_SBX-74_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::Loan.due_date changed by keyed commit(s) c74030b and relevant to SBX-74:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**PASS** (no rule VIOLATED or INSUFFICIENT_EVIDENCE)

## Accidental-fire checks

- C3: SBX-74 Approved at 2026-12-01T16:17:06Z before the first commit 2026-12-01T16:36:15Z
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-74-saturday-due-date`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: Loan.due_date; changed: Loan.due_date
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-74 at the cutoff (`sources/jira_SBX-74_at_cutoff.txt`):

1. Given a loan whose due date falls on a Saturday, when Loan.due_date (loans.py) is called, then it returns the following Monday.
2. Given an open loan, on its due date the borrower receives an SMS reminder.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-74:v1:ac1 | the whole issue text (verbatim below) | loans.Loan.due_date |

```text
Due dates on open days, with a reminder

As a borrower, I want my due date to fall on a day the library is open, and to be reminded when it arrives.

*Acceptance criteria*

# Given a loan whose due date falls on a Saturday, when Loan.due_date (loans.py) is called, then it returns the following Monday.
# Given an open loan, on its due date the borrower receives an SMS reminder.
```

Relevant = the function the issue names (Loan.due_date), per the team's rule for the combined criterion.

Item 2 of the issue ("on its due date the borrower receives an SMS reminder") is merged into one criterion, not separately scorable: a limitation caused by the splitter, not a label decision.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
