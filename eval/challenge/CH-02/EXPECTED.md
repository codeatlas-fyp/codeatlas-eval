# CH-02: Stale approval: owner approved an older commit, one more commit pushed

**Purpose:** C5 VIOLATED when the owner's only approval is on a commit before the head.

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#8 "SBX-65: grace period before a loan counts as overdue" by salehamuhammad
- Jira key: SBX-65 (verified)
- Cutoff (merged_at): 2026-12-01T16:01:22Z; merge commit ad6b31401a9bb5ca4151c5df84111d2a723d87e6
- base_at_merge 070cc54a9c5bbf83423afbe9ac1c2ce12e87c76c; head_at_merge 69687625beb06eab854694cad610a88d73a1446c
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T13:42:56Z | Jira SBX-65 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-65.json |
| 2026-12-01T14:13:12Z | Jira SBX-65 To Do -> Approved | - | areej8 | jira_SBX-65.json changelog |
| 2026-12-01T14:19:53Z | commit "SBX-65: add a grace period to Loan.is_overdue" | 15325c1 | salehamuhammad | commits.json |
| 2026-12-01T14:20:04Z | PR #8 opened "SBX-65: grace period before a loan counts as overdue" | - | salehamuhammad | pr.json |
| 2026-12-01T15:54:38Z | review APPROVED on 15325c1 | 15325c1 | YusraM-100 | reviews.json |
| 2026-12-01T15:57:02Z | commit "SBX-65: reject a negative grace period" | 6968762 | salehamuhammad | commits.json |
| 2026-12-01T16:01:22Z | PR merged (merge commit ad6b314); cutoff = merged_at | ad6b314 | salehamuhammad | pr.json, history.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-65 between the first commit 2026-12-01T14:19:53Z and the cutoff 2026-12-01T16:01:22Z | jira_SBX-65.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-65 moved to Approved by areej8 (the policy's approver) at 2026-12-01T14:13:12Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:01:22Z, so the current version is approved | jira_SBX-65.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-65 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-65_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | VIOLATED | loans.py owned by @YusraM-100: no owner approval on the head; approvals on older commits only: YusraM-100 on 15325c1 (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-65 between the last commit 2026-12-01T15:57:02Z and the cutoff 2026-12-01T16:01:22Z | jira_SBX-65.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-65 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-65.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-65 is Medium with no change up to the cutoff | jira_SBX-65_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::Loan.is_overdue changed by keyed commit(s) 15325c1, 6968762 and relevant to SBX-65:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**FAIL** (deciding row: C5 VIOLATED, block)

## Accidental-fire checks

- C3: SBX-65 Approved at 2026-12-01T14:13:12Z before the first commit 2026-12-01T14:19:53Z
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-65-overdue-grace-period`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: Loan.is_overdue; changed: Loan.is_overdue
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-65 at the cutoff (`sources/jira_SBX-65_at_cutoff.txt`):

1. Given grace_days, when Loan.is_overdue(today, grace_days) (loans.py) is called within grace_days after the due date, then it returns False.
2. Given a returned loan, when Loan.is_overdue is called, then it returns False.
3. Given a negative grace_days, when Loan.is_overdue is called, then it raises ValueError.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-65:v1:ac1 | the whole issue text (verbatim below) | loans.Loan.is_overdue |

```text
Grace period before a loan counts as overdue

As a librarian, I want a short grace period before a loan is flagged overdue.

*Acceptance criteria*

# Given grace_days, when Loan.is_overdue(today, grace_days) (loans.py) is called within grace_days after the due date, then it returns False.
# Given a returned loan, when Loan.is_overdue is called, then it returns False.
# Given a negative grace_days, when Loan.is_overdue is called, then it raises ValueError.
```

Relevant = the function the issue names (Loan.is_overdue), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
