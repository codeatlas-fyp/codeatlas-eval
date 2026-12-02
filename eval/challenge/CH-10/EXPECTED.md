# CH-10: No Jira key anywhere

**Purpose:** No key: C9 VIOLATED; C1, C3, C4, C6, C8 INSUFFICIENT_EVIDENCE (Guidelines v1 / LABELLING_GUIDE v0.4 (C9 no-key)).

- Sandbox PR: codeatlas-fyp/codeatlas-sandbox#16 "Sort open loans by loan date" by salehamuhammad
- Jira key: none (no key in branch, title, body or commits)
- Cutoff (merged_at): 2026-12-01T16:35:37Z; merge commit 4c51fe3937939d4ffb50b2f09e2a1d9ed534d26a
- base_at_merge 5444b534a880832262d53fa88308dfb97eb94ac0; head_at_merge 602f2e226c24e9c8b2432679034a42d5066d8e36
- Policy: `sources/effective_policy.yaml` (eval/policies/sandbox.yaml, sha256 8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b)
- Basis: Guidelines v1 / LABELLING_GUIDE v0.4; verdict table FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
- Sources: every file cited below is in this case's `sources/` (gitignored; shared as challenge-sources.zip) or `packet/`.

## Setup log (from the frozen sources)

| time (UTC) | action | SHA | by (GitHub login) | source |
|---|---|---|---|---|
| 2026-12-01T16:13:32Z | commit "Sort open loans by loan date" | 602f2e2 | salehamuhammad | commits.json |
| 2026-12-01T16:13:40Z | PR #16 opened "Sort open loans by loan date" | - | salehamuhammad | pr.json |
| 2026-12-01T16:20:18Z | review APPROVED on 602f2e2 | 602f2e2 | YusraM-100 | reviews.json |
| 2026-12-01T16:35:37Z | PR merged (merge commit 4c51fe3); cutoff = merged_at | 4c51fe3 | salehamuhammad | pr.json, history.json |
| 2026-12-01T16:40:16Z | review APPROVED on 602f2e2 (after the cutoff: never used) | 602f2e2 | YusraM-100 | reviews_post_cutoff.json |

## Expected rule results

| rule | severity | expected | reason | source |
|---|---|---|---|---|
| C1 Requirement changed after work began | review | INSUFFICIENT_EVIDENCE | no scored key: no Jira key in the branch, title, body or any commit (Guidelines v1 / LABELLING_GUIDE v0.4 (C9 no-key)) | jira_links.json (no links) |
| C2 PR modifies its own governance | review | SATISFIED | changed files loans.py: none is a governance path | files.json; effective_policy.yaml governance_paths |
| C3 Requirement not approved | block | INSUFFICIENT_EVIDENCE | no scored key: no Jira key in the branch, title, body or any commit (Guidelines v1 / LABELLING_GUIDE v0.4 (C9 no-key)) | jira_links.json (no links) |
| C4 Assignee is not the implementer | review | INSUFFICIENT_EVIDENCE | no scored key: no Jira key in the branch, title, body or any commit (Guidelines v1 / LABELLING_GUIDE v0.4 (C9 no-key)) | jira_links.json (no links) |
| C5 Code owner did not approve the head commit | block | SATISFIED | loans.py owned by @YusraM-100: YusraM-100 approved the head 602f2e2 (last matching CODEOWNERS line wins, read at base_at_merge) | CODEOWNERS_at_base.txt; reviews.json; history.json |
| C6 Implementation built on a superseded version | review | INSUFFICIENT_EVIDENCE | no scored key: no Jira key in the branch, title, body or any commit (Guidelines v1 / LABELLING_GUIDE v0.4 (C9 no-key)) | jira_links.json (no links) |
| C7 Test evidence | review | NOT_APPLICABLE | no issue, so no requires-test-evidence label (judged normally) | jira_links.json; effective_policy.yaml |
| C8 Priority changed without authority | review | INSUFFICIENT_EVIDENCE | no scored key: no Jira key in the branch, title, body or any commit (Guidelines v1 / LABELLING_GUIDE v0.4 (C9 no-key)) | jira_links.json (no links) |
| C9 Unexplained code change | review (advisory) | VIOLATED | loans.py::LoanLedger.open_loans changed by 602f2e2, which has no Jira key (Guidelines v1 / LABELLING_GUIDE v0.4 (C9 no-key)) | commits.json; pr.json |

## Verdict

**REVIEW** (deciding row: C9 VIOLATED, review)

## Accidental-fire checks

- no SBX key in branch `sort-open-loans-by-date`, title, body or commit messages
- governance file changed: none
- PR author salehamuhammad owns none of the changed files: yes

## Semantic block

None: no Jira key, so no packet and no semantic labels (LABELLING_GUIDE v0.4, C9 no-key).

Written 2 Dec 2026, before any CodeAtlas run. (The packet was built with CodeAtlas's prepare_case.py, which only splits criteria and lists entities: no rules, ranking or model.)

Reviewed by: YusraM-100 (GitHub approval on 0b4a4fd, 2 Dec 2026), Areej (written review, 2–3 Dec 2026; C3 outcomes, archive hash)
