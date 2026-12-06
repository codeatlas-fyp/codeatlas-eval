# Challenge (sandbox) scoring, FYP-1, v1

CodeAtlas governance rules (C1–C9) and verdicts, run offline on the 13 frozen challenge cases (sandbox repository
`codeatlas-fyp/codeatlas-sandbox`, Jira project SBX) and compared with each case's written expected outcome
(`eval/challenge/<ID>/EXPECTED.md`, written and reviewed before any CodeAtlas run; PR #8). Measured only: no expected
outcome, label, policy, case or CodeAtlas code was changed. Machine-readable results are in
`eval/results/challenge_fyp1_v1/`, and the exact configuration and commands are in `RUN_CONFIG_challenge.md` there.

**Separate from the real-case baseline, never pooled.** These numbers are about constructed scenarios, each built to
test one rule in a controlled repository. They are not an estimate of performance on real projects, and they must
never be added to, averaged with or compared as one sample with `eval/results/governance_fyp1_v1.md`.

**CH-18-R is the demo rehearsal.** It was run and compared like the others but is reported separately (section 3) and
is not counted in any metric. The scored set is the other **12** cases.

**Read this first.** CodeAtlas ran with its frozen-case runner (`collect-frozen`, contract v4), which fixes the
outcome of C1, C3, C4, C6, C7, C8 and (here) C9 whatever the case evidence says (section 2). **Every one of the 76
rule mismatches is of that kind; no mismatch comes from the evidence.** The rules the frozen mode does not touch,
C2 and C5, agree on 12/12 cases each.

**CodeAtlas version.** This run used CodeAtlas **aefd533**, the demo SHA. It includes C9@4 (labelled semantic
suggestions; `C9LabelledSuggestions`, selected when the bundle's `c9_rule_version` is "4"), so every C9 result here
is **C9@4** (ruleset `…,C9@4` in every verdict). V1 ran bd13777, before C9@4, so C9 is not the same rule version in
the two reports.

## 0. Run configuration (summary)

| Item | Value |
|---|---|
| CodeAtlas commit | `aefd533ab3f4b5881516304301ba85ac2a6716f2` (demo SHA, `origin/integration/fyp1-verified`), exported with `git archive`. It includes C9@4 (PR #59), so **C9 here is C9@4**, not the C9 of V1 (bd13777) |
| codeatlas-eval | `feature/challenge-runs`, head `8de0c43` at the integrity checks and the run (PR #9's runner + PR #8's cases) |
| Challenge sources | `challenge-sources.zip` SHA-256 `12d90472005ad5b73cc1cac95e3c890358ba55a0cec02a7ee1fb835fd9301e50`, 179 files, 13 cases; `freeze_case.py --verify`: 13 OK |
| Command per case | `codeatlas collect-frozen --case eval/challenge/<ID> --repo-path eval/repos/sandbox --store <store>` (via `scripts/run_governance_cases.py --allow-challenge`) |
| Policy / cutoff | each case's frozen `sources/effective_policy.yaml` (`eval/policies/sandbox.yaml`, sha256 `8aa9103e…eec1b`); `decision_cutoff_utc` (PR merged_at) |
| Ruleset | `C1@1-frozen4, C2@1, C3@1-frozen4, C4@1-frozen4, C5@3, C6@1-frozen4, C7@0-stub-frozen4, C8@1-frozen4, C9@4` |
| Runs | 13/13 `status: ok` (second attempt; the first failed on a runner path bug, kept as `run.trial1.*`, see `RUN_CONFIG_challenge.md` §4) |
| Environment | Windows 11 Pro 10.0.26100; CodeAtlas Python 3.12.12 (the codeatlas-semantic venv, reused as in V1, nothing installed); scoring Python 3.14.3 |
| Scoring | `python scripts/score_challenge.py`; tests `tests/test_score_challenge.py`, `tests/test_run_governance_cases.py` |

## 1. Headline: expected vs actual (12 scored cases)

Cells: expected outcome, or `expected → actual` when they differ; (s) = structural mismatch (section 2).
SAT = SATISFIED, VIOL = VIOLATED, N/A = NOT_APPLICABLE, INSUF = INSUFFICIENT_EVIDENCE.

| case | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 | verdict | |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CH-01 | SAT → INSUF (s) | SAT | SAT → INSUF (s) | SAT → INSUF (s) | SAT | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | PASS → **REVIEW** | structural only |
| CH-02 | SAT → INSUF (s) | SAT | SAT → INSUF (s) | SAT → INSUF (s) | VIOL | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | FAIL | match |
| CH-03 | SAT → INSUF (s) | SAT | SAT → INSUF (s) | SAT → INSUF (s) | VIOL | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | FAIL | match |
| CH-06 | SAT → INSUF (s) | SAT | SAT → INSUF (s) | SAT → INSUF (s) | SAT | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | PASS → **REVIEW** | structural only |
| CH-08 | SAT → INSUF (s) | VIOL | SAT → INSUF (s) | SAT → INSUF (s) | SAT | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | REVIEW | match |
| CH-10 | INSUF | SAT | INSUF | INSUF | SAT | INSUF | N/A | INSUF | VIOL | REVIEW | match |
| CH-11 | SAT → INSUF (s) | SAT | SAT → INSUF (s) | SAT → INSUF (s) | SAT | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | PASS → **REVIEW** | structural only |
| CH-13 | VIOL → INSUF (s) | SAT | VIOL → INSUF (s) | SAT → INSUF (s) | SAT | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | FAIL → **REVIEW** | structural only |
| CH-14 | VIOL → INSUF (s) | SAT | VIOL → INSUF (s) | SAT → INSUF (s) | SAT | VIOL → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | FAIL → **REVIEW** | structural only |
| CH-15 | SAT → INSUF (s) | SAT | SAT → INSUF (s) | SAT → INSUF (s) | SAT | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | VIOL | REVIEW | match (C9 for a different reason, section 4) |
| CH-16 | SAT → INSUF (s) | SAT | SAT → INSUF (s) | SAT → INSUF (s) | SAT | SAT → INSUF (s) | VIOL → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | REVIEW | match, but decided by C9 (expected C7) |
| CH-17 | SAT → INSUF (s) | SAT | SAT → INSUF (s) | VIOL → INSUF (s) | SAT | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | REVIEW | match, but decided by C9 (expected C4) |

### Counts with 95% Wilson intervals (n = 12 cases per rule)

| rule | agreement | structural mismatches | evidence mismatches | agreement without structural mismatches |
|---|---|---|---|---|
| C1 | 1/12 = 0.083 [0.015, 0.354] | 11 | 0 | 1/1 = 1.000 [0.207, 1.000] |
| C2 | 12/12 = 1.000 [0.757, 1.000] | 0 | 0 | 12/12 = 1.000 [0.757, 1.000] |
| C3 | 1/12 = 0.083 [0.015, 0.354] | 11 | 0 | 1/1 = 1.000 [0.207, 1.000] |
| C4 | 1/12 = 0.083 [0.015, 0.354] | 11 | 0 | 1/1 = 1.000 [0.207, 1.000] |
| C5 | 12/12 = 1.000 [0.757, 1.000] | 0 | 0 | 12/12 = 1.000 [0.757, 1.000] |
| C6 | 1/12 = 0.083 [0.015, 0.354] | 11 | 0 | 1/1 = 1.000 [0.207, 1.000] |
| C7 | 1/12 = 0.083 [0.015, 0.354] | 11 | 0 | 1/1 = 1.000 [0.207, 1.000] |
| C8 | 1/12 = 0.083 [0.015, 0.354] | 11 | 0 | 1/1 = 1.000 [0.207, 1.000] |
| C9 | 2/12 = 0.167 [0.047, 0.448] | 10 | 0 | 2/2 = 1.000 [0.342, 1.000] |
| all rule-case pairs (descriptive; 9 per case, not independent) | 32/108 = 0.296 [0.218, 0.388] | 76 | 0 | 32/32 = 1.000 [0.893, 1.000] |

| verdict | value |
|---|---|
| agreement | **7/12 = 0.583 [0.320, 0.807]** |
| agreement with an overlapping deciding rule | 5/12 = 0.417 [0.193, 0.680] (CH-16 and CH-17 match only because the structural C9 gives REVIEW; CH-08 overlaps: expected C2, returned C2 and C9) |
| agreement with exactly the same deciding rules | 4/12 = 0.333 [0.138, 0.609] |
| mismatches, structural only | 5 (CH-01, CH-06, CH-11: PASS → REVIEW; CH-13, CH-14: FAIL → REVIEW) |
| mismatches including an evidence mismatch | 0 |
| agreement excluding structural-only cases | 7/7 = 1.000 [0.646, 1.000] |

The only agreements on C1, C3, C4, C6, C8 come from CH-10 (no Jira key: no cutoff snapshot, so the frozen wrapper
is not applied and the rules return INSUFFICIENT_EVIDENCE for "no work item", as expected). Rule confusion matrices:
`confusion_rules.csv`; verdict matrix: `confusion_verdict.csv`; every comparison with CodeAtlas's message:
`rule_comparisons.csv`.

## 2. Mismatches: all structural (frozen-v4 mode)

A mismatch is **structural** when CodeAtlas aefd533's frozen-v4 mode fixes the predicted outcome whatever the case
evidence says, and **evidence** otherwise. The scorer classifies each one from the rule's message and the bundle
summary (`structural_source` column). No verdict is recomputed.

| Mechanism | Rules | Mismatches | Source (CodeAtlas aefd533) |
|---|---|---|---|
| `FrozenCutoffRule` wraps the rule whenever the bundle has cutoff snapshots → always INSUFFICIENT_EVIDENCE, `required=True` ("historical workflow categories and approval identity are unavailable", "the cutoff snapshot does not establish the requirement's complete edit timeline", …) | C1, C3, C4, C6, C8 | 55 (11 each) | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45`, selected at `rules/__init__.py:54-58` |
| `FrozenTestEvidenceStub`: if the policy sets `C7.required_when_label` → INSUFFICIENT_EVIDENCE ("Historical requirement labels are unavailable in the frozen case.") | C7 | 11 | `src/codeatlas/evaluate/rules/c7_test_evidence.py:47-57`, selected at `rules/__init__.py:43` |
| Frozen v4 gives each key a cutoff snapshot and skips requirement versions, so there are no criteria and no semantic candidates; C9@4 condition (b) then flags every changed entity touched by a keyed commit | C9 | 10 | `src/codeatlas/pipeline.py:662-673` → `src/codeatlas/evaluate/rules/c9_unexplained_change.py:215-223` |

Consequences for the verdict: C9 VIOLATED (review) makes every keyed case at least REVIEW, so all three scored
PASS cases (CH-01, CH-06, CH-11) and the rehearsal become REVIEW. C3 cannot be VIOLATED, so the two C3 FAIL cases
(CH-13, CH-14) become REVIEW. The block rule C3 is INSUFFICIENT_EVIDENCE in every keyed case, but REVIEW outranks
UNKNOWN, so this never shows in the verdict. C5 (CODEOWNERS, approvals on the head) is not wrapped, and both C5 FAIL
cases (CH-02, CH-03) are FAIL as expected.

**Evidence mismatches: none.**

## 3. CH-18-R (demo rehearsal, not counted)

| case | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| CH-18-R | SAT → INSUF (s) | SAT | SAT → INSUF (s) | SAT → INSUF (s) | SAT | SAT → INSUF (s) | N/A → INSUF (s) | SAT → INSUF (s) | SAT → VIOL (s) | PASS → **REVIEW** (structural only) |

Same pattern as the scored PASS cases. The rehearsal's point, C3 PASS under Areej's definition after a
re-approval, cannot show in frozen-v4 mode, because C3 is always INSUFFICIENT_EVIDENCE there. Files:
`rehearsal_CH-18-R_rules.csv`, `rehearsal_CH-18-R_verdict.csv`.

## 4. Observations behind matching outcomes

- **CH-16, CH-17: verdict matches, deciding rule does not.** Expected REVIEW from C7 (CH-16) and C4 (CH-17). Both
  rules are forced to INSUFFICIENT_EVIDENCE, and REVIEW comes from the structural C9. These are counted as matches in
  the verdict agreement (7/12), but not in the deciding-rule overlap (5/12) or exact (4/12) figures.
- **CH-15: C9 VIOLATED as expected, but for a different reason.** See finding CF1 (section 5). Expected: condition
  (a), because `LoanLedger.__init__` is changed only by the unkeyed `be7a43c`. Actual: flagged only by the structural
  condition (b).
- **CH-08: verdict decided by C2 as expected**; the structural C9 also fires.

## 5. Findings

### CF1. Per-file commit attribution can hide a C9 violation (from CH-15; to review)

`pipeline.py:549` attributes every commit that touched a file to every changed entity in that file, so an entity
changed only by an unkeyed commit can count as touched by a keyed one. Once criteria exist, this can hide a C9
violation. It may also explain V1 limitation 14 (SP-06: 493 flagged entities vs 8): to review.

Evidence (CodeAtlas aefd533, `src/codeatlas/pipeline.py:549`: `commit_shas=touched.get(path, all_shas)`):

- In git, `be7a43c` ("Allow seeding the ledger with existing loans", no key) touches only `loans.py` lines 40-41
  (`LoanLedger.__init__`). The keyed `4e7d79c` ("SBX-70: …") touches only lines 61 and 63 (`LoanLedger._open_for`).
- In the CH-15 run, all three `changed` rows (`__init__` 40-41, `_open_for` 61, `_open_for` 63) list both commits.
- So C9@4 sees `__init__` as touched by a keyed commit, and condition (a) ("all commits had no work-item key") cannot
  fire. Here the entity is still flagged, but only through the structural condition (b), because frozen v4 gives no
  candidates. With criteria and candidates, `__init__` could be counted as explained by SBX-70, and the expected C9
  VIOLATED would be missed.
- V1 limitation 14 reports that in SP-06 every `changed` row lists the same 16 non-merge commits, all in one file.
  That is consistent with per-file attribution, but it has not been checked.

Not fixed: no CodeAtlas or eval code was changed for this. It concerns per-file attribution, not frozen v4, so it
also applies outside the frozen runner.

### Known runner issue (later fix)

- `scripts/run_governance_cases.py` records `"set": "scored"` for every non-dev case folder, including the challenge
  cases. It is kept as recorded in these `run.json` files. The challenge scorer does not read it, and it is noted
  in `RUN_CONFIG_challenge.md` §4. Fix later: record `"challenge"` for `eval/challenge/` folders.

### Errata for V1 (governance_fyp1_v1)

Two source references in V1 point at lines that do not exist at CodeAtlas bd13777: both files are 58 lines long.
The mechanisms V1 describes are correct, and only the line numbers are wrong. **V1's files were left unchanged**
(`eval/results/governance_fyp1_v1.md` §1 and its per-case table, and `scripts/score_governance.py`
`SRC_CUTOFF_RULE`, `SRC_C7_STUB`, which write them into `rule_comparisons.csv`).

| V1 reference (bd13777) | Correct reference (bd13777) | Checked with |
|---|---|---|
| `rules/__init__.py:87-91` (frozen wrapper selected) | `src/codeatlas/evaluate/rules/__init__.py:47-51` (`if frozen_cutoff:` … `FrozenCutoffRule(rule) if rule.case in {"C1", "C3", "C4", "C6", "C8"}`); the C7 stub is selected at `:38` | the exported bd13777 tree, `sed -n` |
| `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` (C7 stub) | `src/codeatlas/evaluate/rules/c7_test_evidence.py:47-57` (`FrozenTestEvidenceStub.check`, class at :42) | the exported bd13777 tree, `sed -n` |

`c7_test_evidence.py` is identical at bd13777 and aefd533, so the C7 lines are the same in both. `rules/__init__.py`
gained the C9@4 switch in aefd533, which moves the wrapper selection to `:54-58` (section 2).

## 6. Limitations

1. **Frozen-v4 mode dominates.** Six of nine rules (C1, C3, C4, C6, C7, C8) and C9 (through the missing criteria)
   cannot reach the outcome the scenarios were built to test. The challenge set therefore measures C2 and C5 in
   this configuration, plus the absence of a key (CH-10). The scenarios for C1/C6 (CH-06, CH-13, CH-14), C3
   (CH-13, CH-14, CH-18-R), C4 (CH-17), C7 (CH-16) and semantic C9 (CH-11, CH-15) are not tested by this run.
2. **Splitter limitation (FINDINGS F1).** CodeAtlas's criteria splitter does not parse Jira wiki markup, so each
   sandbox issue is one criterion (CH-11's SMS item and CH-14's item 3 are merged, not separately scorable). In this
   run frozen v4 produced no criteria at all, so the semantic labels (`labels_semantic.csv`) were not exercised;
   F1 will apply as soon as criteria are produced.
3. **Small n.** 12 cases; one case per scenario for most rules. Wilson intervals are wide (a 12/12 rule has a lower
   bound of 0.757). The rule-case pairs are not independent, so the pooled 32/108 is descriptive only.
4. **Constructed data.** The scenarios were built to fire one rule each, by the same team that wrote the expected
   outcomes (reviewed by Yusra and Areej before the run). They are not a sample of real behaviour.
5. **Runner fix.** The first attempt failed for all 13 cases on a path bug in the runner. The fix maps folders
   through `eval/repos.json`, and a test shows that the V1 commands are unchanged. Same commit, policy and cutoff
   on both attempts (`RUN_CONFIG_challenge.md` §4).
6. **Environment.** aefd533 source on the existing b0a605b-locked venv, with nothing installed. Same argument as V1,
   and the lockfile is unchanged since bd13777 (`RUN_CONFIG_challenge.md` §3).

## 7. Files

`eval/results/challenge_fyp1_v1/`: `rule_comparisons.csv` (108 rows), `verdicts.csv` (12), `runs.csv` (13, incl.
CH-18-R), `confusion_rules.csv`, `confusion_verdict.csv`, `metrics.json`, `rehearsal_CH-18-R_*.csv`,
`RUN_CONFIG_challenge.md`, `integrity/` (archive hash and count, `--verify` output, eval head, pinned-SHA table,
runner output of both attempts). Run records: `eval/challenge/<ID>/run/run.json`, `run.log`, `run.trial1.*`.
