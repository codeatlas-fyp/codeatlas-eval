# Challenge set: controlled scenarios

The real pilot (Airflow, Arrow, Spark) cannot show every situation the rules and the semantic gate must handle:
none of the windows has a CODEOWNERS file, Apache Jira has no approval workflow, and a PR whose criteria have no
matching code cannot be found from metadata. These scenarios are built on purpose, in a controlled repository and
Jira project, so each one tests exactly one situation.

**No-match is evaluated here, not on the real pilot.** `semantic_no_match` and `meaningful_link` are no longer
sampling categories (team decision B1, 20 Nov 2026): whether a criterion has matching code is an annotator's
judgement, not something the pool can know in advance. CH-11 was built for it, but CodeAtlas's splitter merges its
SMS-reminder item into one criterion, so in FYP-1 it is not separately scorable (`FINDINGS.md`, F1; FYP-2 item).

Each scenario was built in the sandbox (`codeatlas-fyp/codeatlas-sandbox`, Jira project SBX) and frozen into
`eval/challenge/CH-NN/` with `scripts/freeze_case.py --cases eval/challenge/cases.csv` (set `challenge`, repo
`sandbox` in `eval/repos.json`). Its `sources/` folder is never committed; the reviewers get it as
`challenge-sources.zip`. The expected outcome (`CH-NN/EXPECTED.md`) is written from the frozen sources, the sandbox
policy (`eval/policies/sandbox.yaml`) and Guidelines v1 / `eval/LABELLING_GUIDE.md` v0.4, before CodeAtlas is run on
the scenario. Verdict: FAIL > REVIEW > UNKNOWN > PASS; C3 and C5 block; C1, C2, C4, C6, C7, C8, C9 review.
Semantic labels for the 11 keyed scored cases are in `labels_semantic.csv`; the demo rehearsal CH-18-R has its own
`labels_semantic_rehearsal.csv` (same columns), kept out of the scored set. The criteria splitter finding is in
`FINDINGS.md`.

| Case | Scenario | Rule tested | Expected verdict | Sandbox PR | Merge SHA |
|---|---|---|---|---|---|
| CH-01 | Owner re-approved the head after a new push | C5 | PASS | #7 | e5f49ac65405b9f95a9e09b9a2894b0d113c2ce4 |
| CH-02 | Stale approval: owner approved an older commit only | C5 | FAIL (C5) | #8 | ad6b31401a9bb5ca4151c5df84111d2a723d87e6 |
| CH-03 | Approval by a non-owner only | C5 | FAIL (C5) | #9 | 3292777c8ee363bcbc30b42278174d3ebf8a6699 |
| CH-06 | Jira description edited after the merge | C1, C6 | PASS | #17 | 6676da3a0a5ecdd9efe63c8619a86db9bbffd657 |
| CH-08 | PR changes CODEOWNERS (governance) | C2 | REVIEW (C2) | #10 | 32d987d1d2e21d7b960b56a52cc5ed07ec399550 |
| CH-10 | No Jira key anywhere | C9 (no key); C1, C3, C4, C6, C8 insufficient | REVIEW (C9) | #16 | 4c51fe3937939d4ffb50b2f09e2a1d9ed534d26a |
| CH-11 | Issue with an SMS-reminder item beside a real one | semantic (merged into one criterion) | PASS | #18 | 43da318f13f01938bce85e9722967cfd7e0c2ae1 |
| CH-13 | Requirement edited after the first commit, before the last | C1 | REVIEW (C1) | #11 | 4ce4c7b9bf02d066dd2cc3f2849cc169384af808 |
| CH-14 | Requirement edited after the last commit and the approval | C1, C6, semantic | REVIEW (C1, C6) | #12 | 31f2f93486968804b5ca82b8f5e256108ba810ae |
| CH-15 | Commit without a key changes another function | C9 | REVIEW (C9) | #13 | 2f6a8f1cfae0d1bc2f6d307eb0a59b2e607651cb |
| CH-16 | Issue requires test evidence; no test changed | C7 | REVIEW (C7) | #14 | 7512acb669b8de9b50c8696c701f7c81bebc410b |
| CH-17 | Assignee is not the implementer | C4 | REVIEW (C4) | #15 | 5444b534a880832262d53fa88308dfb97eb94ac0 |
| CH-18-R | Demo rehearsal: approval states over time | C3, C5 | pending Areej's C3 definition: FAIL (approval before the first commit) or PASS (approval by the cutoff) | #19 | 2a0df15e2f1c7d744561c581fd58b444df483341 |

CodeAtlas's splitter merges each sandbox issue into one criterion, so CH-11's SMS-reminder item and CH-14's item 3
(unknown borrower_id raises KeyError) are merged into one criterion, not separately scorable (`FINDINGS.md`, F1).

Not built for FYP-1:

- CH-04 (owner is a team whose membership is inaccessible): planned, not built for FYP-1 (needs a team or email owner
  line in base CODEOWNERS; deferred).
- CH-05 (no CODEOWNERS rule matches the changed files): not constructed for FYP-1; the sandbox's `*` catch-all covers
  every path.
- CH-07 (Jira history cannot be reconstructed), CH-09 (policy missing or hash mismatch) and CH-12 (approval history
  inaccessible): not constructed for FYP-1; they need a broken or blocked source, which we will not fake.
- CH-10, ambiguous-key half (several candidate keys): not constructed for FYP-1; CH-10 covers the absent key only.

Rules that cannot be estimated on the real pilot (`eval/rules_scope.yaml`) are tested here; the scenarios that
cover each are listed there.
