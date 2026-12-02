# CH-06: Jira description edited after the merge (after the cutoff)

**Purpose:** C1 and C6 ignore a requirement edit made after the cutoff (merged_at).

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#17 "SBX-73: reject an overdue check dated before the loan" by salehamuhammad
- Jira key: SBX-73 (verified)
- Cutoff (merged_at): 2026-12-01T16:41:34Z; merge commit 6676da3a0a5ecdd9efe63c8619a86db9bbffd657
- base_at_merge 43da318f13f01938bce85e9722967cfd7e0c2ae1; head_at_merge 0750bd0aa0450687068dc2411039d4419d5db734
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T16:15:11Z | Jira SBX-73 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-73.json |
| 2026-12-01T16:16:59Z | Jira SBX-73 To Do -> Approved | - | areej8 | jira_SBX-73.json changelog |
| 2026-12-01T16:36:07Z | commit "SBX-73: reject an overdue check dated before the loan" | 0750bd0 | salehamuhammad | commits.json |
| 2026-12-01T16:36:16Z | PR #17 opened "SBX-73: reject an overdue check dated before the loan" | - | salehamuhammad | pr.json |
| 2026-12-01T16:41:00Z | review APPROVED on 0750bd0 | 0750bd0 | YusraM-100 | reviews.json |
| 2026-12-01T16:41:34Z | PR merged (merge commit 6676da3); cutoff = merged_at | 6676da3 | salehamuhammad | pr.json, history.json |
| 2026-12-01T16:44:47Z | Jira SBX-73 description edited (after the cutoff: ignored) | - | salehamuhammad | jira_SBX-73.json changelog |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-73 between the first commit 2026-12-01T16:36:07Z and the cutoff 2026-12-01T16:41:34Z; the description edit at 2026-12-01T16:44:47Z is after the cutoff 2026-12-01T16:41:34Z and is ignored | jira_SBX-73.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-73 moved to Approved by areej8 (the policy's approver) at 2026-12-01T16:16:59Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:41:34Z, so the current version is approved; the description edit at 2026-12-01T16:44:47Z is after the cutoff, so it is ignored | jira_SBX-73.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-73 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-73_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head 0750bd0 (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-73 between the last commit 2026-12-01T16:36:07Z and the cutoff 2026-12-01T16:41:34Z; the description edit at 2026-12-01T16:44:47Z is after the cutoff 2026-12-01T16:41:34Z and is ignored | jira_SBX-73.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-73 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-73.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-73 is Medium with no change up to the cutoff | jira_SBX-73_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::Loan.is_overdue changed by keyed commit(s) 0750bd0 and relevant to SBX-73:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**PASS** (no rule VIOLATED or INSUFFICIENT_EVIDENCE)

## Accidental-fire checks

- C3: SBX-73 Approved at 2026-12-01T16:16:59Z before the first commit 2026-12-01T16:36:07Z
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-73-overdue-before-loan`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: Loan.is_overdue; changed: Loan.is_overdue
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-73 at the cutoff (`sources/jira_SBX-73_at_cutoff.txt`):

1. Given a loan borrowed on a date D, when Loan.is_overdue (loans.py) is called with a today earlier than D, then it raises ValueError.
2. Given a today on or after the loan date, when Loan.is_overdue is called, then it returns the same result as before.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-73:v1:ac1 | the whole issue text (verbatim below) | loans.Loan.is_overdue |

```text
Reject an overdue check dated before the loan

As a librarian, I want an overdue check with a date before the loan started to be reported as an error, not silently answered.

*Acceptance criteria*

# Given a loan borrowed on a date D, when Loan.is_overdue (loans.py) is called with a today earlier than D, then it raises ValueError.
# Given a today on or after the loan date, when Loan.is_overdue is called, then it returns the same result as before.
```

Relevant = the function the issue names (Loan.is_overdue), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
