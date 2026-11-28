"""Check a machine is ready for silver labelling, before the first case (Silver Labelling Plan, section 6).

Usage:
    python scripts/preflight_silver.py S            # Saleha
    python scripts/preflight_silver.py Y --fetch    # Yusra; --fetch also fetches missing PR heads into eval/repos/

Checks, for every case in eval/cases.csv plus the dev case AF-D01:
- PyYAML is installed, the shared skill is present, and the branch is silver/<L>;
- the case folder, its complete manifest and its sources/ exist, no LABELS_STALE.txt, freeze_case --verify is OK;
- the local clone eval/repos/<repo> exists and holds head_at_merge (with --fetch, a missing PR head is fetched once
  with `git fetch origin +refs/pull/<n>/head:refs/pull/<n>/head`);
- check_silver.py can compute the case's facts (no crash on its files).
Prints the skill fingerprint both labellers must see as the same value (sha256 of SKILL.md with CRLF read as LF, so
Windows and Linux checkouts agree). Exit 0 = ready. Never contacts Jira; GitHub only with --fetch (read only).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
SKILL = ROOT / ".claude" / "skills" / "codeatlas-silver-label" / "SKILL.md"


def skill_fingerprint(path: Path = SKILL) -> str:
    """sha256 of the skill with line endings normalised, so a CRLF and an LF checkout give the same value."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def case_dirs() -> list[Path]:
    with (ROOT / "eval" / "cases.csv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("case_id")]
    out = [ROOT / "eval" / ("dev_cases" if r.get("set") == "dev" else "cases") / r["case_id"] for r in rows]
    dev = ROOT / "eval" / "dev_cases" / "AF-D01"
    if dev not in out:
        out.append(dev)
    return out


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("labeller", choices=["S", "Y"])
    ap.add_argument("--fetch", action="store_true", help="fetch a missing PR head into the local clone (read only)")
    a = ap.parse_args(argv)
    problems: list[str] = []

    try:
        import yaml  # noqa: F401
    except ImportError:
        print("PyYAML missing: pip install pyyaml")
        return 1
    import check_silver as cs
    import freeze_case as fc

    if not SKILL.is_file():
        problems.append(f"skill missing: {SKILL.relative_to(ROOT)} (is feature/silver-labelling merged?)")
    else:
        print(f"skill fingerprint: {skill_fingerprint()}  (both labellers must see the same value)")
    branch = git(ROOT, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != f"silver/{a.labeller}":
        problems.append(f"on branch {branch!r}; label on silver/{a.labeller}")

    print(f"\n{'case':8} {'verify':8} {'sources':8} {'head':10} facts")
    for d in case_dirs():
        row = [d.name]
        if not (d / "case.yaml").is_file():
            problems.append(f"{d.name}: case folder missing (are PR #3 and PR #4 merged into your branch?)")
            print(f"{d.name:8} missing")
            continue
        errs = fc.verify_case(d)
        row.append("OK" if not errs else "INVALID")
        if errs:
            only_case_yaml = all("case.yaml" in e for e in errs)
            problems.append(f"{d.name}: --verify " + ("case.yaml checksum only (line endings, CA-17)" if only_case_yaml
                                                      else "; ".join(errs[:3])))
        row.append("yes" if (d / "sources").is_dir() else "MISSING")
        if row[-1] == "MISSING":
            problems.append(f"{d.name}: sources/ missing: unzip the Drive source zips at the repo root")
        case = cs.Case(d)
        repo = ROOT / "eval" / "repos" / str(case.meta.get("repo", "")).split("/")[-1]
        head = str(case.meta.get("head_at_merge", ""))
        if not (repo / ".git").exists():
            row.append("NO CLONE")
            problems.append(f"{d.name}: no clone at {repo.relative_to(ROOT).as_posix()}: git clone --filter=blob:none "
                            f"https://github.com/{case.meta.get('repo')}.git {repo.relative_to(ROOT).as_posix()}")
        else:
            has = git(repo, "cat-file", "-e", f"{head}^{{commit}}").returncode == 0
            if not has and a.fetch:
                n = case.meta.get("pr_number")
                git(repo, "fetch", "origin", f"+refs/pull/{n}/head:refs/pull/{n}/head")
                has = git(repo, "cat-file", "-e", f"{head}^{{commit}}").returncode == 0
            row.append("ok" if has else "MISSING")
            if not has:
                problems.append(f"{d.name}: {head[:10]} not in {repo.name} clone (rerun with --fetch)")
        if (d / "sources").is_dir():
            try:
                cs.facts(case)
                row.append("ok")
            except Exception as e:  # report, never hide
                row.append("ERROR")
                problems.append(f"{d.name}: check_silver --facts failed: {type(e).__name__}: {e}")
        print(f"{row[0]:8} {row[1] if len(row) > 1 else '':8} {row[2] if len(row) > 2 else '':8} "
              f"{row[3] if len(row) > 3 else '':10} {row[4] if len(row) > 4 else ''}")

    print()
    for p in problems:
        print(f"PROBLEM  {p}")
    print("READY" if not problems else f"NOT READY: {len(problems)} problem(s)")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
