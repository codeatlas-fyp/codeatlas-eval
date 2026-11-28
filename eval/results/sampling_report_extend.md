# Sampling report: extension to 24 cases

Seed 20261114; repos airflow, arrow, spark; Silver Labelling Plan (FYP-1), 28 Nov 2026: 24 cases, 8 per repo, quotas of 20 Nov.

Pool files:

- `eval/pool/airflow_pool.csv` sha256 `b113f27569d8f0fa9448bc6b565518aa3b246ff4cd5f5d43ca09c0afcb45602f`
- `eval/pool/arrow_pool.csv` sha256 `549fee715d37801f889402bb36573203b1c89cb82c54c297c633a6e1b612169a`
- `eval/pool/spark_pool.csv` sha256 `61724671b4b866a185641a7d896232885db4435e8ae9ea1fe2cb8fa77bc5c9f5`

## Quotas: 24 cases, 8 per repo

| Category | Quota | Kept | To draw |
|---|---|---|---|
| supported_approval | 7 | 3 | 4 |
| ownership_gap | 6 | 2 | 4 |
| no_approval | 7 | 2 | 5 |
| requirement_changed | 2 | 1 | 1 |
| no_key | 2 | 1 | 1 |

## Kept cases (never re-drawn or changed)

| Case | Set | Repo | PR | Category |
|---|---|---|---|---|
| AF-01 | pilot | airflow | #6330 | no_approval |
| AF-02 | pilot | airflow | #6352 | ownership_gap |
| AF-03 | pilot | airflow | #6796 | supported_approval |
| AR-01 | pilot | arrow | #12797 | ownership_gap |
| AR-02 | pilot | arrow | #12863 | supported_approval |
| AR-03 | pilot | arrow | #13204 | no_approval |
| SP-01 | pilot | spark | #36711 | requirement_changed |
| SP-02 | pilot | spark | #36840 | supported_approval |
| SP-03 | pilot | spark | #34406 | no_key |
| AR-R01 | rare | arrow | #12672 | ownership_gap |

Dev cases kept out of the draw (dev_cases.csv): AF-D01 = airflow #6614.

## Taken out of the pools

Case groups of kept or dev cases: none (groups in case_groups.csv: 1).

- airflow #6330: kept as AF-01 (pilot)
- airflow #6352: kept as AF-02 (pilot)
- airflow #6614: kept as AF-D01 (dev)
- airflow #6796: kept as AF-03 (pilot)
- arrow #12797: kept as AR-01 (pilot)
- arrow #12863: kept as AR-02 (pilot)
- arrow #12672: kept as AR-R01 (rare)
- arrow #13204: kept as AR-03 (pilot)
- spark #36711: kept as SP-01 (pilot)
- spark #36840: kept as SP-02 (pilot)
- spark #34406: kept as SP-03 (pilot)

Reverts excluded:

| Repo | Reverts | PRs |
|---|---|---|
| airflow | 3 | #6222, #6357, #6783 |
| arrow | 0 | - |
| spark | 0 | - |

## Pool rows left per cell

| Repo | supported_approval | ownership_gap | no_approval | requirement_changed | no_key |
|---|---|---|---|---|---|
| airflow | 268 | 51 | 30 | 24 | 25 |
| arrow | 45 | 13 | 7 | 3 | 3 |
| spark | 81 | 24 | 5 | 10 | 2 |

## Allocation of the new cases

| Repo | supported_approval | ownership_gap | no_approval | requirement_changed | no_key | New | Room |
|---|---|---|---|---|---|---|---|
| airflow | 2 | 2 | 1 | 0 | 0 | 5 | 5 |
| arrow | 1 | 1 | 2 | 1 | 0 | 5 | 5 |
| spark | 1 | 1 | 2 | 0 | 1 | 5 | 5 |

New cases: 15 of 15; pilot total 24 of 24.

## Shortfalls

None: every quota and every repo total is met.

## New cases

| Case | Repo | PR | Category | Jira keys | Link | Quality |
|---|---|---|---|---|---|---|
| AF-04 | airflow | #6384 | ownership_gap | AIRFLOW-5714 | verified | descriptive_issue |
| AF-05 | airflow | #6380 | ownership_gap | AIRFLOW-3632 | verified | descriptive_issue |
| AF-06 | airflow | #6798 | supported_approval | AIRFLOW-6122 | verified | descriptive_issue |
| AF-07 | airflow | #6833 | supported_approval | AIRFLOW-3189 | verified | descriptive_issue |
| AF-08 | airflow | #6868 | no_approval | AIRFLOW-6316 | verified | descriptive_issue |
| AR-04 | arrow | #12837 | no_approval | ARROW-15824 | verified | descriptive_issue |
| AR-05 | arrow | #12811 | requirement_changed | ARROW-16122 | verified | explicit_criteria |
| AR-06 | arrow | #12967 | ownership_gap | ARROW-16294 | verified | descriptive_issue |
| AR-07 | arrow | #13099 | no_approval | ARROW-16468 | verified | descriptive_issue |
| AR-08 | arrow | #12977 | supported_approval | ARROW-16302 | verified | explicit_criteria |
| SP-04 | spark | #36057 | no_key | - | - | - |
| SP-05 | spark | #36145 | ownership_gap | SPARK-38854 | verified | descriptive_issue |
| SP-06 | spark | #35530 | no_approval | SPARK-37405 | verified | descriptive_issue |
| SP-07 | spark | #36432 | no_approval | SPARK-39029 | verified | descriptive_issue |
| SP-08 | spark | #36895 | supported_approval | SPARK-39456 | verified | descriptive_issue |

## Pilot cases that share a Jira key

Decide whether each pair is one case group before freezing (sharing a key alone does not make them one):

None.

## Rare cases (up to 3; reported separately, never pooled with the 24)

Seeded order fixed before the draw: arrow #12672, airflow #6949, airflow #6702, airflow #6681, airflow #6563.

- passed over: arrow #12672: already the rare case AR-R01

- added: AF-R01 = airflow #6949 (ownership_gap)
- added: AF-R02 = airflow #6702 (ownership_gap)
