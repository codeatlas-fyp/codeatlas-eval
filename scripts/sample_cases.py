"""Seeded sampling of pilot cases from the pool files (build plan C4, C5 step 2; Part C of the integrity fixes).

Usage:
    python scripts/sample_cases.py                                   # airflow, arrow, spark; seed 20261114
    python scripts/sample_cases.py --cases %TEMP%\\cases.csv --report %TEMP%\\report.md   # try it outside the repo

0. Population. Reverts are excluded before anything else (case_groups.is_revert: the title, after leading Jira
   keys and [tags], starts with "Revert"); the report counts them per repository.
1. Allocation. QUOTAS gives the cases per category (9 in all) and PER_REPO the cases per repo (3). A
   deterministic backtracking search over the repo x category count matrix finds counts that meet every quota
   and every repo total when the pool allows it (each cell at most the included rows in that cell). When it does
   not, it returns the allocation with the most cases (exact, via max-flow) and the report lists every shortfall
   with its reason. The pool is never silently underfilled and the rules are never bent.
2. Choice inside each cell: seeded random (seed 20261114), after a fixed preference order: link_status verified
   first, then requirement_quality explicit_criteria / descriptive_issue over title_only, then
   historical_diff_status verified over unverifiable, then historical_content_status identical over the rest.
   The sample is therefore preference-weighted, not uniformly random. At most one PR per case group
   (eval/case_groups.csv): a PR whose group is already taken is skipped and the next one in the cell is used. The
   report lists sampled PRs that share a Jira key, so the team can decide whether they are one group before the
   official draw.
3. Case IDs (AF-01, AR-01, SP-01 ...) in merge order. Writes the cases file and the report; refuses to overwrite a
   cases file that already has cases unless --force. The report records the seed and the sha256 of each pool file
   (not the date), so the same pools and seed give the same report.
4. Rare case. One PR that changes a governance file is added to the cases file as set "rare" (ID AR-R01, AF-R01
   ...), reported separately and never pooled with the 9: the first PR of RARE_ORDER (the seeded order fixed in
   the Sandbox and Rare-Case Plan, section 5, before the draw) that is in the pool, not drawn and not in a case
   group with a drawn PR. A candidate that does not freeze cleanly is skipped with --rare-skip repo#pr, and the
   reason recorded in eval/SAMPLING.md.

5. Extension (--extend). Keeps every row of the cases file (the 9 pilot cases and the rare case), takes those PRs,
   the dev cases (eval/dev_cases.csv) and every PR in a case group with any of them out of the pools, and fills
   the rest of the 24-case quotas (QUOTAS_24, PER_REPO_24 per repo) with the same allocation, preference order
   and seed. New IDs continue each repo's numbering in merge order (AF-04 ... AF-08). Rare cases are added up to
   --rare (3 with --extend) from the same seeded RARE_ORDER, numbered per repo (AF-R01, AF-R02). Kept rows are
   never changed or re-drawn; a shortfall is listed in the report with its reason, never filled by hand. The
   report goes to eval/results/sampling_report_extend.md so the report of the first draw stays as it was.

Quotas, 3 per repo, the revert rule and the rare case are from the Dataset Plan (Final), 21 Nov 2026; the extension
to 24 and the two extra rare cases from the Silver Labelling Plan, 28 Nov 2026.
"""

from __future__ import annotations

import argparse
import hashlib
import random
from collections import Counter
from itertools import product
from pathlib import Path
from typing import Any

from case_groups import GROUPS_FILE, group_of, is_revert, load_groups, shared_keys
from common import EVAL, load_repos, read_csv, write_csv

# Dataset Plan (Final), 21 Nov 2026: 9 real cases, 3 per repository
QUOTAS = {
    "supported_approval": 3,
    "ownership_gap": 2,
    "no_approval": 2,
    "requirement_changed": 1,
    "no_key": 1,
}
PER_REPO = 3
PLAN = "Dataset Plan (Final), 21 Nov 2026"
# the 24 cases agreed on 20 Nov (eval/SAMPLING.md), reached by --extend (Silver Labelling Plan, 28 Nov 2026)
QUOTAS_24 = {
    "supported_approval": 7,
    "ownership_gap": 6,
    "no_approval": 7,
    "requirement_changed": 2,
    "no_key": 2,
}
PER_REPO_24 = 8
PLAN_EXTEND = "Silver Labelling Plan (FYP-1), 28 Nov 2026: 24 cases, 8 per repo, quotas of 20 Nov"
RARE_EXTEND = 3     # AR-R01 plus the next two of RARE_ORDER (Silver Labelling Plan, section 4)
DEV_FILE = EVAL / "dev_cases.csv"
# Sandbox and Rare-Case Plan, section 5: the 5 pool PRs that change a governance file, shuffled with seed 20261114
RARE_ORDER = [("arrow", "12672"), ("airflow", "6949"), ("airflow", "6702"), ("airflow", "6681"), ("airflow", "6563")]
SEED = 20261114
DEFAULT_REPOS = ["airflow", "arrow", "spark"]
LINK_RANK = {"verified": 0, "title_unchecked": 1, "uncertain": 2}
QUALITY_RANK = {"explicit_criteria": 0, "descriptive_issue": 0, "title_only": 1}
HIST_RANK = {"verified": 0}
CONTENT_RANK = {"identical": 0}


def _case_fields() -> list[str]:
    return (EVAL / "cases.csv").read_text(encoding="utf-8").splitlines()[0].split(",")


# ---------------------------------------------------------------- allocation


def _room(per_repo: int | dict[str, int], repos: list[str]) -> dict[str, int]:
    """Cases each repo may still take: one number for all repos, or one per repo (--extend)."""
    return dict(per_repo) if isinstance(per_repo, dict) else {r: per_repo for r in repos}


def max_total(avail: dict[str, dict[str, int]], repos: list[str], cats: list[str], quotas: dict[str, int],
              per_repo: int | dict[str, int]) -> int:
    """Most cases any allocation can reach: max-flow source -> category (quota) -> repo (cell) -> sink (per_repo)."""
    nodes = ["s", *cats, *repos, "t"]
    cap: dict[tuple[str, str], int] = {}
    for c in cats:
        cap[("s", c)] = quotas[c]
        for r in repos:
            cap[(c, r)] = avail[r][c]
    room = _room(per_repo, repos)
    for r in repos:
        cap[(r, "t")] = room[r]
    for (a, b) in list(cap):
        cap.setdefault((b, a), 0)
    flow = 0
    while True:
        parent = {"s": None}
        queue = ["s"]
        while queue and "t" not in parent:
            u = queue.pop(0)
            for v in nodes:
                if v not in parent and cap.get((u, v), 0) > 0:
                    parent[v] = u
                    queue.append(v)
        if "t" not in parent:
            return flow
        path, v = [], "t"
        while parent[v] is not None:
            path.append((parent[v], v))
            v = parent[v]
        push = min(cap[e] for e in path)
        for a, b in path:
            cap[(a, b)] -= push
            cap[(b, a)] += push
        flow += push


def _splits(total: int, limits: list[int]) -> list[tuple[int, ...]]:
    """Every way to split `total` over the repos within their limits, most even first (deterministic)."""
    out = [s for s in product(*(range(min(total, lim) + 1) for lim in limits)) if sum(s) == total]
    return sorted(out, key=lambda s: (max(s) - min(s), [-x for x in s]))


def allocate(avail: dict[str, dict[str, int]], repos: list[str], quotas: dict[str, int] = QUOTAS,
             per_repo: int | dict[str, int] = PER_REPO) -> dict[str, dict[str, int]]:
    """Counts per repo and category: meets every quota and repo total when feasible, else the most cases.

    Backtracking over the categories (in QUOTAS order); each step tries every split of the category's count over
    the repos. The target is the exact maximum from max_total, so the first allocation found is optimal; the
    order of the tries makes the result deterministic.
    """
    cats = list(quotas)
    target = max_total(avail, repos, cats, quotas, per_repo)

    def bound(i: int, room: dict[str, int]) -> int:
        return min(sum(room.values()), sum(min(quotas[c], sum(min(avail[r][c], room[r]) for r in repos))
                                         for c in cats[i:]))

    def rec(i: int, room: dict[str, int], got: int) -> list[tuple[int, ...]] | None:
        if got == target:
            return [tuple(0 for _ in repos)] * (len(cats) - i)
        if i == len(cats) or got + bound(i, room) < target:
            return None
        c = cats[i]
        limits = [min(avail[r][c], room[r]) for r in repos]
        most = min(quotas[c], sum(limits))
        for n in range(most, -1, -1):           # fill the category as far as possible first
            for split in _splits(n, limits):
                rest = rec(i + 1, {r: room[r] - k for r, k in zip(repos, split)}, got + n)
                if rest is not None:
                    return [split, *rest]
        return None

    found = rec(0, _room(per_repo, repos), 0)
    assert found is not None, "max-flow target must be reachable"
    return {r: {c: found[j][k] for j, c in enumerate(cats)} for k, r in enumerate(repos)}


def shortfalls(avail: dict[str, dict[str, int]], alloc: dict[str, dict[str, int]], repos: list[str],
               quotas: dict[str, int] = QUOTAS, per_repo: int | dict[str, int] = PER_REPO) -> list[dict[str, Any]]:
    """One row per category below its quota and per repo below PER_REPO, with the reason."""
    room = _room(per_repo, repos)
    rows = []
    for c, q in quotas.items():
        got = sum(alloc[r][c] for r in repos)
        if got < q:
            have = {r: avail[r][c] for r in repos}
            if sum(have.values()) < q:
                why = f"only {sum(have.values())} included pool rows in this category ({_fmt(have)})"
            else:
                full = [r for r in repos if have[r] > alloc[r][c]]
                why = (f"{sum(have.values())} rows exist ({_fmt(have)}), but the repos that have more "
                       f"({', '.join(full)}) are already full ({_fmt({r: room[r] for r in full})} cases)")
            rows.append({"what": c, "target": q, "got": got, "reason": why})
    for r in repos:
        got = sum(alloc[r].values())
        if got < room[r]:
            open_rows = {c: avail[r][c] - alloc[r][c] for c in quotas if avail[r][c] > alloc[r][c]}
            why = (f"no more rows in categories with quota left (unused rows only in full categories: "
                   f"{_fmt(open_rows) or 'none'})")
            rows.append({"what": r, "target": room[r], "got": got, "reason": why})
    return rows


def _fmt(d: dict[str, int]) -> str:
    return ", ".join(f"{k} {v}" for k, v in d.items() if v)


# ---------------------------------------------------------------- choice inside a cell


def preference(row: dict[str, str]) -> tuple[int, int, int, int]:
    return (LINK_RANK.get(row.get("link_status", ""), 3), QUALITY_RANK.get(row.get("requirement_quality", ""), 2),
            HIST_RANK.get(row.get("historical_diff_status", ""), 1),
            CONTENT_RANK.get(row.get("historical_content_status", ""), 1))


def choose(pools: dict[str, list[dict[str, str]]], alloc: dict[str, dict[str, int]], repos: list[str],
           seed: int = SEED, groups: dict[tuple[str, str], str] | None = None,
           used_groups: set[str] | None = None) -> dict[str, list[dict[str, str]]]:
    """The PRs of each cell: preference order first, seeded random order among equals; one PR per case group.

    used_groups: groups already taken by kept cases (--extend), so no new PR joins them.
    """
    rng = random.Random(seed)
    groups = groups or {}
    used: set[str] = set(used_groups or ())
    taken: dict[str, list[dict[str, str]]] = {r: [] for r in repos}
    for r in repos:
        for c in QUOTAS:
            cell = sorted((x for x in pools[r] if x["provisional_category"] == c), key=lambda x: int(x["pr_number"]))
            keyed = [(preference(x), rng.random(), x) for x in cell]
            want = alloc[r].get(c, 0)
            for _, _, x in sorted(keyed, key=lambda t: (t[0], t[1])):
                if sum(y["provisional_category"] == c for y in taken[r]) >= want:
                    break
                gid = group_of(groups, r, x["pr_number"])
                if gid and gid in used:
                    continue
                if gid:
                    used.add(gid)
                taken[r].append(x)
    return taken


# ---------------------------------------------------------------- output


def case_row(x: dict[str, str], repo: str, cid: str, case_set: str, cfg: dict[str, Any]) -> dict[str, str]:
    return {
        "case_id": cid, "set": case_set, "repo": repo, "pr_number": x["pr_number"], "pr_url": x["pr_url"],
        "category_provisional": x["provisional_category"], "decision_cutoff_utc": x["merged_at"],
        "base_sha": x.get("base_at_merge") or x.get("api_base_sha", ""),
        "head_sha": x.get("head_at_merge") or x.get("api_head_sha", ""),
        "merge_base_sha": x.get("merge_base_sha", ""), "jira_keys": x["keys_found"],
        "policy_file": f"eval/policies/{repo}.yaml", "analysis_root": cfg["analysis_root"],
        "source_dir": f"eval/cases/{cid}/sources",
    }


def case_rows(taken: dict[str, list[dict[str, str]]], repos: list[str], cfgs: dict[str, Any]) -> list[dict[str, str]]:
    cases = []
    for r in repos:
        prefix = cfgs[r]["case_prefix"]
        for i, x in enumerate(sorted(taken[r], key=lambda x: x["merged_at"]), start=1):
            cases.append(case_row(x, r, f"{prefix}-{i:02d}", "pilot", cfgs[r]))
    return cases


def rare_case(pools: dict[str, list[dict[str, str]]], taken: dict[str, list[dict[str, str]]],
              groups: dict[tuple[str, str], str] | None = None, skip: frozenset[tuple[str, str]] | set[tuple[str, str]] = frozenset(),
              order: list[tuple[str, str]] = RARE_ORDER,
              already: dict[tuple[str, str], str] | None = None) -> tuple[tuple[str, dict[str, str]] | None, list[str]]:
    """The rare case: the first PR of `order` that is in the pool, not drawn and in no group with a drawn PR.

    already: {(repo, pr): case_id} of rare cases chosen before (--extend); they are passed over, not chosen again.
    Returns ((repo, pool row) or None, one line per candidate passed over, with the reason).
    """
    groups = groups or {}
    already = already or {}
    drawn = {(r, x["pr_number"]) for r, rows in taken.items() for x in rows}
    drawn_groups = {group_of(groups, r, pr) for r, pr in drawn} - {""}
    passed: list[str] = []
    for repo, pr in order:
        row = next((x for x in pools.get(repo, []) if x["pr_number"] == pr), None)
        why = (f"already the rare case {already[(repo, pr)]}" if (repo, pr) in already
               else "skipped by --rare-skip (did not freeze cleanly)" if (repo, pr) in skip
               else "not in the included pool rows" if row is None
               else "in the pilot draw" if (repo, pr) in drawn
               else f"case group {group_of(groups, repo, pr)} has a drawn PR"
               if group_of(groups, repo, pr) in drawn_groups else "")
        if not why:
            return (repo, row), passed
        passed.append(f"{repo} #{pr}: {why}")
    return None, passed


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified_keys(row: dict[str, str]) -> int:
    from links import VERIFIED, parse_locations, pool_key_status
    return sum(pool_key_status(v) == VERIFIED for v in parse_locations(row.get("key_locations", "")).values())


def report(seed: int, repos: list[str], pool_files: dict[str, Path], avail, alloc, short, taken,
           groups: dict[tuple[str, str], str] | None = None, reverts: dict[str, list[str]] | None = None,
           rare: tuple[dict[str, str] | None, list[str]] | None = None) -> list[str]:
    cats = list(QUOTAS)
    total = sum(sum(a.values()) for a in alloc.values())
    out = ["# Sampling report", "", f"Seed {seed}; repos {', '.join(repos)}.", "", "Pool files:", ""]
    out += [f"- `{p.relative_to(EVAL.parent).as_posix() if p.is_relative_to(EVAL.parent) else p}` sha256 `{sha256(p)}`"
            for p in pool_files.values()]
    out += ["", f"## Quotas ({PLAN}): {sum(QUOTAS.values())} cases, {PER_REPO} per repo", "",
            "| Category | Quota |", "|---|---|"] + [f"| {c} | {q} |" for c, q in QUOTAS.items()]
    reverts = reverts or {}
    out += ["", "## Reverts excluded", "", "Included pool rows left out because the PR is a revert "
            "(title starts with \"Revert\" after any Jira keys and [tags]):", "", "| Repo | Reverts | PRs |", "|---|---|---|"]
    out += [f"| {r} | {len(reverts.get(r, []))} | {', '.join('#' + n for n in reverts.get(r, [])) or '-'} |"
            for r in repos]
    out += ["", "## Included pool rows per cell", "", "| Repo | " + " | ".join(cats) + " |", "|---" * (len(cats) + 1) + "|"]
    out += [f"| {r} | " + " | ".join(str(avail[r][c]) for c in cats) + " |" for r in repos]
    out += ["", "## Allocation", "", "| Repo | " + " | ".join(cats) + " | Total |", "|---" * (len(cats) + 2) + "|"]
    out += [f"| {r} | " + " | ".join(str(alloc[r][c]) for c in cats) + f" | {sum(alloc[r].values())} |" for r in repos]
    out += [f"| total | " + " | ".join(str(sum(alloc[r][c] for r in repos)) for c in cats) + f" | {total} |"]
    out += ["", f"Total cases: {total} of {sum(QUOTAS.values())}.", "", "## Shortfalls", ""]
    if short:
        out += ["| Category or repo | Target | Got | Reason |", "|---|---|---|---|"]
        out += [f"| {s['what']} | {s['target']} | {s['got']} | {s['reason']} |" for s in short]
    else:
        out += ["None: every quota and every repo total is met."]
    picked = [x for r in repos for x in taken[r]]
    got = {r: {c: sum(x["provisional_category"] == c for x in taken[r]) for c in QUOTAS} for r in repos}
    group_short = [f"{r} {c}: {got[r][c]} of {alloc[r][c]}" for r in repos for c in QUOTAS if got[r][c] < alloc[r][c]]
    out += ["", "## Related cases", "", f"Case groups applied ({GROUPS_FILE.name}): {len(set((groups or {}).values()))}."]
    if group_short:
        out += ["", "Cells left short because every remaining PR shares a group with a sampled one: "
                + "; ".join(group_short) + "."]
    shared = shared_keys([dict(x, repo=x.get("repo", "")) for x in picked])
    out += ["", "Sampled PRs that share a Jira key (decide whether each pair is one case group before the official draw;"
            " sharing a key alone does not make them one):", ""]
    if shared:
        out += ["| Jira key | PRs |", "|---|---|"] + [f"| {k} | {', '.join(v)} |" for k, v in shared]
    else:
        out += ["None."]
    for title, field in (("Requirement quality", "requirement_quality"), ("Link status", "link_status"),
                         ("Historical diff status", "historical_diff_status"),
                         ("Historical content status", "historical_content_status")):
        mix = Counter(x.get(field) or "(none)" for x in picked)
        out += ["", f"## {title} of the sampled cases", "", "| Value | Cases |", "|---|---|"]
        out += [f"| {k} | {v} |" for k, v in sorted(mix.items())]
    out += ["", "## Jira keys per repo (sampled cases)", "",
            "| Repo | One key | Several keys | At least one verified key |", "|---|---|---|---|"]
    for r in repos:
        nkeys = [len([k for k in x["keys_found"].split(";") if k]) for x in taken[r]]
        out.append(f"| {r} | {sum(n == 1 for n in nkeys)} | {sum(n > 1 for n in nkeys)} | "
                   f"{sum(verified_keys(x) > 0 for x in taken[r])} |")
    # a key whose archive has only its Created email (created_text_only) has an unknown edit history: the row
    # cannot be proven unchanged, so its category (anything but requirement_changed) is reported separately
    from scoring import history_unknown
    out += ["", "## Requirement not proven unchanged (edit history unknown)", "",
            "Rows with a created_text_only key: C1 and C6 stay INSUFFICIENT_EVIDENCE for them "
            "(eval/scoring_rules.md), and their category cannot be proven to be 'unchanged'.", "",
            "| Repo | Sampled cases | Cases |", "|---|---|---|"]
    for r in repos:
        unknown = [x for x in taken[r] if history_unknown(x.get("jira_history", ""))]
        out.append(f"| {r} | {len(unknown)} | "
                   f"{', '.join('#' + x['pr_number'] + ' ' + x['provisional_category'] for x in unknown) or '-'} |")
    if rare is not None:
        row, passed = rare
        out += ["", "## Rare case (governance file changed; reported separately, never pooled with the draw)", "",
                "Seeded order fixed before the draw: " + ", ".join(f"{r} #{n}" for r, n in RARE_ORDER) + "."]
        out += [""] + [f"- passed over: {p}" for p in passed] if passed else []
        out += ["", f"Chosen: {row['case_id']} = {row['repo']} #{row['pr_number']} ({row['category_provisional']})."
                if row else "Chosen: none (every candidate was passed over)."]
    return out


# ---------------------------------------------------------------- extension to 24 (--extend)


def extend(kept: list[dict[str, str]], included: dict[str, list[dict[str, str]]], dev: list[dict[str, str]],
           groups: dict[tuple[str, str], str], cfgs: dict[str, Any], repos: list[str], seed: int = SEED,
           skip: frozenset[tuple[str, str]] | set[tuple[str, str]] = frozenset(),
           rare_total: int = RARE_EXTEND) -> dict[str, Any]:
    """The rows to add to `kept` (the cases file as it is) so the pilot reaches QUOTAS_24 and PER_REPO_24.

    Kept and dev PRs, and every PR in a case group with one of them, leave the pools; reverts too. Returns the new
    rows and everything the report needs. Raises SystemExit when a kept row is outside the 24-case quotas.
    """
    pilot = [x for x in kept if x["set"] == "pilot"]
    kept_rare = [x for x in kept if x["set"] == "rare"]
    have = {r: {c: sum(x["repo"] == r and x["category_provisional"] == c for x in pilot) for c in QUOTAS_24}
            for r in repos}
    unknown = sorted({x["category_provisional"] for x in pilot} - set(QUOTAS_24))
    if unknown or {x["repo"] for x in pilot} - set(repos):
        raise SystemExit(f"kept cases outside the 24-case plan: categories {unknown}, repos "
                         f"{sorted({x['repo'] for x in pilot} - set(repos))}")
    quotas = {c: QUOTAS_24[c] - sum(have[r][c] for r in repos) for c in QUOTAS_24}
    room = {r: PER_REPO_24 - sum(have[r].values()) for r in repos}
    if min(quotas.values()) < 0 or min(room.values()) < 0:
        raise SystemExit(f"the kept cases exceed the 24-case quotas (left: {quotas}, per repo: {room})")
    if not sum(quotas.values()):
        raise SystemExit("the pilot already has 24 cases: nothing to extend")
    out_prs = {(x["repo"], x["pr_number"]): f"{x['case_id']} ({x['set']})" for x in [*kept, *dev]}
    out_groups = {group_of(groups, r, pr) for r, pr in out_prs} - {""}
    reverts = {r: [x["pr_number"] for x in rows if is_revert(x)] for r, rows in included.items()}
    removed: list[str] = []
    pools: dict[str, list[dict[str, str]]] = {}
    for r in repos:
        pools[r] = []
        for x in included[r]:
            key, gid = (r, x["pr_number"]), group_of(groups, r, x["pr_number"])
            if is_revert(x):
                continue
            if key in out_prs:
                removed.append(f"{r} #{x['pr_number']}: kept as {out_prs[key]}")
            elif gid in out_groups:
                removed.append(f"{r} #{x['pr_number']}: case group {gid} has a kept or dev case")
            else:
                pools[r].append(x)
    avail = {r: {c: sum(x["provisional_category"] == c for x in pools[r]) for c in QUOTAS_24} for r in repos}
    alloc = allocate(avail, repos, quotas, room)
    short = shortfalls(avail, alloc, repos, quotas, room)
    taken = choose(pools, alloc, repos, seed, groups, used_groups=out_groups)
    rows: list[dict[str, str]] = []
    for r in repos:
        prefix = cfgs[r]["case_prefix"]
        start = sum(x["repo"] == r for x in pilot)
        for i, x in enumerate(sorted(taken[r], key=lambda x: x["merged_at"]), start=start + 1):
            rows.append(case_row(x, r, f"{prefix}-{i:02d}", "pilot", cfgs[r]))
    # rare cases: pass over the kept and newly drawn pilot PRs, their groups, and the rare cases already chosen
    drawn = {r: [*taken[r], *({"pr_number": x["pr_number"]} for x in pilot if x["repo"] == r)] for r in repos}
    already = {(x["repo"], x["pr_number"]): x["case_id"] for x in kept_rare}
    rare_pools = {r: [x for x in included[r] if not is_revert(x)] for r in included}
    rare_rows: list[dict[str, str]] = []
    passed: list[str] = []
    seen = set(already)
    while len(kept_rare) + len(rare_rows) < rare_total:
        pick, why = rare_case(rare_pools, drawn, groups, skip, [o for o in RARE_ORDER if o not in seen],
                              already={})
        passed += [w for w in why if w not in passed]
        if pick is None:
            break
        repo, x = pick
        seen.add((repo, x["pr_number"]))
        n = 1 + sum(y["repo"] == repo for y in [*kept_rare, *rare_rows])
        rare_rows.append(case_row(x, repo, f"{cfgs[repo]['case_prefix']}-R{n:02d}", "rare", cfgs[repo]))
    passed = [f"{r} #{pr}: already the rare case {cid}" for (r, pr), cid in already.items()] + passed
    return {"quotas": quotas, "room": room, "have": have, "avail": avail, "alloc": alloc, "short": short,
            "taken": taken, "rows": rows, "rare_rows": rare_rows, "rare_passed": passed, "reverts": reverts,
            "removed": removed, "out_groups": sorted(out_groups)}


def extend_report(seed: int, repos: list[str], pool_files: dict[str, Path], kept: list[dict[str, str]],
                  dev: list[dict[str, str]], groups: dict[tuple[str, str], str], ext: dict[str, Any],
                  rare_total: int) -> list[str]:
    cats = list(QUOTAS_24)
    pilot = [x for x in kept if x["set"] == "pilot"]
    new = ext["rows"]
    out = ["# Sampling report: extension to 24 cases", "", f"Seed {seed}; repos {', '.join(repos)}; {PLAN_EXTEND}.",
           "", "Pool files:", ""]
    out += [f"- `{p.relative_to(EVAL.parent).as_posix() if p.is_relative_to(EVAL.parent) else p}` sha256 `{sha256(p)}`"
            for p in pool_files.values()]
    out += ["", f"## Quotas: {sum(QUOTAS_24.values())} cases, {PER_REPO_24} per repo", "",
            "| Category | Quota | Kept | To draw |", "|---|---|---|---|"]
    out += [f"| {c} | {QUOTAS_24[c]} | {sum(ext['have'][r][c] for r in repos)} | {ext['quotas'][c]} |" for c in cats]
    out += ["", "## Kept cases (never re-drawn or changed)", "", "| Case | Set | Repo | PR | Category |",
            "|---|---|---|---|---|"]
    out += [f"| {x['case_id']} | {x['set']} | {x['repo']} | #{x['pr_number']} | {x['category_provisional']} |"
            for x in kept]
    out += ["", f"Dev cases kept out of the draw ({DEV_FILE.name}): "
            + (", ".join(f"{x['case_id']} = {x['repo']} #{x['pr_number']}" for x in dev) or "none") + "."]
    out += ["", "## Taken out of the pools", "", f"Case groups of kept or dev cases: "
            f"{', '.join(ext['out_groups']) or 'none'} (groups in {GROUPS_FILE.name}: {len(set(groups.values()))})."]
    out += [""] + [f"- {line}" for line in ext["removed"]]
    out += ["", "Reverts excluded:", "", "| Repo | Reverts | PRs |", "|---|---|---|"]
    out += [f"| {r} | {len(ext['reverts'].get(r, []))} | "
            f"{', '.join('#' + n for n in ext['reverts'].get(r, [])) or '-'} |" for r in repos]
    out += ["", "## Pool rows left per cell", "", "| Repo | " + " | ".join(cats) + " |", "|---" * (len(cats) + 1) + "|"]
    out += [f"| {r} | " + " | ".join(str(ext["avail"][r][c]) for c in cats) + " |" for r in repos]
    out += ["", "## Allocation of the new cases", "", "| Repo | " + " | ".join(cats) + " | New | Room |",
            "|---" * (len(cats) + 3) + "|"]
    out += [f"| {r} | " + " | ".join(str(ext["alloc"][r][c]) for c in cats)
            + f" | {sum(ext['alloc'][r].values())} | {ext['room'][r]} |" for r in repos]
    total = len(pilot) + len(new)
    out += ["", f"New cases: {len(new)} of {sum(ext['quotas'].values())}; pilot total {total} of "
            f"{sum(QUOTAS_24.values())}.", "", "## Shortfalls", ""]
    if ext["short"]:
        out += ["| Category or repo | Target | Got | Reason |", "|---|---|---|---|"]
        out += [f"| {s['what']} | {s['target']} | {s['got']} | {s['reason']} |" for s in ext["short"]]
    else:
        out += ["None: every quota and every repo total is met."]
    out += ["", "## New cases", "", "| Case | Repo | PR | Category | Jira keys | Link | Quality |",
            "|---|---|---|---|---|---|---|"]
    picked = {(r, x["pr_number"]): x for r in repos for x in ext["taken"][r]}
    for row in new:
        x = picked[(row["repo"], row["pr_number"])]
        out.append(f"| {row['case_id']} | {row['repo']} | #{row['pr_number']} | {row['category_provisional']} | "
                   f"{row['jira_keys'] or '-'} | {x.get('link_status') or '-'} | {x.get('requirement_quality') or '-'} |")
    shared = shared_keys([dict(x, repo=x["repo"], jira_keys=x["jira_keys"]) for x in [*pilot, *new]])
    out += ["", "## Pilot cases that share a Jira key", "",
            "Decide whether each pair is one case group before freezing (sharing a key alone does not make them one):",
            ""]
    out += (["| Jira key | PRs |", "|---|---|"] + [f"| {k} | {', '.join(v)} |" for k, v in shared]) if shared \
        else ["None."]
    out += ["", f"## Rare cases (up to {rare_total}; reported separately, never pooled with the 24)", "",
            "Seeded order fixed before the draw: " + ", ".join(f"{r} #{n}" for r, n in RARE_ORDER) + "."]
    out += [""] + [f"- passed over: {p}" for p in ext["rare_passed"]]
    out += [""] + ([f"- added: {x['case_id']} = {x['repo']} #{x['pr_number']} ({x['category_provisional']})"
                    for x in ext["rare_rows"]] or ["- added: none"])
    return out


def extend_main(a: argparse.Namespace) -> int:
    kept = [r for r in read_csv(a.cases) if r.get("case_id")]
    if not [x for x in kept if x["set"] == "pilot"]:
        raise SystemExit(f"{a.cases} has no pilot cases to extend; run the first draw without --extend")
    cfgs = load_repos()
    pool_files = {r: a.pool_dir / f"{r}_pool.csv" for r in a.repos}
    included = {r: [x for x in read_csv(p) if x["included"] == "yes"] for r, p in pool_files.items()}
    dev = [r for r in read_csv(a.dev_cases) if r.get("case_id")] if a.dev_cases.exists() else []
    groups = load_groups()
    skip = {tuple(s.split("#", 1)) for s in a.rare_skip}
    rare_total = RARE_EXTEND if a.rare is None else a.rare
    ext = extend(kept, included, dev, groups, cfgs, a.repos, a.seed, skip, rare_total)
    write_csv(a.cases, [*kept, *ext["rows"], *ext["rare_rows"]], _case_fields())
    lines = extend_report(a.seed, a.repos, pool_files, kept, dev, groups, ext, rare_total)
    report_path = a.report or EVAL / "results" / "sampling_report_extend.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", nargs="+", default=DEFAULT_REPOS)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--pool-dir", type=Path, default=EVAL / "pool")
    ap.add_argument("--cases", type=Path, default=EVAL / "cases.csv")
    ap.add_argument("--report", type=Path, default=None,
                    help="default eval/results/sampling_report.md (sampling_report_extend.md with --extend)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--rare-skip", action="append", default=[], metavar="REPO#PR",
                    help="a rare-case candidate that did not freeze cleanly (repeatable), e.g. arrow#12672")
    ap.add_argument("--extend", action="store_true",
                    help="keep the cases file and draw the rest of the 24 (Silver Labelling Plan, 28 Nov 2026)")
    ap.add_argument("--dev-cases", type=Path, default=DEV_FILE, help="dev cases kept out of the draw (--extend)")
    ap.add_argument("--rare", type=int, default=None, help=f"rare cases in all with --extend (default {RARE_EXTEND})")
    a = ap.parse_args(argv)
    if a.extend:
        return extend_main(a)
    if a.rare is not None:
        ap.error("--rare only works with --extend")
    a.report = a.report or EVAL / "results" / "sampling_report.md"

    if [r for r in read_csv(a.cases) if r.get("case_id")] and not a.force:
        raise SystemExit(f"{a.cases} already has cases; use --force only before any evidence is frozen")
    cfgs = load_repos()
    pool_files = {r: a.pool_dir / f"{r}_pool.csv" for r in a.repos}
    included = {r: [x for x in read_csv(p) if x["included"] == "yes"] for r, p in pool_files.items()}
    reverts = {r: [x["pr_number"] for x in rows if is_revert(x)] for r, rows in included.items()}
    pools = {r: [x for x in rows if not is_revert(x)] for r, rows in included.items()}
    avail = {r: {c: sum(x["provisional_category"] == c for x in pools[r]) for c in QUOTAS} for r in a.repos}
    alloc = allocate(avail, a.repos)
    short = shortfalls(avail, alloc, a.repos)
    groups = load_groups()
    taken = choose(pools, alloc, a.repos, a.seed, groups)
    rows = case_rows(taken, a.repos, cfgs)
    skip = {tuple(s.split("#", 1)) for s in a.rare_skip}
    pick, passed = rare_case(pools, taken, groups, skip)
    rare_row = None
    if pick is not None:
        repo, x = pick
        rare_row = case_row(x, repo, f"{cfgs[repo]['case_prefix']}-R01", "rare", cfgs[repo])
        rows.append(rare_row)
    write_csv(a.cases, rows, _case_fields())
    lines = report(a.seed, a.repos, pool_files, avail, alloc, short, taken, groups, reverts, (rare_row, passed))
    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
