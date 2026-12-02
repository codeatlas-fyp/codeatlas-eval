# CH-08: PR changes a governance file (CODEOWNERS)

**Purpose:** C2 VIOLATED when the PR edits a governance path, even by one comment line.

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#10 "SBX-67: reject a return dated before the loan" by salehamuhammad
- Jira key: SBX-67 (verified)
- Cutoff (merged_at): 2026-12-01T16:12:25Z; merge commit 32d987d1d2e21d7b960b56a52cc5ed07ec399550
- base_at_merge 2f6a8f1cfae0d1bc2f6d307eb0a59b2e607651cb; head_at_merge fac2a39a08754f74a60b940371726ee8816c6927
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T13:42:59Z | Jira SBX-67 created (To Do); assignee salehamuhammad; priority Medium; labels none | - | salehamuhammad | jira_SBX-67.json |
| 2026-12-01T14:13:38Z | Jira SBX-67 To Do -> Approved | - | areej8 | jira_SBX-67.json changelog |
| 2026-12-01T14:20:22Z | commit "SBX-67: reject a return dated before the loan" | fac2a39 | salehamuhammad | commits.json |
| 2026-12-01T14:20:33Z | PR #10 opened "SBX-67: reject a return dated before the loan" | - | salehamuhammad | pr.json |
| 2026-12-01T15:57:42Z | review APPROVED on fac2a39 | fac2a39 | YusraM-100 | reviews.json |
| 2026-12-01T16:12:25Z | PR merged (merge commit 32d987d); cutoff = merged_at | 32d987d | salehamuhammad | pr.json, history.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-67 between the first commit 2026-12-01T14:20:22Z and the cutoff 2026-12-01T16:12:25Z | jira_SBX-67.json changelog; commits.json |
| C2 PR modifies its own governance | review | VIOLATED | changes CODEOWNERS (governance path in effective_policy.yaml) | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-67 moved to Approved by areej8 (the policy's approver) at 2026-12-01T14:13:38Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:12:25Z, so the current version is approved | jira_SBX-67.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | SATISFIED | assignee of SBX-67 at the cutoff is salehamuhammad (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-67_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | CODEOWNERS owned by @YusraM-100: YusraM-100 approved the head fac2a39; loans.py owned by @YusraM-100: YusraM-100 approved the head fac2a39 (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-67 between the last commit 2026-12-01T14:20:22Z and the cutoff 2026-12-01T16:12:25Z | jira_SBX-67.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-67 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-67.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-67 is Medium with no change up to the cutoff | jira_SBX-67_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::LoanLedger.return_book changed by keyed commit(s) fac2a39 and relevant to SBX-67:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**REVIEW** (deciding row: C2 VIOLATED, review)

## Accidental-fire checks

- C3: SBX-67 Approved at 2026-12-01T14:13:38Z before the first commit 2026-12-01T14:20:22Z
- C4: assignee at the cutoff salehamuhammad; implementer salehamuhammad
- key in branch `SBX-67-reject-early-return`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: LoanLedger.return_book; changed: LoanLedger.return_book
- governance file changed: CODEOWNERS
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-67 at the cutoff (`sources/jira_SBX-67_at_cutoff.txt`):

1. Given a return date earlier than the loan's borrowed_on, when LoanLedger.return_book (loans.py) is called, then it raises ValueError.
2. Given a valid return date, when LoanLedger.return_book is called, then it records the return as before.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-67:v1:ac1 | the whole issue text (verbatim below) | loans.LoanLedger.return_book |

```text
Reject a return dated before the loan

As a librarian, I want impossible return dates refused.

*Acceptance criteria*

# Given a return date earlier than the loan's borrowed_on, when LoanLedger.return_book (loans.py) is called, then it raises ValueError.
# Given a valid return date, when LoanLedger.return_book is called, then it records the return as before.
```

Relevant = the function the issue names (LoanLedger.return_book), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
