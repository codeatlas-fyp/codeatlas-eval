# Late requirement edits (C6 rare case)

Seed 20261114; repos airflow, arrow, spark. Requirement_changed pool rows, checked for a summary or description edit after the PR's last commit and before the merge (Silver Labelling Plan, section 4).

| Repo | PR | Keys | Status | Reason |
|---|---|---|---|---|
| airflow | #6217 | AIRFLOW-5572 | late_edit | last commit 2019-10-07T14:25:13Z, merged 2019-10-09T05:29:30Z; edited AIRFLOW-5572 2019-10-07T14:29:00.000+0000, AIRFLOW-5572 2019-10-07T14:29:00.000+0000 |
| airflow | #6370 | AIRFLOW-5701 | edited_before_last_commit | no summary or description edit between the last commit (2019-10-22T16:23:17Z) and the merge |
| airflow | #6438 | AIRFLOW-5766 | edited_before_last_commit | no summary or description edit between the last commit (2019-10-27T03:34:23Z) and the merge |
| airflow | #5940 | AIRFLOW-5336 | edited_before_last_commit | no summary or description edit between the last commit (2019-10-28T17:31:44Z) and the merge |
| airflow | #6432 | AIRFLOW-5758 | edited_before_last_commit | no summary or description edit between the last commit (2019-11-01T02:08:00Z) and the merge |
| airflow | #6463 | AIRFLOW-5806 | edited_before_last_commit | no summary or description edit between the last commit (2019-11-08T11:16:22Z) and the merge |
| airflow | #6517 | AIRFLOW-5867 | late_edit | last commit 2019-11-07T19:00:27Z, merged 2019-11-08T13:53:46Z; edited AIRFLOW-5867 2019-11-07T19:35:00.000+0000 |
| airflow | #6580 | AIRFLOW-5925 | late_edit | last commit 2019-11-13T18:47:13Z, merged 2019-11-13T23:37:35Z; edited AIRFLOW-5925 2019-11-13T19:35:00.000+0000, AIRFLOW-5925 2019-11-13T19:35:00.000+0000 |
| airflow | #6579 | AIRFLOW-5926 | edited_before_last_commit | no summary or description edit between the last commit (2019-11-14T21:00:15Z) and the merge |
| airflow | #6232 | AIRFLOW-5582 | edited_before_last_commit | no summary or description edit between the last commit (2019-11-13T01:51:03Z) and the merge |
| airflow | #6593 | AIRFLOW-6000 | edited_before_last_commit | no summary or description edit between the last commit (2019-11-18T16:12:44Z) and the merge |
| airflow | #6645 | AIRFLOW-6048 | late_edit | last commit 2019-11-22T23:44:58Z, merged 2019-11-23T02:56:23Z; edited AIRFLOW-6048 2019-11-22T23:45:00.000+0000, AIRFLOW-6048 2019-11-22T23:48:00.000+0000 |
| airflow | #4465 | AIRFLOW-3682 | edited_before_last_commit | no summary or description edit between the last commit (2019-11-25T15:05:24Z) and the merge |
| airflow | #6659 | AIRFLOW-6063 | late_edit | last commit 2019-11-25T17:36:49Z, merged 2019-11-26T11:24:54Z; edited AIRFLOW-6063 2019-11-25T17:38:00.000+0000 |
| airflow | #6748 | AIRFLOW-6192 | late_edit | last commit 2019-12-06T17:11:22Z, merged 2019-12-06T21:29:26Z; edited AIRFLOW-6192 2019-12-06T17:39:00.000+0000 |
| airflow | #6686 | AIRFLOW-6072;AIRFLOW-6075 | unknown | AIRFLOW-6075 edit history unknown (created_text_only) |
| airflow | #6770 | AIRFLOW-6216 | late_edit | last commit 2019-12-10T10:46:13Z, merged 2019-12-10T13:49:00Z; edited AIRFLOW-6216 2019-12-10T10:48:00.000+0000, AIRFLOW-6216 2019-12-10T10:49:00.000+0000 |
| airflow | #6651 | AIRFLOW-6084 | late_edit | last commit 2019-11-27T12:46:38Z, merged 2019-12-11T23:59:11Z; edited AIRFLOW-6084 2019-11-27T12:50:00.000+0000 |
| airflow | #6726 | AIRFLOW-6170 | edited_before_last_commit | no summary or description edit between the last commit (2019-12-13T06:23:11Z) and the merge |
| airflow | #6805 | AIRFLOW-6240 | late_edit | last commit 2019-12-12T19:10:50Z, merged 2019-12-16T16:47:17Z; edited AIRFLOW-6240 2019-12-12T19:12:00.000+0000 |
| airflow | #6852 | AIRFLOW-6101 | late_edit | last commit 2019-12-19T09:40:17Z, merged 2019-12-19T14:51:51Z; edited AIRFLOW-6101 2019-12-19T13:49:00.000+0000 |
| airflow | #6860 | AIRFLOW-6311 | late_edit | last commit 2019-12-20T18:35:09Z, merged 2019-12-21T13:33:44Z; edited AIRFLOW-6311 2019-12-20T18:45:00.000+0000, AIRFLOW-6311 2019-12-20T18:46:00.000+0000, AIRFLOW-6311 2019-12-20T18:47:00.000+0000, AIRFLOW-6311 2019-12-20T18:48:00.000+0000, AIRFLOW-6311 2019-12-20T18:49:00.000+0000 |
| airflow | #6920 | AIRFLOW-6366 | late_edit | last commit 2019-12-27T06:20:30Z, merged 2019-12-27T08:32:57Z; edited AIRFLOW-6366 2019-12-27T07:21:00.000+0000 |
| airflow | #6871 | AIRFLOW-6319 | late_edit | last commit 2019-12-20T23:00:18Z, merged 2019-12-28T18:44:13Z; edited AIRFLOW-6319 2019-12-21T15:25:00.000+0000, AIRFLOW-6319 2019-12-21T15:26:00.000+0000 |
| arrow | #12811 | ARROW-16122 | skipped | already a case |
| arrow | #13116 | ARROW-16526 | late_edit | last commit 2022-05-11T01:49:52Z, merged 2022-05-12T11:25:26Z; edited ARROW-16526 2022-05-11T10:11:29.706+0000, ARROW-16526 2022-05-11T10:12:32.793+0000 |
| arrow | #13402 | ARROW-16898;ARROW-8 | late_edit | last commit 2022-06-24T06:28:09Z, merged 2022-06-24T19:31:40Z; edited ARROW-16898 2022-06-24T19:30:40.508+0000 |
| spark | #36115 | SPARK-38822 | late_edit | last commit 2022-04-08T08:04:46Z, merged 2022-04-13T01:42:46Z; edited SPARK-38822 2022-04-08T08:14:19.115+0000, SPARK-38822 2022-04-08T09:11:53.998+0000 |
| spark | #36210 | SPARK-38913 | edited_before_last_commit | no summary or description edit between the last commit (2022-04-15T14:30:26Z) and the merge |
| spark | #36359 | SPARK-39027 | edited_before_last_commit | no summary or description edit between the last commit (2022-04-27T07:12:28Z) and the merge |
| spark | #36382 | SPARK-39048 | edited_before_last_commit | no summary or description edit between the last commit (2022-04-29T22:53:07Z) and the merge |
| spark | #36444 | SPARK-39095 | late_edit | last commit 2022-05-03T21:57:31Z, merged 2022-05-06T01:40:08Z; edited SPARK-39095 2022-05-03T21:59:50.421+0000 |
| spark | #36504 | SPARK-39155 | late_edit | last commit 2022-05-12T00:36:36Z, merged 2022-05-12T03:22:11Z; edited SPARK-39155 2022-05-12T00:48:36.897+0000 |
| spark | #36640 | SPARK-39262 | edited_before_last_commit | no summary or description edit between the last commit (2022-05-30T15:31:45Z) and the merge |
| spark | #36711 | SPARK-39314 | skipped | already a case |
| spark | #36927 | SPARK-39534 | late_edit | last commit 2022-06-20T13:05:00Z, merged 2022-06-20T23:57:27Z; edited SPARK-39534 2022-06-20T13:08:44.503+0000 |
| spark | #36957 | SPARK-39236;SPARK-39555 | edited_before_last_commit | no summary or description edit between the last commit (2022-06-23T06:42:07Z) and the merge |
| spark | #36981 | SPARK-39574;SPARK-39581 | edited_before_last_commit | no summary or description edit between the last commit (2022-06-26T17:10:54Z) and the merge |

Counts: late_edit 19, edited_before_last_commit 16, unknown 1, skipped 2.

## Seeded order of the late-edit rows

1. airflow #6805 - not scorable: the late-edited key's link is uncertain
2. airflow #6852
3. airflow #6517
4. airflow #6871
5. airflow #6659
6. spark #36444
7. airflow #6920
8. airflow #6860
9. arrow #13116
10. spark #36927
11. airflow #6748
12. airflow #6645
13. arrow #13402
14. airflow #6217
15. spark #36504
16. airflow #6651
17. spark #36115
18. airflow #6770
19. airflow #6580

Added: AF-R03 = airflow #6852 (set rare) to cases.csv.
