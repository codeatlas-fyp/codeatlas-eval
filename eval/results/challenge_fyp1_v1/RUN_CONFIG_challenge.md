# RUN_CONFIG: challenge (sandbox) scoring FYP-1 v1

Everything needed to reproduce `eval/results/challenge_fyp1_v1.md`. Run date: 2 Dec 2026 UTC (3 Dec local, UTC+5;
per-case UTC timestamps are in each `run/run.json`). Paths are relative to the codeatlas-eval clone; `<home>` is the
user's home folder on the run machine (the real paths are not committed).

**This is the challenge set only. It is separate from the real-case baseline (`eval/results/governance_fyp1_v1`)
and is never pooled with it.**

## 1. Pinned versions

| Item | Value |
|---|---|
| codeatlas-eval | branch `feature/challenge-runs`, head **`8de0c43a91122ef8107e765f3b049bfbb2cbfb0f`** at the integrity checks and the run = `feature/governance-scoring` (5b5aa42, PR #9's runner and scorer) merged with `feature/dataset-collection-yusra` (52ad515, which includes PR #8). The runner fix (§4) was applied to the working tree before the second run and is committed with these results |
| PR #8 (CH cases) | merged 2 Dec 2026, merge commit `52ad515d17b1c739bfed80939a80bc9fbc2a2ec6`; approvals: YusraM-100 (GitHub, on 0b4a4fd), Areej (written review, recorded on the PR) |
| CodeAtlas | **`aefd533ab3f4b5881516304301ba85ac2a6716f2`** (demo SHA; tip of `origin/integration/fyp1-verified`, merge of PR #59), tree `75591fec2743a3228091fb2e86299bfff3a6e362` |
| CodeAtlas source used | `<home>\Documents\challenge-build\codeatlas-aefd533\` = `git archive aefd533` from the `codeatlas-review` clone, after `git fetch origin` and `git rev-parse --verify aefd533^{commit}` |
| CodeAtlas version / extractors (every bundle) | `codeatlas_version 0.1.0`; calls@0.3.0, code@0.1.0, criteria@0.1.0, governance@0.1.0, keys@0.1.0, semantic-run@1 |
| Ruleset (every verdict) | `C1@1-frozen4,C2@1,C3@1-frozen4,C4@1-frozen4,C5@3,C6@1-frozen4,C7@0-stub-frozen4,C8@1-frozen4,C9@4` |
| Model ids in bundles | `[]`; MiniLM and CodeT5+ recorded as "disabled (bm25_only)"; no criteria exist in frozen v4, so nothing is ranked |
| CodeAtlas Python | 3.12.12, the `codeatlas-semantic` venv, reused as in V1 (§3) |
| Scoring Python | 3.14.3, PyYAML 6.0.3 |
| OS / Git | Windows 11 Pro 10.0.26100 (`platform.platform()` in each run.json); Git 2.53.0.windows.2 |
| Policy | each case's `sources/effective_policy.yaml` = `eval/policies/sandbox.yaml`, sha256 `8aa9103e367aea6d5b8b0552f5c0f2a686fe87a88ee6ea07c6167e6375feec1b` (all 13) |
| Cutoff | each case's `decision_cutoff_utc` (PR merged_at) in `case.yaml`, read by CodeAtlas |
| Sandbox clone | `eval/repos/sandbox` (gitignored), full clone of `codeatlas-fyp/codeatlas-sandbox` (not partial; 0 missing objects). Not re-cloned or fetched: it already held every pinned SHA |

## 2. Integrity (before the run)

Raw outputs: `integrity/` (copied from the session scratchpad before the run fix; a byte-identical backup, with the
original local path, is in `<home>\Documents\challenge-build\challenge-run-records\`).

| Check | Result | File |
|---|---|---|
| SHA-256 of `challenge-build\challenge-sources.zip` | `12d90472005ad5b73cc1cac95e3c890358ba55a0cec02a7ee1fb835fd9301e50` (expected value: match) | `integrity/archive_sha.txt` |
| Files in the archive | 179 (179 entries, no directories), 13 cases CH-01 … CH-18-R | `integrity/archive_count.txt` |
| `python scripts/freeze_case.py --verify --out eval/challenge` | `13 OK, 0 INVALID, 0 with stale labels` (exit 0) | `integrity/verify.txt` |
| codeatlas-eval head | `8de0c43a91122ef8107e765f3b049bfbb2cbfb0f` | `integrity/eval_head.txt` |
| Pinned SHAs, `git -C eval/repos/sandbox rev-parse --verify --quiet "<sha>^{commit}"` vs case.yaml (base_at_merge, head_at_merge, merge_base_sha, merge_commit_sha) | **52/52 match** | `integrity/pinned_shas.md` |

Commands:

```
sha256sum <home>/Documents/challenge-build/challenge-sources.zip
python -I -c "import zipfile ...; count non-directory entries and CH-* folder names"   # archive_count.txt
python scripts/freeze_case.py --verify --out eval/challenge
git rev-parse HEAD
```

## 3. Environment: aefd533 source on the existing venv (as in V1)

As in V1 (governance_fyp1_v1/RUN_CONFIG.md §3), nothing was installed: the venv of the `codeatlas-semantic` clone
(locked to b0a605b) runs the aefd533 `src/` placed first on `sys.path` (`python -I`).

1. The venv still matches its lock: `uv sync --frozen --dry-run` in that clone → "Audited 98 packages … Would make no changes".
2. `git diff bd13777 aefd533 -- uv.lock pyproject.toml` is empty, so V1's lockfile argument (bd13777 only adds
   alembic, sqlalchemy, psycopg, cryptography, mako, tzdata, filelock) carries over unchanged.
3. With the venv's interpreter and aefd533 first on the path:
   ```
   python -I -c "import sys; sys.path.insert(0, r'<aefd533>/src'); import codeatlas.cli, codeatlas.pipeline,
     codeatlas.collect.frozen, codeatlas.evaluate.rules; print(sys.version.split()[0]); print(codeatlas.cli.__file__);
     print(sorted({m.split('.')[0] for m in sys.modules if m.split('.')[0] in
     ('sqlalchemy','alembic','psycopg','cryptography','mako')}))"
   -> 3.12.12
   -> <home>\Documents\challenge-build\codeatlas-aefd533\src\codeatlas\cli.py
   -> []
   ```
4. bd13777 → aefd533 (`git log --oneline bd13777..aefd533`, 7 commits): C9@4 (labelled semantic suggestions),
   `schema/test_paths.py` (shared test-file rule incl. conftest.py), web/frontend provenance display,
   `scripts/prepare_case.py` using the shared rule. `src/codeatlas/collect/frozen.py` is unchanged, so the runner's
   loader-error labels (`LOADER_ERRORS`, frozen.py:371/425) still apply.

## 4. Runner fix between the two attempts

**Attempt 1 (kept as `eval/challenge/<ID>/run/run.trial1.{json,log}`).** All 13 cases failed in ~1 s with
`error (ConfigError): Frozen case local repository is unavailable.` (exit 4), raised at
`src/codeatlas/collect/frozen.py:307-310` because `--repo-path eval/repos/codeatlas-sandbox` does not exist.
Cause: `scripts/run_governance_cases.py` (PR #9, line 127) took the clone folder as the last part of `case.yaml`
`repo:` (`codeatlas-fyp/codeatlas-sandbox` → `codeatlas-sandbox`); the clone, and its `name` in `eval/repos.json`,
is `sandbox`. For V1 the rule happened to give the right folder (`apache/airflow` → `airflow`). Runner output:
`integrity/runner_stdout_trial1.txt`.

**Fix (team decision at the checkpoint, 3 Dec 2026).** `repo_folder()` looks the folder up in `eval/repos.json` by its
`github` field (exactly one entry, else the runner stops); the command building moved into `build_command()`,
unchanged otherwise. `tests/test_run_governance_cases.py` checks that all 29 V1 cases (28 scored + AF-D01) map to
the same folder as the old rule (airflow/arrow/spark), that `build_command` reproduces the `command` recorded in every
committed V1 `run.json` byte-for-byte, that the executed `--repo-path` is the V1 clone, and that the 13 CH cases use
`eval/repos/sandbox`. No V1 file was re-run or changed.

**Attempt 2 (the scored run).** Same CodeAtlas commit, policy, cutoff, store and flags; only the repo path differs.
All 13 `status: ok`. No case was run a third time.

Known runner behaviour, not changed: `run.json` `"set"` is `"scored"` for every non-dev folder, including the CH
cases (`run_governance_cases.py`, `record["set"]`); the challenge scorer does not read that field. Listed as a known runner issue for a later fix (report §5).

## 5. Commands

Run (from the codeatlas-eval root; the runner stops before a case if the store drive has < 500 MB free; C: had
3.17 GB free before Phase B and before each attempt):

```
python scripts/run_governance_cases.py eval/challenge/CH-01 eval/challenge/CH-02 eval/challenge/CH-03 \
    eval/challenge/CH-06 eval/challenge/CH-08 eval/challenge/CH-10 eval/challenge/CH-11 eval/challenge/CH-13 \
    eval/challenge/CH-14 eval/challenge/CH-15 eval/challenge/CH-16 eval/challenge/CH-17 eval/challenge/CH-18-R \
    --allow-challenge \
    --codeatlas-src <home>/Documents/challenge-build/codeatlas-aefd533/src \
    --codeatlas-sha aefd533ab3f4b5881516304301ba85ac2a6716f2 \
    --python <home>/Documents/codeatlas-semantic/.venv/Scripts/python.exe \
    --store <home>/Documents/challenge-build/challenge-store
```

Each case's CodeAtlas command (as in its `run.json` `command`):
`codeatlas collect-frozen --case eval/challenge/<ID> --repo-path eval/repos/sandbox --store <store>`,
executed as `<venv python> -I -c "import sys; sys.path.insert(0, '<aefd533>/src'); from codeatlas.cli import app; app(prog_name='codeatlas')" collect-frozen ...`,
with env vars containing TOKEN, SECRET, PASSWORD, AUTH, JIRA or GITHUB removed and `HF_HUB_OFFLINE=1`,
`TRANSFORMERS_OFFLINE=1` set. Runner output: `integrity/runner_stdout.txt` (start time `integrity/run_started.txt`).

Score, audit, test:

```
python scripts/score_challenge.py                       # writes eval/results/challenge_fyp1_v1/*.csv, metrics.json
python scripts/audit_private.py eval/challenge/*/run/* eval/results/challenge_fyp1_v1/* eval/results/challenge_fyp1_v1/integrity/*
                                                        # 70 files checked, 0 problem(s)
python scripts/freeze_case.py --verify --out eval/challenge   # 13 OK after the run as well
python -m unittest discover -s tests                     # whole suite OK (count in the PR)
```

## 6. Local paths in the committed files

The run files (`run.json`, `run.log`, `run.trial1.*`) contain no local path (no traceback was produced). The only
local path in the committed outputs was in `integrity/archive_sha.txt` (`sha256sum` echoes the file name); its
user-folder prefix was replaced by `<home>`. The original is in `challenge-run-records\archive_sha.txt`; raw copies
of every run file are in `challenge-run-records\runs\<ID>\`.

## 7. Outputs

- `eval/challenge/<ID>/run/run.json`, `run.log` (attempt 2) and `run.trial1.json`, `run.trial1.log` (attempt 1).
- Full bundles: `<home>\Documents\challenge-build\challenge-store\<bundle_hash>\{bundle.json,verdict.json}` (13 bundles,
  368 KB; outside the repository and any package: they hold commit messages and people).
- `eval/results/challenge_fyp1_v1.md`; `eval/results/challenge_fyp1_v1/`: `rule_comparisons.csv`, `verdicts.csv`,
  `confusion_rules.csv`, `confusion_verdict.csv`, `runs.csv`, `metrics.json`, `rehearsal_CH-18-R_rules.csv`,
  `rehearsal_CH-18-R_verdict.csv`, `integrity/`.

## Rescore, 4 Dec 2026 (no new run)

The same 13 `run/run.json` files were rescored with the corrected `scripts/score_challenge.py`:

- Every metric now uses the full denominator. A failed run, or a run made with a different CodeAtlas revision, counts as a mismatch (`NO_RESULT` in the confusion tables) instead of being dropped.
- The `agreement_excluding_structural` and `agreement_excluding_structural_only_cases` figures were removed: they filtered disagreements out of the denominator. Structural mismatches are now reported as a share of all comparisons (`structural_share_of_comparisons`).
- Each run's `codeatlas_sha` must equal the scored revision (`--codeatlas-sha`, default `aefd533`); otherwise the run is listed under `rejected_revision` and the script exits with status 1. All 13 runs were made with `aefd533`, so none was refused.

The headline numbers did not change, because no run failed: verdict 7/12 (0.583, Wilson 95% [0.320, 0.807]), 5 of the 5 mismatches structural only; C2 and C5 12/12. Only `metrics.json` changed (new keys, the `NO_RESULT` label and the removed "excluding" figures).

## Rescore 2, 4 Dec 2026 (FINAL_AUDIT acceptance, no new run)

The same 13 runs were rescored after the scorer was checked against the audit's acceptance criteria:

- **TECH-005 (eligibility):** the frozen-v4 structural source is now recorded on every rule row, matched or not, so a matched and a mismatched row with the same missing source get the same disposition. `per_rule.<rule>.structural_source_rows` gives the matched and mismatched counts. Unconditional agreement stays reported with its denominator: all rules 32/108, verdict 7/12.
- **TECH-007 (deciding rule):** `same_deciding_rule` measured overlap (CH-08 expected C2 and returned C2 and C9, which counted as the same). It is replaced by `deciding_rule_overlap` and `deciding_rule_exact`, and the verdict reports both: overlap 5/12 (0.417, Wilson 95% [0.193, 0.680]), exact rule-set agreement 4/12 (0.333, [0.138, 0.609]). The deciding rules are read from the EXPECTED.md verdict line, so the parser's scope applies.
- **TECH-016 (run identity):** besides the CodeAtlas revision, each run's `case_id` must be its folder and its `policy_sha256` must be the hash of `eval/policies/sandbox.yaml` (LF or CRLF checkout). A missing, null, empty or mismatched case id or policy hash is refused: it is listed under `rejected_case_or_policy`, counted as a mismatch, and the script exits with status 1. The policy file is required; without it nothing is scored. All 13 runs passed.
- **Manifest authority (Areej's PR #11 review, 5 Dec):** `eval/challenge/cases.csv` decides which cases are counted (a `demo_rehearsal` row is not counted; there is no hardcoded rehearsal list). Scoring stops (`CohortError`, exit 1, nothing written) when the manifest is missing, has an empty or duplicate case id or a row outside the `challenge` set, a case folder has no row or no run, a row has no folder, or a run is labelled anything but the runner's `scored`. Every run's own `set` field says `scored`, including the rehearsal CH-18-R, because the runner labels every non-dev run that way; this is reported in `cohort_check`, not refused. Rescoring the committed runs with these checks reproduces every committed CSV byte for byte and every metric unchanged (7/12 verdicts, 32/108 rules); only `cohort_check` gains fields (`tests/test_score_challenge.py::CommittedResultsTest`).

Headline numbers are unchanged. The overlap and exact figures are new names for what was measured, not new results.
