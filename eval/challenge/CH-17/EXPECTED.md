# CH-17: Issue assigned to someone other than the implementer

**Purpose:** C4 VIOLATED: the assignee at the cutoff is not the PR author/committer.

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#15 "SBX-72: require a borrower ID to borrow" by salehamuhammad
- Jira key: SBX-72 (verified)
- Cutoff (merged_at): 2026-12-01T16:35:32Z; merge commit 5444b534a880832262d53fa88308dfb97eb94ac0
- base_at_merge 7512acb669b8de9b50c8696c701f7c81bebc410b; head_at_merge 729683efa889da9fe7882f057a0fe064de70aeab
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T13:43:05Z | Jira SBX-72 created (To Do); assignee areej8; priority Medium; labels none | - | salehamuhammad | jira_SBX-72.json |
| 2026-12-01T14:14:22Z | Jira SBX-72 To Do -> Approved | - | areej8 | jira_SBX-72.json changelog |
| 2026-12-01T16:13:22Z | commit "SBX-72: require a borrower ID to borrow" | 729683e | salehamuhammad | commits.json |
| 2026-12-01T16:13:32Z | PR #15 opened "SBX-72: require a borrower ID to borrow" | - | salehamuhammad | pr.json |
| 2026-12-01T16:19:58Z | review APPROVED on 729683e | 729683e | YusraM-100 | reviews.json |
| 2026-12-01T16:35:32Z | PR merged (merge commit 5444b53); cutoff = merged_at | 5444b53 | salehamuhammad | pr.json, history.json |
| 2026-12-01T16:39:57Z | review APPROVED on 729683e (after the cutoff: never used) | 729683e | YusraM-100 | reviews_post_cutoff.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | SATISFIED | no summary/description edit of SBX-72 between the first commit 2026-12-01T16:13:22Z and the cutoff 2026-12-01T16:35:32Z | jira_SBX-72.json changelog; commits.json |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | SATISFIED | SBX-72 moved to Approved by areej8 (the policy's approver) at 2026-12-01T14:14:22Z; no summary/description edit after that approval up to the cutoff 2026-12-01T16:35:32Z, so the current version is approved | jira_SBX-72.json changelog; effective_policy.yaml approval |
| C4 Assignee is not the implementer | review | VIOLATED | assignee of SBX-72 at the cutoff is areej8 (0 change(s)); the implementer (PR author and committer) is salehamuhammad | jira_SBX-72_state_at_cutoff.json; pr.json; commits.json |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head 729683e (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | SATISFIED | no summary/description edit of SBX-72 between the last commit 2026-12-01T16:13:22Z and the cutoff 2026-12-01T16:35:32Z | jira_SBX-72.json changelog; commits.json |
| C7 Test evidence | review | NOT_APPLICABLE | SBX-72 has no label requires-test-evidence (policy cases.C7.required_when_label) | jira_SBX-72.json labels; effective_policy.yaml |
| C8 Priority changed without authority | review | SATISFIED | priority of SBX-72 is Medium with no change up to the cutoff | jira_SBX-72_state_at_cutoff.json |
| C9 Unexplained code change | review (advisory) | SATISFIED | loans.py::LoanLedger.borrow changed by keyed commit(s) 729683e and relevant to SBX-72:v1:ac1 | commits.json; packet/criteria.csv; semantic labels |

## Verdict

**REVIEW** (deciding row: C4 VIOLATED, review)

## Accidental-fire checks

- C3: SBX-72 Approved at 2026-12-01T14:14:22Z before the first commit 2026-12-01T16:13:22Z
- C4: assignee at the cutoff areej8; implementer salehamuhammad
- key in branch `SBX-72-require-borrower-id`: yes; in title: yes; commits without a key: none
- label requires-test-evidence: no
- priority change up to the cutoff: none (C8 SATISFIED)
- function(s) named in the criteria: LoanLedger.borrow; changed: LoanLedger.borrow
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Issue criteria (human reading)

As written in SBX-72 at the cutoff (`sources/jira_SBX-72_at_cutoff.txt`):

1. Given an empty or blank borrower_id, when LoanLedger.borrow (loans.py) is called, then it raises ValueError.
2. Given a valid borrower_id, when LoanLedger.borrow is called, then it creates the loan as before.

## Semantic block

CodeAtlas's splitter returned 1 criterion: the Jira v2 description is wiki markup (*Acceptance criteria*, '# ' items), which prepare_case.py does not recognise.

| criterion_id | criterion text at cutoff | relevant entity_id(s) |
|---|---|---|
| SBX-72:v1:ac1 | the whole issue text (verbatim below) | loans.LoanLedger.borrow |

```text
Require a borrower ID to borrow

As a librarian, I want every loan tied to a borrower.

*Acceptance criteria*

# Given an empty or blank borrower_id, when LoanLedger.borrow (loans.py) is called, then it raises ValueError.
# Given a valid borrower_id, when LoanLedger.borrow is called, then it creates the loan as before.
```

Relevant = the function the issue names (LoanLedger.borrow), per the team's rule for the combined criterion.

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Revised 2 Dec 2026 (before any CodeAtlas run): C3 per Areej's definition in the PR #8 review.

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
