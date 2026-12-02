# CH-18-R: Demo rehearsal: approval states over time

**Purpose:** C3 and C5 change with time: unapproved issue, owner approval, stale approval after a push, re-approval.

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#19 "SBX-75: cap overdue days at one year" by salehamuhammad
- Jira key: SBX-75 (verified)
- Cutoff (merged_at): 2026-12-01T18:58:25Z; merge commit 2a0df15e2f1c7d744561c581fd58b444df483341
- base_at_merge 6676da3a0a5ecdd9efe63c8619a86db9bbffd657; head_at_merge 671aef1ebfa3adf59065d3513e954f69d2786f95
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T16:38:33Z | Jira SBX-75 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-75.json |
| 2026-12-01T16:40:42Z | commit "SBX-75: cap overdue days at 365" | 6ec0142 | salehamuhammad | commits.json |
| 2026-12-01T16:40:51Z | PR #19 opened "SBX-75: cap overdue days at one year" | - | salehamuhammad | pr.json |
| 2026-12-01T18:06:12Z | Jira SBX-75 To Do -> Approved | - | areej8 | jira_SBX-75.json changelog |
| 2026-12-01T18:17:30Z | review APPROVED on 6ec0142 | 6ec0142 | YusraM-100 | reviews.json |
| 2026-12-01T18:34:22Z | commit "SBX-75: name the overdue-day count before capping" | 671aef1 | salehamuhammad | commits.json |
| 2026-12-01T18:57:26Z | review APPROVED on 671aef1 | 671aef1 | YusraM-100 | reviews.json |
| 2026-12-01T18:58:25Z | PR merged (merge commit 2a0df15); cutoff = merged_at | 2a0df15 | salehamuhammad | pr.json, history.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-75 between the first commit 2026-12-01T16:40:42Z and the cutoff 2026-12-01T18:58:25Z | jira_SBX-75.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-75 moved To Do -> Approved by areej8 (the policy's approver account) at 2026-12-01T18:06:12Z (changelog 10406), at or before the cutoff 2026-12-01T18:58:25Z; no summary/description edit at any time (changelog total 1), so the approval covers the version current at the cutoff. Approval before the first commit (2026-12-01T16:40:42Z) is not required | jira_SBX-75.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-75 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-75_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head 671aef1 (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-75 between the last commit 2026-12-01T18:34:22Z and the cutoff 2026-12-01T18:58:25Z | jira_SBX-75.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-75 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-75.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-75 is Medium with no change up to the cutoff | jira_SBX-75_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::Loan.days_overdue changed by keyed commit(s) 671aef1, 6ec0142 and relevant to SBX-75:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**PASS** (no rule VIOLATED or INSUFFICIENT_EVIDENCE)

### Expected verdict by period (rehearsal)

| period (UTC) | state | expected |
|---|---|---|
| 16:40:42 - 18:06:12 | SBX-75 To Do; no review | FAIL (C3 not approved; C5 no owner approval) |
| 18:06:12 - 18:17:30 | SBX-75 Approved by areej8; no review | FAIL (C5: no owner approval) |
| 18:17:30 - 18:34:22 | YusraM-100 APPROVED head 6ec0142 | PASS |
| 18:34:22 - 18:57:26 | commit 671aef1 pushed; approval only on 6ec0142 | FAIL (C5 stale) |
| 18:57:26 - 18:58:25 (merge) | YusraM-100 APPROVED head 671aef1 | PASS |

The planned order was owner approval first, then the Jira approval; the issue was approved first (18:06:12Z), so no period had the owner approval in with C3 still open.

## Accidental-fire checks

- C3: SBX-75 Approved at 2026-12-01T18:06:12Z, after the first commit 2026-12-01T16:40:42Z and before the cutoff; no requirement edit (SATISFIED: approval before the first commit is not required)
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-75-cap-overdue-days`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: Loan.days_overdue; changed: Loan.days_overdue
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-75 at the cutoff (`sources/jira_SBX-75_at_cutoff.txt`):

1. Given a loan overdue by more than 365 days, when Loan.days_overdue (loans.py) is called, then it returns 365.
2. Given a loan overdue by 365 days or fewer, when Loan.days_overdue is called, then it returns the same result as before.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-75:v1:ac1 | the whole issue text (verbatim below) | loans.Loan.days_overdue |

```text
Cap overdue days at one year

As a librarian, I want the overdue-day count capped, so that very old loans don't produce absurd late fees.

*Acceptance criteria*

# Given a loan overdue by more than 365 days, when Loan.days_overdue (loans.py) is called, then it returns 365.
# Given a loan overdue by 365 days or fewer, when Loan.days_overdue is called, then it returns the same result as before.
```

Relevant = the function the issue names (Loan.days_overdue), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
