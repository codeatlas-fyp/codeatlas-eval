"""Find pool PRs whose requirement was edited after the PR's last commit and before its merge (late-edit rare case).

Usage:
    python scripts/late_requirement_edits.py                 # list only; writes eval/results/late_requirement_edits.md
    python scripts/late_requirement_edits.py --add           # also add the first candidate to eval/cases.csv as set "rare"

Silver Labelling Plan (28 Nov 2026), section 4: a requirement edited after the PR's last commit and before the merge is
the only real way to see C6 VIOLATED. flag_requirement_changes.py marks a row requirement_changed for an edit at any
time after the FIRST commit; this script narrows that to edits after the LAST commit, so it only reads the
requirement_changed rows (an edit after the last commit is always after the first one).

For each included, non-revert requirement_changed row with a Jira key, not already a case (eval/cases.csv), not a dev
case (eval/dev_cases.csv) and in no case group with one of them:

- last commit = the latest committer date in the cached eval/pool/raw/<repo>/<pr>/commits.json (built on this machine
  by build_pool.py; a row without it is listed as unknown, never guessed);
- the issue comes from the cached REST copy or the mailing-list archive (common.jira_issue_for), the same source the
  pool used; a key whose edit history is unknown (created_text_only) makes the row unknown;
- late edit = a changelog entry that changes summary or description with last_commit < time <= merged_at.

Rows with a late edit are put in a seeded order (seed 20261114: sorted by repo and PR number, then shuffled), fixed
before anyone looks at them. The report lists every row with its status and reason. With --add the first one in
that order whose late-edited key is scorable is appended to the cases file as set "rare" with the next rare ID of its repo (AF-R03, AR-R02, SP-R01 ...); freeze it
with freeze_case.py like any other case. If there is none, the report says so and C6 VIOLATED is covered only by the
sandbox.

Scorable: a key whose pool link status (links.pool_key_status, from where the key was found) is not "uncertain".
prepare_packets.py scores only verified keys, so a late edit on a key found only in the PR description (airflow #6805,
AIRFLOW-6240, 28 Nov 2026) can never show C6 VIOLATED. Such a row stays in the seeded order, marked "not scorable",
and --add moves on to the next row; the order itself never changes.
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime
from pathlib import Path
from typing import Any

import common
from case_groups import group_of, is_revert, load_groups
from common import EVAL, load_repos, read_csv, write_csv
from jira_archive import CREATED_TEXT_ONLY, reconstruct_at
from links import UNCERTAIN, parse_locations, pool_key_status
from sample_cases import DEFAULT_REPOS, DEV_FILE, SEED, _case_fields, case_row

LATE = "late_edit"
NOT_LATE = "edited_before_last_commit"
UNKNOWN = "unknown"


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00").replace("+0000", "+00:00"))


def last_commit_time(commits: list[dict[str, Any]]) -> str | None:
    """The latest committer date of the PR's commits (ISO), or None when there are no commits."""
    dates = [c["commit"]["committer"]["date"] for c in commits if c.get("commit", {}).get("committer", {}).get("date")]
    return max(dates, key=ts) if dates else None


def late_edit_times(issue: dict[str, Any], last_commit: str, merged_at: str) -> list[str]:
    """Times of summary or description edits with last_commit < time <= merged_at, oldest first."""
    out = []
    for h in issue.get("changelog", {}).get("histories", []):
        at = ts(h["created"])
        if ts(last_commit) < at <= ts(merged_at) and any(
                i.get("field") in ("summary", "description") for i in h.get("items", [])):
            out.append(h["created"])
    return sorted(out, key=ts)


def seeded_order(candidates: list[tuple[str, str]], seed: int = SEED) -> list[tuple[str, str]]:
    """(repo, pr) pairs sorted by repo and PR number, then shuffled with the seed: fixed before anyone looks."""
    order = sorted(candidates, key=lambda c: (c[0], int(c[1])))
    random.Random(seed).shuffle(order)
    return order


def scorable_keys(row: dict[str, str]) -> set[str]:
    """Keys of the row whose pool link status is not uncertain (found in a commit, the branch, the merge commit or the
    title). A key with no recorded location counts as uncertain."""
    where = parse_locations(row.get("key_locations", ""))
    return {k for k, locs in where.items() if pool_key_status(locs) != UNCERTAIN}


def late_keys(reason: str) -> set[str]:
    """Keys named in a late_edit reason ('...; edited KEY time, KEY time')."""
    _, _, edits = reason.partition("; edited ")
    return {e.split()[0] for e in edits.split(", ") if e}


def check_row(cfg: dict[str, Any], row: dict[str, str], raw_dir: Path) -> tuple[str, str]:
    """(status, reason) for one requirement_changed row."""
    commits_file = raw_dir / row["pr_number"] / "commits.json"
    if not commits_file.exists():
        return UNKNOWN, "no cached commits.json (pool built on another machine?)"
    last = last_commit_time(json.loads(commits_file.read_text(encoding="utf-8")))
    if last is None:
        return UNKNOWN, "commits.json has no commits"
    found: list[str] = []
    for key in [k for k in row["keys_found"].split(";") if k]:
        try:
            issue = common.jira_issue_for(cfg, key, row["pr_number"])
        except Exception as e:  # noqa: BLE001 - record, do not guess
            return UNKNOWN, f"{key} not readable ({e})"
        if reconstruct_at(issue, row["merged_at"])["status"] == CREATED_TEXT_ONLY:
            return UNKNOWN, f"{key} edit history unknown (created_text_only)"
        found += [f"{key} {t}" for t in late_edit_times(issue, last, row["merged_at"])]
    if found:
        return LATE, f"last commit {last}, merged {row['merged_at']}; edited " + ", ".join(found)
    return NOT_LATE, f"no summary or description edit between the last commit ({last}) and the merge"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", nargs="+", default=DEFAULT_REPOS)
    ap.add_argument("--pool-dir", type=Path, default=EVAL / "pool")
    ap.add_argument("--cases", type=Path, default=EVAL / "cases.csv")
    ap.add_argument("--dev-cases", type=Path, default=DEV_FILE)
    ap.add_argument("--report", type=Path, default=EVAL / "results" / "late_requirement_edits.md")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--add", action="store_true", help="append the first candidate to the cases file as set rare")
    a = ap.parse_args(argv)

    cfgs = load_repos()
    kept = [r for r in read_csv(a.cases) if r.get("case_id")]
    dev = [r for r in read_csv(a.dev_cases) if r.get("case_id")] if a.dev_cases.exists() else []
    groups = load_groups()
    taken = {(r["repo"], r["pr_number"]) for r in [*kept, *dev]}
    taken_groups = {group_of(groups, r, pr) for r, pr in taken} - {""}

    results: list[dict[str, str]] = []
    rows_by_key: dict[tuple[str, str], dict[str, str]] = {}
    for repo in a.repos:
        cfg = common.repo_cfg(repo)
        raw_dir = a.pool_dir / "raw" / cfg["name"]
        for row in read_csv(a.pool_dir / f"{repo}_pool.csv"):
            if (row["included"] != "yes" or row["provisional_category"] != "requirement_changed"
                    or not row["keys_found"] or is_revert(row)):
                continue
            pr = row["pr_number"]
            if (repo, pr) in taken:
                status, why = "skipped", "already a case"
            elif group_of(groups, repo, pr) in taken_groups:
                status, why = "skipped", f"case group {group_of(groups, repo, pr)} has a case"
            else:
                status, why = check_row(cfg, row, raw_dir)
            results.append({"repo": repo, "pr": pr, "keys": row["keys_found"], "status": status, "reason": why})
            rows_by_key[(repo, pr)] = row
            print(f"{repo} #{pr}: {status} - {why}")

    late = seeded_order([(r["repo"], r["pr"]) for r in results if r["status"] == LATE], a.seed)
    reasons = {(r["repo"], r["pr"]): r["reason"] for r in results}
    usable = [c for c in late if late_keys(reasons[c]) & scorable_keys(rows_by_key[c])]
    out = ["# Late requirement edits (C6 rare case)", "",
           f"Seed {a.seed}; repos {', '.join(a.repos)}. Requirement_changed pool rows, checked for a summary or "
           "description edit after the PR's last commit and before the merge (Silver Labelling Plan, section 4).", "",
           "| Repo | PR | Keys | Status | Reason |", "|---|---|---|---|---|"]
    out += [f"| {r['repo']} | #{r['pr']} | {r['keys']} | {r['status']} | {r['reason']} |" for r in results]
    counts = {s: sum(r["status"] == s for r in results) for s in (LATE, NOT_LATE, UNKNOWN, "skipped")}
    out += ["", "Counts: " + ", ".join(f"{k} {v}" for k, v in counts.items()) + ".", "",
            "## Seeded order of the late-edit rows", ""]
    none = ("None: the pool has no late requirement edit with a known history, so C6 VIOLATED is covered only by "
            "the sandbox.")
    if counts[UNKNOWN]:
        none += (f" {counts[UNKNOWN]} row(s) could not be checked (status unknown above); run this on the machine "
                 "that holds eval/pool/raw/ before relying on that.")
    out += [f"{i}. {r} #{pr}" + ("" if (r, pr) in usable else " - not scorable: the late-edited key's link is uncertain")
            for i, (r, pr) in enumerate(late, start=1)] or [none]
    if late and not usable:
        out += ["", "None of the late-edit rows has a scorable late-edited key, so C6 VIOLATED is covered only by the "
                "sandbox."]
    elif usable and a.add:
        repo, pr = usable[0]
        prefix = cfgs[repo]["case_prefix"]
        n = 1 + sum(r["set"] == "rare" and r["repo"] == repo for r in kept)
        new = case_row(rows_by_key[(repo, pr)], repo, f"{prefix}-R{n:02d}", "rare", cfgs[repo])
        write_csv(a.cases, [*kept, new], _case_fields())
        out += ["", f"Added: {new['case_id']} = {repo} #{pr} (set rare) to {a.cases.name}."]
    elif usable:
        out += ["", f"First candidate: {usable[0][0]} #{usable[0][1]}. Run again with --add to add it as a rare case."]
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[-3:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
