"""Run CodeAtlas's frozen-case runner on dataset cases and keep its raw output (governance scoring, FYP-1).

For each case folder this calls the pinned CodeAtlas command

    codeatlas collect-frozen --case <case dir> --repo-path eval/repos/<repo> --store <store>

offline, with the case's own frozen policy (sources/effective_policy.yaml) and cutoff (case.yaml
decision_cutoff_utc, read by CodeAtlas itself). It writes, per case:

  <case>/run/run.json   rule results, the evidence they cite, the verdict, the command, the CodeAtlas SHA,
                        timestamps and per-stage timings; status "ok" or "failed"
  <case>/run/run.log    the command's stderr (JSON-lines event log) and stdout

The full evidence bundle stays in --store (outside the repository): it holds commit messages and people, so
run.json copies only what scoring and the C9 analysis need (changed entities, keys per commit, criterion ids,
the top-5 semantic candidates per criterion, and every evidence item a rule result cites).

A case the runner refuses is recorded as failed with its error and is never re-run with other settings.
This script runs and records only; it never reads labels and never changes a case, a policy or CodeAtlas.

CA-08: refuses eval/challenge/ cases unless --allow-challenge is given (only after PR #8 is merged).
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TOP_K = 5
MIN_FREE_BYTES = 500 * 1024 * 1024  # stop before a case when the output drive has less free space

# The loader checks that refuse a case, with the line in src/codeatlas/collect/frozen.py (CodeAtlas bd13777)
# that raises them. Used only to label a failure in run.json; the message itself is always kept verbatim.
LOADER_ERRORS = {
    "Frozen decision review is missing its actor or commit.": "src/codeatlas/collect/frozen.py:371",
    "Frozen requirement links cannot be reproduced from historical sources.": "src/codeatlas/collect/frozen.py:425",
}


def case_field(text: str, name: str) -> str:
    m = re.search(rf"^{re.escape(name)}:[ \t]*(.*?)[ \t]*(?:#.*)?$", text, re.MULTILINE)
    return m.group(1).strip().strip('"').strip("'") if m else ""


def boot_code(src: Path) -> str:
    """Put the pinned CodeAtlas source first on sys.path, then run its Typer CLI."""
    return (f"import sys; sys.path.insert(0, {str(src)!r}); "
            "from codeatlas.cli import app; app(prog_name='codeatlas')")


def stage_timings(stderr: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for line in stderr.splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("stage") and "duration_ms" in rec:
            out[str(rec["stage"])] = int(rec["duration_ms"])
    return out


def top_candidates(candidates: list[dict[str, Any]], k: int = TOP_K) -> list[dict[str, Any]]:
    """Per criterion, the candidates with fused_rank <= k (what C9 reads), in rank order."""
    keep = [c for c in candidates if int(c.get("fused_rank") or 10**9) <= k]
    keep.sort(key=lambda c: (c["criterion_id"], c["fused_rank"], c["entity_id"]))
    fields = ("criterion_id", "entity_id", "fused_rank", "bm25_rank", "dense_rank", "codet5_rank",
              "fused_score", "gate", "model_id")
    return [{f: c.get(f) for f in fields} for c in keep]


def cited_evidence(bundle: dict[str, Any], ids: set[str]) -> list[dict[str, Any]]:
    """Every evidence item a rule result cites: id, source and source_ref only (no text, no people)."""
    found: dict[str, dict[str, Any]] = {}
    for value in bundle.values():
        if not isinstance(value, list):
            continue
        for item in value:
            if isinstance(item, dict) and item.get("evidence_id") in ids:
                found[item["evidence_id"]] = {"evidence_id": item["evidence_id"], "source": item.get("source"),
                                              "source_ref": item.get("source_ref")}
    return [found.get(i, {"evidence_id": i, "source": None, "source_ref": None}) for i in sorted(ids)]


def summarise(bundle: dict[str, Any], verdict: dict[str, Any]) -> dict[str, Any]:
    ids = {e for r in verdict.get("results", []) for e in r.get("evidence_ids", [])}
    sem = bundle.get("semantic_run")
    return {
        "verdict": {"value": verdict["value"], "ruleset_version": verdict["ruleset_version"],
                    "verdict_hash": verdict["verdict_hash"]},
        "results": [{k: r[k] for k in ("case", "outcome", "severity", "required", "message", "evidence_ids")}
                    for r in verdict["results"]],
        "evidence": {
            "cited": cited_evidence(bundle, ids),
            "change": bundle.get("change"),
            "collected_at": bundle.get("collected_at"),
            "codeatlas_version": bundle.get("codeatlas_version"),
            "model_ids": bundle.get("model_ids"),
            "extractor_versions": bundle.get("extractor_versions"),
            "effective_policy_hash": bundle.get("effective_policy_hash"),
            "policy_source": bundle.get("policy_source"),
            "work_items": [{k: w.get(k) for k in ("key", "found_in", "commit_sha", "evidence_id")}
                           for w in bundle.get("work_items", [])],
            "changed": [{k: c.get(k) for k in ("entity_id", "change", "file", "hunk_lines", "commit_shas",
                                                "evidence_id")} for c in bundle.get("changed", [])],
            "criteria": [{k: c.get(k) for k in ("criterion_id", "key", "version_no")}
                         for c in bundle.get("criteria", [])],
            "candidates_top5": top_candidates(bundle.get("candidates", [])),
            "semantic_run": sem,
            "frozen_jira_cutoff_keys": sorted((bundle.get("frozen_jira_cutoff") or {}).keys()),
            "collection_notes": bundle.get("collection_notes"),
        },
    }


def repo_folder(github: str, repos_file: Path | None = None) -> str:
    """The clone folder under eval/repos/ for a case.yaml `repo:` value, by its `github` entry in eval/repos.json.

    The folder name is not always the repository name: codeatlas-fyp/codeatlas-sandbox is cloned as `sandbox`.
    """
    data = json.loads((repos_file or ROOT / "eval" / "repos.json").read_text(encoding="utf-8"))
    names = [r["name"] for r in data["repos"] if r.get("github") == github]
    if len(names) != 1:
        raise SystemExit(f"repo {github!r}: {len(names)} entries in eval/repos.json (need exactly 1)")
    return names[0]


def build_command(case_dir: Path, args: argparse.Namespace) -> tuple[list[str], list[str]]:
    """(argv actually executed, command as recorded in run.json) for one case folder."""
    text = (case_dir / "case.yaml").read_text(encoding="utf-8")
    repo = repo_folder(case_field(text, "repo"))
    repo_path = (ROOT / "eval" / "repos" / repo).resolve()
    argv = [args.python, "-I", "-c", boot_code(args.codeatlas_src), "collect-frozen",
            "--case", str(case_dir.resolve()), "--repo-path", str(repo_path), "--store", str(args.store.resolve())]
    shown = ["codeatlas", "collect-frozen", "--case", case_dir.relative_to(ROOT).as_posix(),
             "--repo-path", repo_path.relative_to(ROOT).as_posix(), "--store", "<store>"]
    return argv, shown


def run_case(case_dir: Path, args: argparse.Namespace) -> dict[str, Any]:
    text = (case_dir / "case.yaml").read_text(encoding="utf-8")
    argv, shown = build_command(case_dir, args)
    env = {k: v for k, v in __import__("os").environ.items()
           if not any(w in k.upper() for w in ("TOKEN", "SECRET", "PASSWORD", "AUTH", "JIRA", "GITHUB"))}
    env.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "PYTHONIOENCODING": "utf-8"})
    started = datetime.now(UTC)
    t0 = time.perf_counter()
    proc = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    wall = round((time.perf_counter() - t0) * 1000)
    finished = datetime.now(UTC)
    out = case_dir / "run"
    out.mkdir(exist_ok=True)
    (out / "run.log").write_text(
        f"# exit code {proc.returncode}\n# --- stderr ---\n{proc.stderr}\n# --- stdout ---\n{proc.stdout}",
        encoding="utf-8", newline="\n")
    m = re.search(r"^bundle\s+([0-9a-f]{64})\s*$", proc.stdout, re.MULTILINE)
    record: dict[str, Any] = {
        "case_id": case_field(text, "case_id") or case_dir.name,
        "set": "dev" if case_dir.parent.name == "dev_cases" else "scored",
        "status": "ok" if m else "failed",
        "exit_code": proc.returncode,
        "command": " ".join(shown),
        "codeatlas_sha": args.codeatlas_sha,
        "python": args.python_version,
        "os": platform.platform(),
        "policy_file": case_field(text, "policy_file"),
        "policy_sha256": case_field(text, "policy_sha256"),
        "decision_cutoff_utc": case_field(text, "decision_cutoff_utc"),
        "started_at_utc": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "finished_at_utc": finished.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "wall_ms": wall,
        "stage_timings_ms": stage_timings(proc.stderr),
    }
    if m:
        folder = args.store / m.group(1)
        bundle = json.loads((folder / "bundle.json").read_text(encoding="utf-8"))
        verdict = json.loads((folder / "verdict.json").read_text(encoding="utf-8"))
        record["bundle_hash"] = m.group(1)
        record.update(summarise(bundle, verdict))
    else:
        err = next((line for line in proc.stderr.splitlines() if line.startswith("error (")), "").strip()
        message = err.split("): ", 1)[1] if "): " in err else err
        record["error"] = err or f"no bundle produced (exit {proc.returncode})"
        record["error_source"] = LOADER_ERRORS.get(message, "")
    (out / "run.json").write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                                  newline="\n")
    return record


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("cases", nargs="+", type=Path, help="case folders (eval/cases/<ID>, eval/dev_cases/<ID>)")
    p.add_argument("--codeatlas-src", type=Path, required=True, help="pinned CodeAtlas src/ folder")
    p.add_argument("--codeatlas-sha", required=True)
    p.add_argument("--python", required=True, help="interpreter of the CodeAtlas environment")
    p.add_argument("--store", type=Path, required=True, help="bundle store, outside the repository")
    p.add_argument("--allow-challenge", action="store_true")
    args = p.parse_args(argv)
    for case in args.cases:
        if "challenge" in case.resolve().parts and not args.allow_challenge:
            sys.exit(f"{case}: challenge case refused (CA-08: PR #8 must be merged first)")
    args.python_version = subprocess.run([args.python, "-I", "-c", "import sys; print(sys.version.split()[0])"],
                                         capture_output=True, text=True).stdout.strip()
    args.store.mkdir(parents=True, exist_ok=True)
    for case in args.cases:
        free = __import__("shutil").disk_usage(args.store.resolve()).free
        if free < MIN_FREE_BYTES:
            print(f"stopped before {case}: {free // (1024 * 1024)} MB free (< 500 MB)", flush=True)
            return 4
        rec = run_case(case.resolve(), args)
        print(f"{rec['case_id']:7} {rec['status']:6} {rec.get('verdict', {}).get('value', rec.get('error', ''))}"
              f"  {rec['wall_ms']} ms", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
