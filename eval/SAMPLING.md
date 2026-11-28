# Sampling record (FYP-1 pilot)

Status: v3, 23 Nov 2026, for the 9-case sprint of the Dataset Plan (Final), 21 Nov 2026 (v2: 20 Nov, v1: 11 Nov 2026). Basis: FYP-1 Final Build Plan (10 Nov 2026), Part C; supervisor's
dataset guide (5 Nov 2026); repository acceptance runs (`eval/results/acceptance_summary.md`, 17 Nov 2026); team
decisions B1 to B5 and Part C of the integrity fixes (`eval/results/dataset_integrity_fixes.md`, 20 Nov 2026).
Any change after the sample is drawn is logged under "Changes" with date and reason.

## Repositories and windows

From `scripts/repo_acceptance.py` (results in `eval/results/acceptance_<repo>.md`). Accept a repo with at least
40 keyed, reviewed, merged PRs in the window. Windows are three months so a pool stays inside the GitHub rate
limit.

| Repo | Role | Jira project | Analysis root | Window | Keyed merged PRs | CODEOWNERS in window | Decision |
|---|---|---|---|---|---|---|---|
| apache/airflow | main | AIRFLOW | whole repo | 2019-10-01 to 2019-12-31 | 446 | none | accepted |
| apache/arrow | main | ARROW | python/ | 2022-04-01 to 2022-06-30 | 515 | none | accepted |
| apache/spark | main (promoted from backup) | SPARK | python/pyspark/ | 2022-04-01 to 2022-06-30 | 696 | none | accepted |
| apache/libcloud | rejected | LIBCLOUD | whole repo | 2016-01-01 to 2019-12-31 | 18 | none | rejected: 18 keyed PRs, below 40 in every window tried |
| apache/beam | backup | BEAM | sdks/python/ | 2021-04-01 to 2021-06-30 | 432 | none | spare, used only if a main repo fails |

No window has a CODEOWNERS file, so C5 is not estimable on the pilot (`eval/rules_scope.yaml`) and is tested on
the challenge set (`eval/challenge/README.md`).

## Inclusion rules (fixed before any run)

1. Merged (or script-merged) inside the repository's window.
2. Changes at least one `.py` file under the analysis root.
3. Changes at most 20 files.
4. Not a bot PR (dependency bumps, release automation).
5. Jira key in the title, branch, body or a commit message, except for the `no_key` category.
6. Related PRs (a revert and its original, a follow-up fix) form one case group; a PR counts once.
7. Not a revert (population rule, Dataset Plan (Final)): a PR whose title, after any leading Jira keys and
   `[tags]`, starts with "Revert" is never drawn (`case_groups.is_revert`). The sampling report lists the reverts
   left out per repository. Partial reverts titled that way (for example `[SPARK-...][FOLLOW-UP] Revert some
   changes`) are left out too: their requirement is the earlier PR's.

## Categories and quotas

Assigned from source metadata only, never from CodeAtlas output (`scripts/build_pool.py`). These are sampling
categories, not labels: actual results after labelling are reported separately. Only approvals submitted at or
before the merge count (fix A4).

**Quotas: Dataset Plan (Final), 21 Nov 2026: 9 real cases, 3 per repository** (to be signed off at task 1). The
24-case quotas of 20 Nov (7/6/7/2/2, 8 per repo) are kept for the extension to 24 by the same procedure.

| Category | Quota | Source signal |
|---|---|---|
| supported_approval | 3 | Keyed; approval on the head commit at or before the merge by a listed CODEOWNER, or no CODEOWNERS rule applies; issue unchanged during the PR |
| ownership_gap | 2 | Approval only on an older commit, or owners are teams whose membership at the cutoff is not visible |
| no_approval | 2 | Keyed PR with no approval on the head commit at or before the merge |
| requirement_changed | 1 | Summary or description edited after the first commit and before the merge. A row whose key has only a Created email in the archive (`created_text_only`) cannot be proven unchanged; the sampling report lists such rows separately |
| no_key | 1 | Merged Python PR with no Jira key anywhere |
| **Total** | **9** | exactly 3 per repository |

`no_approval` replaces the former hand-set category (decision B1). Whether an issue's criteria match the code,
including the no-match case, is no longer a sampling category: it is an annotator's judgement, and no-match is
evaluated on the challenge set (CH-11), not on the real pilot.

## Seed and procedure

- Seed: 20261114.
- `scripts/build_pool.py` writes `eval/pool/<repo>_pool.csv`; excluded rows keep their reason. Existing pools are
  brought up to date with `scripts/update_pool.py --history --reviews --links --quality`.
- `scripts/sample_cases.py` (defaults: airflow, arrow, spark):
  1. a deterministic backtracking search over the repo x category count matrix meets every quota and the 3 per
     repo when the pool allows it; otherwise it takes the allocation with the most cases and the report lists
     every shortfall with its reason (never silently underfilled);
  2. inside each cell, a seeded random choice after a preference order: `link_status` verified first, then
     `requirement_quality` explicit_criteria or descriptive_issue over title_only, then `historical_diff_status`
     verified over unverifiable, then `historical_content_status` identical over the rest. The draw is therefore
     preference-weighted inside each cell, not uniformly random, and the report says so;
  2a. **at most one PR per case group** (`eval/case_groups.csv`, below): a PR whose group already has a sampled PR
     is skipped and the next one in the cell is taken; a cell that cannot be filled this way is listed in the
     report under "Related cases";
  3. writes `eval/cases.csv` and `eval/results/sampling_report.md`, which records the seed and the sha256 of each
     pool file, the quality mix, and per repo the cases with one key, several keys and at least one verified key.
     It also lists sampled PRs that share a Jira key, so the team can decide before the official draw whether each
     such pair is one case group.
  4. adds the **rare case** to `eval/cases.csv` as set `rare` (ID AR-R01 or AF-R01): the first PR of the seeded
     order fixed in the Sandbox and Rare-Case Plan, section 5 (arrow #12672, airflow #6949, #6702, #6681, #6563)
     that is in the included pool, not drawn and in no case group with a drawn PR. It is frozen, labelled and
     adjudicated like the 9 and reported in its own row, never pooled with them. A candidate that does not freeze
     cleanly is passed over with `--rare-skip arrow#12672` and the reason logged under "Changes".
  5. **extension to 24** (`--extend`, Silver Labelling Plan, 28 Nov 2026): keeps every row of `eval/cases.csv`
     (the 9 and the rare case) exactly as it is, takes those PRs, the dev cases (`eval/dev_cases.csv`) and every PR
     in a case group with any of them out of the pools, and fills the rest of the 24-case quotas (7/6/7/2/2, 8 per
     repo, so 4/4/5/1/1 and 5 per repo after the 9) with the same allocation, preference order and seed. New IDs
     continue each repo's numbering in merge order (AF-04 to AF-08, AR-04 to AR-08, SP-04 to SP-08). Rare cases
     are added up to 3 in all (`--rare`), the next PRs of the same seeded order, numbered per repo (AF-R01,
     AF-R02). The report goes to `eval/results/sampling_report_extend.md`; the report of the first draw is kept.
     A second `--extend` on 24 cases refuses. Then freeze, `--verify` and build packets as for the 9.
  6. **late-edit rare case** (C6, Silver Labelling Plan section 4): `scripts/late_requirement_edits.py` reads the
     requirement_changed pool rows (not already a case, a dev case or in their case groups; no reverts) and lists
     those whose Jira summary or description was edited after the PR's **last** commit and before the merge, the
     only real way to see C6 VIOLATED. The last commit comes from the cached `eval/pool/raw/<repo>/<pr>/commits.json`
     and the issue from the cached REST copy or the mail archive; a row without them, or with an unknown edit
     history (created_text_only), is listed as unknown, never guessed. Late-edit rows are put in a seeded order
     (seed 20261114) and `--add` appends the first **scorable** one as set `rare` with the next rare ID of its repo.
     Scorable means the late-edited key's link is not uncertain (not found only in the PR description), because
     `prepare_packets.py` scores only verified keys. A row that is not scorable stays in the order, marked, and is
     passed over; the order never changes. The report is `eval/results/late_requirement_edits.md`; if no row is
     scorable, C6 VIOLATED is covered only by the sandbox.

     ```
     python scripts/sample_cases.py --extend
     ```
- Case IDs: AF-01 to AF-03 (Airflow), AR-01 to AR-03 (Arrow), SP-01 to SP-03 (Spark), one rare case (-R01),
  AF-D01 (the dev case). For the extension to 24: AF-01 to AF-08 (Airflow), AR-01 to AR-08 (Arrow), SP-01 to SP-08 (Spark), CH-01 onwards (challenge).
- The sample is drawn only after the team approves the quotas and the baseline policy (`eval/policies/README.md`).

## Case groups

Related PRs (a revert and the PR it reverts, a follow-up fix, two halves of one change) are not independent cases.
`eval/case_groups.csv` (`group_id,repo,pr_number,reason,decided_on`) records the groups **the team decides**; a
shared Jira key alone does not make two PRs one group, it only puts them in the report for a decision. The
sampler takes at most one PR per group, `freeze_case.py` writes the group into `case.yaml` (`case_group`), and
`dev_cases.py` refuses a dev case in the group of a scored case. A PR in two groups is an error.

Decided 28 Nov 2026 (AF-06/07 of the 21 Nov trial draw): airflow #6783 is the revert of #6241 (merged the same
day, both AIRFLOW-3014), so they are one group, G-01. Reverts are excluded from the draw anyway, so only #6241
could be drawn; the group keeps both out if the revert rule ever changes.

## Development cases

Three extra cases, one per repository, outside the 24 (audit 21 Nov), for debugging the freeze, the packets, the
guide and the CodeAtlas runner. **They never enter a reported metric.**

- Chosen **after** the scored draw with `scripts/dev_cases.py --candidates`: included, `historical_diff_status`
  verified, `historical_content_status` not `differs`, `link_status` verified with exactly one key,
  `requirement_quality` explicit_criteria or descriptive_issue, edit history known (not `created_text_only`), at
  most 5 Python files and 10 files in all, and no PR, Jira key or case group shared with a scored case.
- Added with `scripts/dev_cases.py --add <repo> <pr> --reason "..."` into `eval/dev_cases.csv` (same columns as
  `eval/cases.csv`, `set` = dev, IDs AF-D01, AR-D01, SP-D01); `--check` confirms there is no overlap and one per
  repository.
- Frozen with `freeze_case.py --all --cases eval/dev_cases.csv` into `eval/dev_cases/`. A dev case freezes under
  a DRAFT policy; a scored case does not (`eval/policies/README.md`).
- Avoid reverts: they look small but their "requirement" is the reverted PR's, which confuses criteria labels.
  (Airflow #6222, suggested in the audit, is `Revert "[AIRFLOW-5490] ..."`.)

## Labelling batches

| Batch | Labeller A | Labeller B | Adjudicator |
|---|---|---|---|
| 1: Airflow (AF-01 to AF-08) | Yusra | Areej | Saleha |
| 2: Arrow (AR-01 to AR-08) | Areej | Saleha | Yusra |
| 3: Spark (SP-01 to SP-08; was Libcloud) | Saleha | Yusra | Areej |

Superseded for the sprint by the Dataset Plan (Final), 21 Nov 2026: Areej is labeller A and Yusra labeller B on
every case (the dev case, the 9 and the rare case), and Saleha adjudicates every case and never labels. One dev
case (Airflow, `dev_cases.py --check --repos airflow`) replaces the three.

## Shortfalls

Copied from `eval/results/sampling_report.md` after the draw. A trial run on the pools of 20 Nov 2026 (not
written to `eval/cases.csv`) is in `eval/results/dataset_integrity_fixes.md`.

## Changes

| Date | Change | Reason | Agreed by |
|---|---|---|---|
| 17 Nov 2026 | Libcloud rejected; Spark promoted to main; Beam kept as backup | Libcloud has 18 keyed PRs (below 40) in every window | (to agree) |
| 20 Nov 2026 | Hand-set category replaced by no_approval; no-match moved to the challenge set; quotas 7/6/7/2/2 | Decisions B1 and Part C | (to agree) |
| 20 Nov 2026 | Allocation by backtracking with a shortfall table; preference order inside cells | The old greedy draw could underfill a feasible sample | (to agree) |
| 21 Nov 2026 | Case groups (one PR per group), shared-key report, content status in the preference order; three dev cases outside the 24 | Audit of 21 Nov | (to agree) |
| 23 Nov 2026 | 9 cases (3/2/2/1/1, 3 per repo); reverts excluded from the draw and the dev case; seeded rare case added as set `rare`; one Airflow dev case | Dataset Plan (Final) and Sandbox and Rare-Case Plan, 21 Nov 2026, tasks 3 and 4 | (to sign off at task 1) |
| 28 Nov 2026 | airflow #6241 and #6783 (AIRFLOW-3014, original and revert) recorded as case group G-01 | Open decision of 21 Nov, settled before the extension | Yusra, Saleha |
| 28 Nov 2026 | Late-edit check for a C6 rare case (`late_requirement_edits.py`), result in `eval/results/late_requirement_edits.md` | Silver Labelling Plan (FYP-1), section 4 | (to agree) |
| 28 Nov 2026 | Late-edit `--add` passes over rows whose late-edited key is uncertain; AF-R03 is the next scorable row in the unchanged seeded order (airflow #6805, the first, was dropped: AIRFLOW-6240 only in the PR description, no packet) | `prepare_packets.py` on AF-R03, 28 Nov 2026 | (to agree) |
| 28 Nov 2026 | Draw extended from 9 to 24 cases (`--extend`, same seed, pools and rules; the 9 kept); rare cases from 1 to 3 (AF-R01, AF-R02 from the same seeded order). Pool sha256 in `eval/results/sampling_report_extend.md` | Silver Labelling Plan (FYP-1), 28 Nov 2026; silver labelling approved orally by the supervisor, Dr. Ali Zeeshan Ijaz, on 26 Nov 2026 | (to agree) |
