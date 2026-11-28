"""Download, in one batch per case, every Python file the silver labeller may search (Silver Labelling Plan, section 6).

Usage:
    python scripts/prefetch_cases.py                 # every case in eval/cases.csv plus the dev case AF-D01
    python scripts/prefetch_cases.py --case AF-01    # one case (repeatable)

Why: the clones in eval/repos/ may be partial clones (git clone --filter=blob:none). Then `git grep` at a case's
head_at_merge downloads each missing file from GitHub one at a time, which is slow, and one network error stops the
search half way ("could not fetch ... from promisor remote"). This script lists the blobs of every .py file under the
case's analysis_root at head_at_merge (git ls-tree) and fetches them all in one request (git fetch --stdin), the way
git's own lazy fetch does, with retries. After it, the skill's repo-wide searches run locally and completely.

Read only on GitHub; changes nothing in this repository. Automatic gc is switched off for its own git commands only.
Prints a table: case, repo, head, .py files, fetch result, seconds for a full local grep. Exit 0 = every case OK.
"""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GIT = ["git", "-c", "gc.auto=0"]


def read_case(case_dir: Path) -> dict[str, str]:
    """repo name, head and analysis root from case.yaml (plain text, so no YAML library is needed)."""
    text = (case_dir / "case.yaml").read_text(encoding="utf-8")
    def field(name: str) -> str:
        m = re.search(rf"^{name}:\s*([^\s#]*)", text, re.M)
        return m.group(1).strip().strip("\"'") if m else ""
    return {"repo": field("repo").split("/")[-1], "head": field("head_at_merge"), "root": field("analysis_root")}


def root_prefix(root: str) -> str:
    """analysis_root as a path prefix: "/" or "" is the whole repo, "python/" stays "python/"."""
    root = root.strip().replace("\\", "/")
    return "" if root in ("", "/") else root.lstrip("/").rstrip("/") + "/"


def python_blobs(ls_tree_z: bytes, prefix: str) -> list[str]:
    """Object ids of the .py blobs in `git ls-tree -r -z` output whose path is under prefix."""
    out = []
    for entry in ls_tree_z.split(b"\0"):
        if not entry:
            continue
        meta, _, path = entry.partition(b"\t")
        parts = meta.split()
        name = path.decode("utf-8", "replace")
        if len(parts) == 3 and parts[1] == b"blob" and name.endswith(".py") and name.startswith(prefix):
            out.append(parts[2].decode())
    return out


def case_dirs(only: list[str]) -> list[Path]:
    with (ROOT / "eval" / "cases.csv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r.get("case_id")]
    dirs = [ROOT / "eval" / ("dev_cases" if r.get("set") == "dev" else "cases") / r["case_id"] for r in rows]
    dev = ROOT / "eval" / "dev_cases" / "AF-D01"
    if dev not in dirs:
        dirs.insert(0, dev)
    if only:
        dirs = [d for d in dirs if d.name in only]
        missing = sorted(set(only) - {d.name for d in dirs})
        if missing:
            raise SystemExit(f"unknown case(s): {', '.join(missing)}")
    return dirs


def prefetch(case_dir: Path, tries: int = 3) -> tuple[str, int, str, float]:
    """(result, number of .py files, last error, seconds for a full grep)."""
    c = read_case(case_dir)
    repo = ROOT / "eval" / "repos" / c["repo"]
    if not (repo / ".git").exists():
        return "NO CLONE", 0, f"clone missing: eval/repos/{c['repo']}", 0.0
    if subprocess.run(GIT + ["-C", str(repo), "cat-file", "-e", c["head"] + "^{commit}"],
                      capture_output=True).returncode != 0:
        return "NO HEAD", 0, "head_at_merge not in the clone: run python scripts/preflight_silver.py <L> --fetch", 0.0
    prefix = root_prefix(c["root"])
    ls = subprocess.run(GIT + ["-C", str(repo), "ls-tree", "-r", "-z", c["head"]], capture_output=True)
    if ls.returncode != 0:
        return "FAILED", 0, ls.stderr.decode("utf-8", "replace").strip(), 0.0
    oids = python_blobs(ls.stdout, prefix)
    if not oids:
        return "FAILED", 0, f"no .py files under '{prefix or '/'}' at the head: check analysis_root", 0.0
    err = ""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="ascii", newline="\n") as f:
        f.write("\n".join(oids) + "\n")
        oid_file = f.name
    try:
        for attempt in range(1, tries + 1):
            with open(oid_file, "rb") as fh:
                r = subprocess.run(GIT + ["-C", str(repo), "-c", "fetch.negotiationAlgorithm=noop", "fetch", "origin",
                                          "--no-tags", "--no-write-fetch-head", "--recurse-submodules=no",
                                          "--filter=blob:none", "--stdin"], stdin=fh, capture_output=True)
            if r.returncode == 0:
                err = ""
                break
            err = r.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or ["fetch failed"]
            err = err[0]
            time.sleep(10 * attempt)
    finally:
        Path(oid_file).unlink(missing_ok=True)
    if err:
        return "FAILED", len(oids), err, 0.0
    start = time.time()
    g = subprocess.run(GIT + ["-C", str(repo), "grep", "-c", "-e", "zz_prefetch_zz", c["head"], "--",
                              f"{prefix}*.py"], capture_output=True)
    secs = time.time() - start
    if g.returncode not in (0, 1):   # 1 = no match, which is expected
        return "FAILED", len(oids), g.stderr.decode("utf-8", "replace").strip()[-300:], secs
    return "OK", len(oids), "", secs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--case", action="append", default=[], help="only this case (repeatable)")
    a = ap.parse_args(argv)
    bad = 0
    print(f"{'case':8} {'repo':8} {'head':10} {'.py':>6} {'result':9} {'grep s':>7}")
    for d in case_dirs(a.case):
        c = read_case(d)
        res, n, err, secs = prefetch(d)
        print(f"{d.name:8} {c['repo']:8} {c['head'][:10]:10} {n:>6} {res:9} {secs:>7.1f}", flush=True)
        if res != "OK":
            bad += 1
            print(f"         {err}", flush=True)
    print("ALL OK" if not bad else f"{bad} case(s) not OK")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
