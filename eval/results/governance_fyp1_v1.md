# Governance scoring, FYP-1, v1

CodeAtlas governance rules (C1–C9) and overall verdicts, run offline on the frozen real cases and scored against
the locked adjudicated reference (tag `silver-reference-fyp1-v1`, commit 20273e6). Measured only: no label,
policy, threshold, ranking or CodeAtlas code was changed. Machine-readable results are in
`eval/results/governance_fyp1_v1/`, and the exact commands are in `eval/results/governance_fyp1_v1/RUN_CONFIG.md`.

**Reference rules.** The reference is `adjudicated.yaml` `final`, with the two `eval/scoring_rules.md` rules applied:
`created_text_only` (0 keys affected) and "a case with no scored key" (SP-03, SP-04: C1, C3, C4, C6, C8 and C9 become
INSUFFICIENT_EVIDENCE). The second rule conflicts with the labelling guide, which makes a no-key PR's C9 VIOLATED. So every number it
changes is followed by a sensitivity value computed against the reference **as adjudicated** (section 4).

**Read this first.** CodeAtlas ran with its frozen-case runner (`collect-frozen`, contract v4). In that mode,
several outcomes are fixed by the code whatever the case evidence says (section 1). Most disagreement below comes
from that, not from the evidence. **18 of the 28 scored cases ran. The other 10 were refused by the runner's evidence checks
(section 7)**, which leaves Arrow with 3 of 9 cases.

## 0. Run configuration (summary)

| Item | Value |
|---|---|
| CodeAtlas commit | `bd137772c1a682c3d917a8dd431364acb67fa4e8` (`origin/integration/fyp1-verified`), exported with `git archive` |
| Packets built with | `b0a605bf1095e9fcdaebf58a025d51749c64fe05`. It has no frozen-case runner; ranking, criteria splitting and entity extraction are identical to bd13777 (`RUN_CONFIG.md` §2) |
| Command per case | `codeatlas collect-frozen --case eval/cases/<ID> --repo-path eval/repos/<repo> --store <store>` (via `scripts/run_governance_cases.py`) |
| Policy | each case's frozen `sources/effective_policy.yaml` (`eval/policies/{airflow,arrow,spark}.yaml`, sha256 `b4bf5557…ddb55`, byte-identical) |
| Cutoff | each case's `decision_cutoff_utc` (PR merged_at), read by CodeAtlas from `case.yaml` |
| Rankers | BM25 only (`bm25_only=True`, `cli.py:176`). MiniLM and CodeT5+ are recorded as "disabled (bm25_only)". Because no criteria exist in frozen v4 (section 5), no ranker ranks anything |
| Environment | Windows 10.0.26100.9445; CodeAtlas Python 3.12.12 (existing venv locked to b0a605b, nothing installed: RUN_CONFIG.md §3); scoring Python 3.14.3 |
| Scoring | `python scripts/score_governance.py` (PyYAML + standard library); tests `tests/test_score_governance.py` |
| Sandbox (CH cases) | **blocked by CA-08: PR #8 not merged** (checked 2 Dec 2026: `merged=false`, state open) |

## 1. Structural mismatches (frozen-v4 mode)

These mismatches come from how CodeAtlas's frozen-v4 mode is built, not from the case evidence. They are scored
exactly as the run produced them, and they are also listed here so they can be told apart. No verdict is recomputed:
whether and how to recompute is Areej's decision.

| Mechanism | Effect on every case with a key | Source (CodeAtlas bd13777) |
|---|---|---|
| `FrozenCutoffRule` wraps C1, C3, C4, C6, C8 whenever the bundle has cutoff snapshots | always INSUFFICIENT_EVIDENCE, `required=True` (C1/C6: "the cutoff snapshot does not establish the requirement's complete edit timeline") | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45`, selected at `rules/__init__.py:87-91` |
| `FrozenTestEvidenceStub` with the policy's `C7.required_when_label` | C7 always INSUFFICIENT_EVIDENCE, `required=True` ("Historical requirement labels are unavailable in the frozen case.") | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216`; policy `cases.C7.required_when_label` |
| Frozen v4 builds no requirement versions, so there are no criteria and no semantic candidates | C9 condition (b) "not in top-5 semantic candidates" fires for **every** changed non-test entity whose commit carries a key | `src/codeatlas/pipeline.py:658-670` → `src/codeatlas/evaluate/rules/c9_unexplained_change.py:176-190, 264-273` |
| Consequence for the verdict | any required INSUFFICIENT_EVIDENCE gives UNKNOWN, so **PASS is unreachable** for a keyed case; a structural C9 VIOLATED (severity review) gives REVIEW | `src/codeatlas/evaluate/verdict.py:13-22` |

The two no-key cases (SP-03, SP-04) are not wrapped: `FrozenCutoffRule` falls back to the original rule when the
bundle has no snapshots (`frozen_cutoff.py:26-27`), and that rule answers INSUFFICIENT_EVIDENCE "no work item" (`rules/base.py`
`no_work_item`), the same as the reference.

### 1.1 Each structural rule × case mismatch

| Case | Rule | Reference | CodeAtlas | Forced by (CodeAtlas bd13777) |
|---|---|---|---|---|
| AF-01 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-01 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-01 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AF-01 | C9 | SATISFIED | VIOLATED | `src/codeatlas/pipeline.py:658-670` |
| AF-03 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-03 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-03 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AF-03 | C9 | SATISFIED | VIOLATED | `src/codeatlas/pipeline.py:658-670` |
| AF-04 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-04 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-04 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AF-04 | C9 | SATISFIED | VIOLATED | `src/codeatlas/pipeline.py:658-670` |
| AF-06 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-06 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-06 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AF-06 | C9 | SATISFIED | VIOLATED | `src/codeatlas/pipeline.py:658-670` |
| AF-07 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-07 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-07 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AF-07 | C9 | SATISFIED | VIOLATED | `src/codeatlas/pipeline.py:658-670` |
| AF-08 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-08 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-08 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AF-R03 | C1 | VIOLATED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-R03 | C6 | VIOLATED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AF-R03 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AF-R03 | C9 | SATISFIED | VIOLATED | `src/codeatlas/pipeline.py:658-670` |
| AR-01 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AR-01 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AR-01 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AR-01 | C9 | SATISFIED | VIOLATED | `src/codeatlas/pipeline.py:658-670` |
| AR-03 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AR-03 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AR-03 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| AR-07 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AR-07 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| AR-07 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| SP-01 | C1 | VIOLATED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-01 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-01 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| SP-02 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-02 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-02 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| SP-05 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-05 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-05 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| SP-06 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-06 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-06 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| SP-07 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-07 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-07 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| SP-08 | C1 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-08 | C6 | SATISFIED | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45` |
| SP-08 | C7 | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | `src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216` |
| SP-08 | C9 | SATISFIED | VIOLATED | `src/codeatlas/pipeline.py:658-670` |

### 1.2 Verdict agreement, with the structural mismatches shown separately

Agreement, all 18 scored cases: **6/18 = 0.333 [0.163, 0.563]** (AF 1/7, AR 0/3, SP 5/8); macro-F1 over the classes present 0.200.

Of the 12 verdict mismatches, **11** are in cases whose every rule mismatch is structural (frozen-v4), and **1** is in a case with a non-structural rule mismatch. Agreement on the cases left after setting aside the structural-only mismatches: 6/7 = 0.857 [0.487, 0.974] (descriptive only: the subset is chosen by outcome; no verdict is recomputed).

| Case | Reference | CodeAtlas | Match | Mismatch kind | Rule mismatches (structural) |
|---|---|---|---|---|---|
| AF-01 | PASS | REVIEW | no | structural only | 4 (4) |
| AF-03 | PASS | REVIEW | no | structural only | 4 (4) |
| AF-04 | PASS | REVIEW | no | structural only | 4 (4) |
| AF-06 | PASS | REVIEW | no | structural only | 4 (4) |
| AF-07 | PASS | REVIEW | no | structural only | 4 (4) |
| AF-08 | PASS | UNKNOWN | no | structural only | 3 (3) |
| AF-R03 | REVIEW | REVIEW | yes | – | 4 (4) |
| AR-01 | PASS | REVIEW | no | structural only | 4 (4) |
| AR-03 | PASS | REVIEW | no | includes non-structural | 4 (3) |
| AR-07 | PASS | UNKNOWN | no | structural only | 3 (3) |
| SP-01 | REVIEW | REVIEW | yes | – | 3 (3) |
| SP-02 | REVIEW | REVIEW | yes | – | 3 (3) |
| SP-03 | REVIEW | REVIEW | yes | – | 1 (0) |
| SP-04 | REVIEW | REVIEW | yes | – | 1 (0) |
| SP-05 | PASS | UNKNOWN | no | structural only | 3 (3) |
| SP-06 | REVIEW | REVIEW | yes | – | 3 (3) |
| SP-07 | PASS | UNKNOWN | no | structural only | 3 (3) |
| SP-08 | PASS | REVIEW | no | structural only | 4 (4) |

## 2. Rule results (estimable rules)

C3, C4, C5 and C8 are `estimable_on_real_data: false` (`eval/rules_scope.yaml`) and are excluded from every metric.
Positive class = VIOLATED. All rates are k/n with 95% Wilson intervals (z = 1.96); "not estimable" means n = 0.
F1 is not a proportion and has no interval. Macro-F1 averages per-class F1 over the classes that occur in the
reference or the prediction.

| Rule | n | Exact agreement [95% Wilson] | per repo (agree/n) | Precision (VIOLATED) | Recall (VIOLATED) | F1 | Macro-F1 | Structural mismatches | Agreement on comparisons that are not structural mismatches |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 18 | 2/18 = 0.111 [0.031, 0.328] | AF 0/7, AR 0/3, SP 2/8 | not estimable (n = 0) | 0/2 = 0.000 [0.000, 0.658] | not estimable | 0.067 | 16 | 2/2 = 1.000 [0.342, 1.000] |
| C2 | 18 | 18/18 = 1.000 [0.824, 1.000] | AF 7/7, AR 3/3, SP 8/8 | not estimable (n = 0) | not estimable (n = 0) | not estimable | 1.000 | 0 | 18/18 = 1.000 [0.824, 1.000] |
| C3 | – | not estimable on this pilot (rules_scope.yaml) | – | – | – | – | – | – | – |
| C4 | – | not estimable on this pilot (rules_scope.yaml) | – | – | – | – | – | – | – |
| C5 | – | not estimable on this pilot (rules_scope.yaml) | – | – | – | – | – | – | – |
| C6 | 18 | 2/18 = 0.111 [0.031, 0.328] | AF 0/7, AR 0/3, SP 2/8 | not estimable (n = 0) | 0/1 = 0.000 [0.000, 0.793] | not estimable | 0.067 | 16 | 2/2 = 1.000 [0.342, 1.000] |
| C7 | 18 | 2/18 = 0.111 [0.031, 0.328] | AF 0/7, AR 0/3, SP 2/8 | not estimable (n = 0) | not estimable (n = 0) | not estimable | 0.100 | 16 | 2/2 = 1.000 [0.342, 1.000] |
| C8 | – | not estimable on this pilot (rules_scope.yaml) | – | – | – | – | – | – | – |
| C9 | 18 | 7/18 = 0.389 [0.203, 0.614]<br>*as adjudicated: 9/18 = 0.500 [0.290, 0.710]* | AF 1/7, AR 1/3, SP 5/8<br>*as adjudicated: AF 1/7, AR 1/3, SP 7/8* | 3/14 = 0.214 [0.076, 0.476]<br>*as adjudicated: 5/14 = 0.357 [0.163, 0.612]* | 3/3 = 1.000 [0.438, 1.000]<br>*as adjudicated: 5/5 = 1.000 [0.566, 1.000]* | 0.353<br>*as adjudicated: 0.526* | 0.310<br>*as adjudicated: 0.472* | 8 | 7/10 = 0.700 [0.397, 0.892]<br>*as adjudicated: 9/10 = 0.900 [0.596, 0.982]* |

Pooled over the five estimable rules: 31/90 = 0.344 [0.254, 0.447] (AF 8/35, AR 4/15, SP 19/40); *as adjudicated: 33/90 = 0.367 [0.274, 0.470] (AF 8/35, AR 4/15, SP 21/40)*.

### 2.1 Mismatches that are not structural

| Case | Rule | Reference | CodeAtlas | Reference reason | CodeAtlas evidence | Cause |
|---|---|---|---|---|---|---|
| AR-03 | C9 | NOT_APPLICABLE | VIOLATED | NOT_APPLICABLE: the changed Python conftest functions pytest_ignore_collect and _docdir are is_test=1; the other changed implementation/documentation paths are .pyx/.pxi or configuration, outside the eligible non-test .p | 3 changed entity(ies) flagged by the advisory traceability heuristic: python.pyarrow.conftest.pytest_ignore_collect (all 9 commit(s) had no work-item key…), python.pyarrow.conftest._docdir (all 9 commit(s) had no work-it | rule logic: every flagged entity is in a file the labelling guide counts as a test file (e.g. conftest.py) but c9_unexplained_change.py:129 does not |
| SP-03 | C9 | INSUFFICIENT_EVIDENCE | VIOLATED | Unexplained entity: python/pyspark/pandas/namespace.py::read_csv; four actual touching commits lack Jira-key attribution: e58cbfb9d63a1b83866eae11b105ac1ea8493c74, 4d4bd7e75eb71ed28090eadd0dae76eeded68e13, 1ecd94baccf86f | 1 changed entity(ies) flagged by the advisory traceability heuristic: python.pyspark.pandas.namespace.read_csv (all 4 commit(s) had no work-item key…) | reference set by scoring_rules.md no-scored-key rule (adjudicated VIOLATED -> INSUFFICIENT_EVIDENCE) |
| SP-04 | C9 | INSUFFICIENT_EVIDENCE | VIOLATED | Five unexplained production methods: python/pyspark/pandas/generic.py::Frame.to_json; python/pyspark/pandas/generic.py::Frame.bool; python/pyspark/pandas/indexes/base.py::Index.get_level_values; python/pyspark/pandas/ser | 5 changed entity(ies) flagged by the advisory traceability heuristic: python.pyspark.pandas.generic.Frame.bool (all 1 commit(s) had no work-item key…), python.pyspark.pandas.generic.Frame.to_json (all 1 commit(s) had no  | reference set by scoring_rules.md no-scored-key rule (adjudicated VIOLATED -> INSUFFICIENT_EVIDENCE) |

SP-03 and SP-04 C9: CodeAtlas says VIOLATED (condition (a): no commit carries a key), and so did the adjudicators. The
mismatch exists only because `scoring_rules.md`'s no-scored-key rule sets the reference to INSUFFICIENT_EVIDENCE. As
adjudicated, both agree (section 4).

AR-03: CodeAtlas flags two functions in `python/pyarrow/conftest.py` (condition (a): none of the 9 commits has a key).
The labelling guide, and `check_silver.py` `TEST_FILE`, count `conftest.py` as a test file. C9's test patterns
(`tests/`, `test_`, `_test.py`, `c9_unexplained_change.py:129`) do not. This is a rule-logic difference in every
mode, not only frozen v4. It is the only reason AR-03's verdict mismatch is not structural-only.

## 3. Confusion matrices

**C1** (rows = reference, columns = CodeAtlas)

| | SATISFIED | VIOLATED | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | total |
|---|---|---|---|---|---|
| SATISFIED | 0 | 0 | 0 | 14 | 14 |
| VIOLATED | 0 | 0 | 0 | 2 | 2 |
| NOT_APPLICABLE | 0 | 0 | 0 | 0 | 0 |
| INSUFFICIENT_EVIDENCE | 0 | 0 | 0 | 2 | 2 |
| total | 0 | 0 | 0 | 18 | 18 |

**C2** (rows = reference, columns = CodeAtlas)

| | SATISFIED | VIOLATED | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | total |
|---|---|---|---|---|---|
| SATISFIED | 18 | 0 | 0 | 0 | 18 |
| VIOLATED | 0 | 0 | 0 | 0 | 0 |
| NOT_APPLICABLE | 0 | 0 | 0 | 0 | 0 |
| INSUFFICIENT_EVIDENCE | 0 | 0 | 0 | 0 | 0 |
| total | 18 | 0 | 0 | 0 | 18 |

**C6** (rows = reference, columns = CodeAtlas)

| | SATISFIED | VIOLATED | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | total |
|---|---|---|---|---|---|
| SATISFIED | 0 | 0 | 0 | 15 | 15 |
| VIOLATED | 0 | 0 | 0 | 1 | 1 |
| NOT_APPLICABLE | 0 | 0 | 0 | 0 | 0 |
| INSUFFICIENT_EVIDENCE | 0 | 0 | 0 | 2 | 2 |
| total | 0 | 0 | 0 | 18 | 18 |

**C7** (rows = reference, columns = CodeAtlas)

| | SATISFIED | VIOLATED | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | total |
|---|---|---|---|---|---|
| SATISFIED | 0 | 0 | 0 | 0 | 0 |
| VIOLATED | 0 | 0 | 0 | 0 | 0 |
| NOT_APPLICABLE | 0 | 0 | 2 | 16 | 18 |
| INSUFFICIENT_EVIDENCE | 0 | 0 | 0 | 0 | 0 |
| total | 0 | 0 | 2 | 16 | 18 |

**C9** (rows = reference, columns = CodeAtlas)

| | SATISFIED | VIOLATED | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | total |
|---|---|---|---|---|---|
| SATISFIED | 0 | 8 | 0 | 0 | 8 |
| VIOLATED | 0 | 3 | 0 | 0 | 3 |
| NOT_APPLICABLE | 0 | 1 | 4 | 0 | 5 |
| INSUFFICIENT_EVIDENCE | 0 | 2 | 0 | 0 | 2 |
| total | 0 | 14 | 4 | 0 | 18 |

**Overall verdict** (rows = reference, columns = CodeAtlas)

| | PASS | FAIL | REVIEW | UNKNOWN | total |
|---|---|---|---|---|---|
| PASS | 0 | 0 | 8 | 4 | 12 |
| FAIL | 0 | 0 | 0 | 0 | 0 |
| REVIEW | 0 | 0 | 6 | 0 | 6 |
| UNKNOWN | 0 | 0 | 0 | 0 | 0 |
| total | 0 | 0 | 14 | 4 | 18 |

## 4. Excluded comparisons

Every excluded comparison is in `excluded_comparisons.csv` with its reason.

| Reason | Item | Count |
|---|---|---|
| not estimable on this pilot (rules_scope.yaml estimable_on_real_data: false) | rule | 72 |
| run failed: Frozen decision review is missing its actor or commit. | rule | 81 |
| run failed: Frozen decision review is missing its actor or commit. | verdict | 9 |
| run failed: Frozen requirement links cannot be reproduced from historical sources. | rule | 9 |
| run failed: Frozen requirement links cannot be reproduced from historical sources. | verdict | 1 |
| **Total** | | **172** |

**CA-18 / created_text_only.** CA-18 is Areej's ID. Its text was not found in any branch or tag of codeatlas-eval or
codeatlas, nor in the working trees or Documents: **not found, pending Areej**. Only the `created_text_only` rule of
`eval/scoring_rules.md` is applied. It sets C1/C6 to INSUFFICIENT_EVIDENCE, never SATISFIED, for a scored key whose edit history is unknown.
**0 keys are affected**: every scored key in the 28 cases has `reconstruction_status: reconstructed` (Airflow from the
mail archive, Arrow and Spark from `jira_rest_cache`), so `history_unknown_keys` in `metrics.json` is empty.

**No scored key: applied as the primary scoring** (team decision at checkpoint 2; it is the written rule in
`eval/scoring_rules.md`, "A case with no scored key"). It affects SP-03 and SP-04. Their adjudicated C1 and C6 were already
INSUFFICIENT_EVIDENCE, and C3, C4 and C8 are not estimable, so the only scored change is **C9: adjudicated VIOLATED →
INSUFFICIENT_EVIDENCE** in both cases. Verdicts are not rewritten by the rule. **Conflict for Areej:** the labelling
guide (C9 section) says a no-key PR's C9 is VIOLATED, and the adjudicators labelled it so. Every number the rule changes is
followed by its value with the reference as adjudicated (`sensitivity_as_adjudicated` in `metrics.json`).
`scoring_rules.md` also still says "never pooled with the 24", but the reference now has 28 cases.

| Comparison | Primary reference (no-scored-key rule) | As adjudicated |
|---|---|---|
| SP-03 C9 | INSUFFICIENT_EVIDENCE | VIOLATED |
| SP-04 C9 | INSUFFICIENT_EVIDENCE | VIOLATED |
| C9 agreement | 7/18 = 0.389 [0.203, 0.614] | 9/18 = 0.500 [0.290, 0.710] |
| Pooled rule agreement | 31/90 = 0.344 [0.254, 0.447] | 33/90 = 0.367 [0.274, 0.470] |
| Verdict agreement | 6/18 = 0.333 [0.163, 0.563] | unchanged |

**C9 as adjudicated** (rows = reference, columns = CodeAtlas)

| | SATISFIED | VIOLATED | NOT_APPLICABLE | INSUFFICIENT_EVIDENCE | total |
|---|---|---|---|---|---|
| SATISFIED | 0 | 8 | 0 | 0 | 8 |
| VIOLATED | 0 | 5 | 0 | 0 | 5 |
| NOT_APPLICABLE | 0 | 1 | 4 | 0 | 5 |
| INSUFFICIENT_EVIDENCE | 0 | 0 | 0 | 0 | 0 |

## 5. C9 and semantic propagation (Phase 3)

**In these runs, no semantic output reaches any governance rule.** In frozen-v4 mode the pipeline reads each key's
cutoff snapshot and then hits `continue` before any requirement version is built (`src/codeatlas/pipeline.py:658-670`, with the
collection note "semantic ranking unavailable without a historical version identity"). `_criteria(versions)`
therefore returns no criteria (`pipeline.py:584-591`), `run_semantic` ranks nothing, and `semantic_run` is stored as
`None` (`pipeline.py:784`). C9 is the only rule that reads candidates (`c9_unexplained_change.py:176-190` via
`_entity_in_top5_index`, `:264-273`). With an empty index, condition (b) flags every changed non-test entity
that a keyed commit touched. Every (b) flag below is therefore structural (`SRC_NO_CRITERIA`).

| Case | Frozen keys | Criteria in bundle | Top-5 candidates in bundle | semantic_run recorded | C9 | C9 flags (a) keyless commits | C9 flags (b) not in top-5 | of which structural |
|---|---|---|---|---|---|---|---|---|
| AF-01 | AIRFLOW-5653 | 0 | 0 | False | VIOLATED | 0 | 1 | 1 |
| AF-03 | AIRFLOW-5744 | 0 | 0 | False | VIOLATED | 0 | 1 | 1 |
| AF-04 | AIRFLOW-5714 | 0 | 0 | False | VIOLATED | 0 | 1 | 1 |
| AF-06 | AIRFLOW-6122 | 0 | 0 | False | VIOLATED | 0 | 2 | 2 |
| AF-07 | AIRFLOW-3189 | 0 | 0 | False | VIOLATED | 0 | 1 | 1 |
| AF-08 | AIRFLOW-6316 | 0 | 0 | False | NOT_APPLICABLE | 0 | 0 | 0 |
| AF-R03 | AIRFLOW-6101 | 0 | 0 | False | VIOLATED | 0 | 13 | 13 |
| AR-01 | ARROW-13922 | 0 | 0 | False | VIOLATED | 0 | 1 | 1 |
| AR-03 | ARROW-16018 | 0 | 0 | False | VIOLATED | 2 | 0 | 0 |
| AR-07 | ARROW-16468 | 0 | 0 | False | NOT_APPLICABLE | 0 | 0 | 0 |
| SP-01 | SPARK-39314 | 0 | 0 | False | VIOLATED | 1 | 0 | 0 |
| SP-02 | SPARK-39443 | 0 | 0 | False | VIOLATED | 2 | 0 | 0 |
| SP-03 | (none) | 0 | 0 | False | VIOLATED | 1 | 0 | 0 |
| SP-04 | (none) | 0 | 0 | False | VIOLATED | 5 | 0 | 0 |
| SP-05 | SPARK-38854 | 0 | 0 | False | NOT_APPLICABLE | 0 | 0 | 0 |
| SP-06 | SPARK-37405 | 0 | 0 | False | VIOLATED | 493 | 0 | 0 |
| SP-07 | SPARK-39029 | 0 | 0 | False | NOT_APPLICABLE | 0 | 0 | 0 |
| SP-08 | SPARK-39456 | 0 | 0 | False | VIOLATED | 0 | 1 | 1 |

Totals over 18 runs: criteria 0, candidates 0, (a) flags 504, (b) flags 21, (b) structural 21.

**Top-5 composition** (test paths by the `c9_unexplained_change.py:129` patterns, entities outside the case's
analysis root, classes among the eligible kinds `semantic_corpus.py:35/92`): **not measurable in frozen-v4, because there are no
candidates.** The C9 test-path filter that would apply is `c9_unexplained_change.py:141-143`. No counterfactual C9 was
built from other rankings: that is Areej's decision. These runs are BM25-only by configuration (`cli.py:176` →
`pipeline.py:778` → `semantic_run.py:102-106`). Even with criteria they would not be comparable to Yusra's
fused-ranker numbers, whose run folders are not on any branch or this machine.

**The "semantic" stage still takes about 4 s without criteria.** It builds the retrieval corpus over every function,
method and class in **every `.py` file of the repository at head** (`semantic_run.py:98`; the entity list comes from
`pipeline.py:551-558`, which ignores `analysis_root`). It also loads the gate calibration (`:99`), constructs the dense loaders
without calling them (`:100`), and tokenises every chunk into a `BM25Okapi` index (`rankers.py:94-95`). Its
per-criterion loop (`rankers.py:96-103`) then runs zero times.

**Conclusion.** On this run, the semantic errors cannot reach governance verdicts through the ranking, because
frozen-v4 builds no criteria and C9 receives an empty candidate set. C9's outcomes are decided by commit keys alone. Condition (a), "every commit that touched the entity has no key",
produced all 3 C9 agreements on VIOLATED (SP-01, SP-02, SP-06), and also the VIOLATED on SP-03 and SP-04, which agree with the
reference as adjudicated (5 agreements) but not under the no-scored-key rule. The empty top-5 index (b) produced every
C9 VIOLATED where the reference is SATISFIED (8 cases). Those 8 structural C9 flags then make the verdict REVIEW. So the
traceability side does reach the verdict here, but as the absence of any semantic evidence, not as a wrong mapping. Whether a
wrong BM25 or fused mapping would change C9 cannot be measured until CodeAtlas builds criteria in frozen mode.

## 6. Sandbox (challenge set)

**Blocked by CA-08: PR #8 not merged.** Nothing was run on any `eval/challenge/CH-*` case. The runner refuses
challenge paths unless `--allow-challenge` is given.

## 7. Not run (refused by the frozen-case loader)

The loader's evidence checks refused 10 of the 28 scored cases, with their own messages. The frozen evidence is
faithful, but the runner's contract is stricter. Neither the loader nor the sources were changed. If the loader is fixed, that is a
separate run with a new pinned SHA.

| Repo | Scored cases | Ran | Refused |
|---|---|---|---|
| AF (Airflow) | 11 | 7 | 4 (AF-02, AF-05, AF-R01, AF-R02) |
| AR (Arrow) | 9 | 3 | 6 (AR-02, AR-04, AR-05, AR-06, AR-08, AR-R01) |
| SP (Spark) | 8 | 8 | 0 |
| **Total** | **28** | **18** | **10** |

- `src/codeatlas/collect/frozen.py:371`: "Frozen decision review is missing its actor or commit." (9 cases).
  An APPROVED or CHANGES_REQUESTED review in `sources/reviews.json` has `commit_id: null` in the GitHub data.
  The check at `frozen.py:364-371` requires a commit id.
- `src/codeatlas/collect/frozen.py:425`: "Frozen requirement links cannot be reproduced from historical sources."
  (AR-02). ARROW-13798 and ARROW-14596 appear only in the PR body and the merge commit. The loader blanks the body and scans
  only the branch, the title at the merge and the PR's commits (`frozen.py:415-423`).

The refused cases include 7 of the 16 REVIEW references (AF-02, AF-R01, AF-R02, AR-02, AR-05, AR-08, AR-R01) and every
reference C2 VIOLATED (AF-R01, AF-R02, AR-R01). The 18 that ran are therefore not a random subset.

### 7.1 All runs

| Case | Repo | Status | Verdict | Wall ms | code ms | semantic ms | Error / frozen.py line |
|---|---|---|---|---|---|---|---|
| AF-01 | AF | ok | REVIEW | 19670 | 11411 | 4318 |  |
| AF-02 | AF | failed | – | 1273 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| AF-03 | AF | ok | REVIEW | 17130 | 10158 | 3992 |  |
| AF-04 | AF | ok | REVIEW | 22304 | 12821 | 6408 |  |
| AF-05 | AF | failed | – | 1449 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| AF-06 | AF | ok | REVIEW | 14535 | 7603 | 4289 |  |
| AF-07 | AF | ok | REVIEW | 12023 | 6424 | 3268 |  |
| AF-08 | AF | ok | UNKNOWN | 12085 | 6537 | 3293 |  |
| AF-R01 | AF | failed | – | 1229 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| AF-R02 | AF | failed | – | 1050 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| AF-R03 | AF | ok | REVIEW | 12084 | 6307 | 3373 |  |
| AR-01 | AR | ok | REVIEW | 10375 | 4797 | 1012 |  |
| AR-02 | AR | failed | – | 1367 | – | – | error (ConfigError): Frozen requirement links cannot be reproduced from historical sources. `src/codeatlas/collect/frozen.py:425` |
| AR-03 | AR | ok | REVIEW | 6867 | 4112 | 1140 |  |
| AR-04 | AR | failed | – | 1105 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| AR-05 | AR | failed | – | 1103 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| AR-06 | AR | failed | – | 1095 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| AR-07 | AR | ok | UNKNOWN | 6513 | 4108 | 929 |  |
| AR-08 | AR | failed | – | 1135 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| AR-R01 | AR | failed | – | 1047 | – | – | error (ConfigError): Frozen decision review is missing its actor or commit. `src/codeatlas/collect/frozen.py:371` |
| SP-01 | SP | ok | REVIEW | 17065 | 8922 | 3666 |  |
| SP-02 | SP | ok | REVIEW | 14404 | 8242 | 4064 |  |
| SP-03 | SP | ok | REVIEW | 14348 | 7148 | 4523 |  |
| SP-04 | SP | ok | REVIEW | 14774 | 7680 | 4924 |  |
| SP-05 | SP | ok | UNKNOWN | 18932 | 10552 | 5552 |  |
| SP-06 | SP | ok | REVIEW | 15163 | 8527 | 3887 |  |
| SP-07 | SP | ok | UNKNOWN | 13158 | 7534 | 3604 |  |
| SP-08 | SP | ok | REVIEW | 14735 | 8454 | 4029 |  |
| AF-D01 (dev) | AF | ok | REVIEW | 14299 | 8168 | 3627 |  |

AF-D01 is a dev case: it was run and is reported here only. It is never scored, and its `adjudicated.yaml` is the blank
template. Its outcomes are in `dev_runs.csv`: verdict REVIEW, C9 VIOLATED through 2 structural (b) flags.

## 8. Limitations

1. **Coverage.** 10 of 28 scored cases did not run (section 7): Arrow 3/9, Airflow 7/11, Spark 8/8. The 18 are skewed
   toward PASS references (12 of 18) and contain no reference C2 VIOLATED, so C2's precision and recall are not estimable.
2. **Frozen-v4 structural outcomes** (section 1). C1, C6 and C7 can never agree on a keyed case. C9 (b) always fires.
   PASS is unreachable. 56 of the 59 rule mismatches are structural. The other 3 are AR-03 C9 (limitation 4) and
   SP-03/SP-04 C9 (limitation 9). Agreement figures for these rules measure
   the runner mode, not the rules' logic on evidence.
3. **No semantic ranking in frozen v4** (section 5). The planned C9-versus-mapping cross-tabulation cannot be measured. Yusra's
   semantic run folders are not on any branch or this machine.
4. **C9 test-file definition.** `c9_unexplained_change.py:129` does not treat `conftest.py` as a test file, while the
   labelling guide does (AR-03).
5. **Entity universe ignores `analysis_root`.** CodeAtlas parses every `.py` file at head (`pipeline.py:551-558`), while the
   packets use `analysis_root` (`python/` for Arrow, `python/pyspark/` for Spark). This has no effect on this run
   (no ranking), but it matters as soon as criteria exist.
6. **Environment deviations** (`RUN_CONFIG.md` §3–§4). bd13777's source ran on the existing venv locked to b0a605b,
   with nothing installed (the C: drive had no room for a new venv). The `eval/repos` clones are blobless. 876 blobs at
   the pinned commits were fetched by object id, and the 87 pinned SHAs were checked before and after.
7. **Trial runs.** AF-01, AR-03 and SP-04 first crashed with `NotFoundError` (blob missing from the partial clone),
   an environment error before any rule ran. After the blobs were fetched they were re-run once, with identical
   command, commit, policy and cutoff. The trial outputs are kept as `run/run.trial1.log` and `run/run.trial1.json` in each
   of the three cases. No case was re-run for any other reason.
8. **CA-18 not found, pending Areej**, and **Areej's evaluation protocol / handover folder not found** in any branch or
   in Documents. Only `scoring_rules.md` and the checkpoint decisions were applied.
9. **No-scored-key rule vs labelling guide (for Areej).** `scoring_rules.md` makes SP-03/SP-04 C9 INSUFFICIENT_EVIDENCE,
   while the labelling guide and the adjudicated labels say VIOLATED. The written rule is the primary scoring (C9 7/18,
   pooled 31/90). As adjudicated, C9 is 9/18 and pooled 33/90 (section 4). `scoring_rules.md` also still says "the 24", but
   the reference now has 28 cases.
10. **Criteria splitter (challenge FINDINGS F1).** `split_criteria` (`src/codeatlas/analyze/criteria.py`) does not
    parse Jira wiki markup (`*Acceptance criteria*`, `# ` items), so each keyed sandbox issue collapses to one criterion. This
    does not affect the 28 real cases (checked by Yusra) or this run (no criteria in frozen v4). It is a FYP-2 item.
11. **Small n.** With 18 cases, every interval is wide. Per-repo counts are shown next to each pooled number, and no
    per-repo rate is reported.
12. **C9 messages count hunks, not entities.** The C9 message counts `ChangedEntity` rows, so an entity changed in two
    hunks is listed twice (e.g. AR-03 `_docdir`). `c9_flags.csv` lists each entity once.
14. **SP-06 changed-entity count. Cause: to review, possible changed-entity over-collection.** CodeAtlas's C9 flags
    **493** changed non-test entities in SP-06; the reference counts **8** changed bodies. Both say VIOLATED, so the
    scores are unaffected. Facts:
    - The PR has 24 commits, 7 of them merge commits, and all 6 keyed commits are merges.
    - `bundle.changed` has 638 rows (635 modified, 3 unresolved), all in one file, `python/pyspark/ml/feature.py`
      (GitHub: +1583/−754, plus `feature.pyi` removed).
    - Changed entities come from the diff `merge_base_sha` → `head_at_merge` with 0 context lines (`pipeline.py:752-757`).
    - Touching commits come from each PR commit's diff against its first parent (`pipeline.py:444-454`). Every row lists
      the same 16 non-merge commits and no merge commit.
    - So the fallback to all PR commits (`pipeline.py:548`) was not used, and all 493 flags are condition (a).
13. **Disk.** The C: drive was near full throughout (free space reached 344 MB during the blob fetch, before the
    500 MB stop rule was set). Full bundles (98 MB) stay outside the repository and the package.
