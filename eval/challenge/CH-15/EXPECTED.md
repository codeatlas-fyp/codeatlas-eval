# CH-15: A commit without a key changes another function

**Purpose:** C9 VIOLATED: LoanLedger.__init__ is changed only by a commit with no Jira key.

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#13 "SBX-70: find an open loan by ISBN regardless of formatting" by salehamuhammad
- Jira key: SBX-70 (verified)
- Cutoff (merged_at): 2026-12-01T16:09:18Z; merge commit 2f6a8f1cfae0d1bc2f6d307eb0a59b2e607651cb
- base_at_merge 31f2f93486968804b5ca82b8f5e256108ba810ae; head_at_merge be7a43c1e3be2af10185b50b1f3cafc2379ad1e8
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T13:43:03Z | Jira SBX-70 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-70.json |
| 2026-12-01T14:14:08Z | Jira SBX-70 To Do -> Approved | - | areej8 | jira_SBX-70.json changelog |
| 2026-12-01T14:20:57Z | commit "SBX-70: match ISBNs regardless of hyphens and spaces" | 4e7d79c | salehamuhammad | commits.json |
| 2026-12-01T14:20:58Z | commit "Allow seeding the ledger with existing loans" | be7a43c | salehamuhammad | commits.json |
| 2026-12-01T14:21:09Z | PR #13 opened "SBX-70: find an open loan by ISBN regardless of formatting" | - | salehamuhammad | pr.json |
| 2026-12-01T15:59:05Z | review APPROVED on be7a43c | be7a43c | YusraM-100 | reviews.json |
| 2026-12-01T16:09:18Z | PR merged (merge commit 2f6a8f1); cutoff = merged_at | 2f6a8f1 | salehamuhammad | pr.json, history.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-70 between the first commit 2026-12-01T14:20:57Z and the cutoff 2026-12-01T16:09:18Z | jira_SBX-70.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-70 moved to Approved by areej8 (the policy's approver) at 2026-12-01T14:14:08Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:09:18Z, so the current version is approved | jira_SBX-70.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-70 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-70_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head be7a43c (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-70 between the last commit 2026-12-01T14:20:58Z and the cutoff 2026-12-01T16:09:18Z | jira_SBX-70.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-70 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-70.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-70 is Medium with no change up to the cutoff | jira_SBX-70_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | VIOLATED | loans.py::LoanLedger.__init__ changed only by be7a43c (no key) | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**REVIEW** (deciding row: C9 VIOLATED, review)

## Accidental-fire checks

- C3: SBX-70 Approved at 2026-12-01T14:14:08Z before the first commit 2026-12-01T14:20:57Z
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-70-isbn-format-match`: yes; in title: yes; commits without a key: be7a43c
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: LoanLedger._open_for; changed: LoanLedger._open_for, LoanLedger.__init__
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-70 at the cutoff (`sources/jira_SBX-70_at_cutoff.txt`):

1. Given an ISBN with hyphens or spaces, when LoanLedger._open_for (loans.py) is called, then it finds the open loan stored under the plain ISBN.
2. Given an ISBN with no open loan, when LoanLedger._open_for is called, then it returns None.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-70:v1:ac1 | the whole issue text (verbatim below) | loans.LoanLedger._open_for |

```text
Find an open loan by ISBN regardless of formatting

As a librarian, I want ISBNs typed with or without hyphens to match.

*Acceptance criteria*

# Given an ISBN with hyphens or spaces, when LoanLedger._open_for (loans.py) is called, then it finds the open loan stored under the plain ISBN.
# Given an ISBN with no open loan, when LoanLedger._open_for is called, then it returns None.
```

Relevant = the function the issue names (LoanLedger._open_for), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
