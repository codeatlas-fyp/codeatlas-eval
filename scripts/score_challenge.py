"""Score CodeAtlas runs on the challenge (sandbox) cases against their written expected outcomes (FYP-1 v1).

Expected:   eval/challenge/<ID>/EXPECTED.md, "Expected rule results" table and "## Verdict" (read only).
Actual:     eval/challenge/<ID>/run/run.json (scripts/run_governance_cases.py --allow-challenge).

The challenge set is scored on its own and is NEVER pooled with the real-case baseline
(eval/results/governance_fyp1_v1). The manifest eval/challenge/cases.csv is the authority for which cases are
counted: a row whose category_provisional is "demo_rehearsal" (CH-18-R) is compared and reported separately and is
not counted in any metric; every other row is counted.

Every rule C1-C9 and the verdict is compared per case. A mismatch is "structural" when CodeAtlas's frozen-v4 mode
fixes the predicted outcome whatever the evidence says (the source file:line, CodeAtlas aefd533, is recorded), and
"evidence" otherwise. No verdict is recomputed. Proportions carry 95% Wilson intervals (z = 1.96).

Every metric uses the full denominator: all counted cases, with a failed run or a missing rule counted as a
mismatch. Structural mismatches are reported as a share of all comparisons; they are never removed from a
denominator (an earlier version also reported agreement "excluding structural" cases, which filtered
disagreements out). A run made with a different CodeAtlas revision than CODEATLAS_SHA, or whose case id or policy
hash is missing, empty or not this case's and the sandbox policy's, is refused: it is listed under
"rejected_revision" or "rejected_case_or_policy", counted as a mismatch, and the script exits with status 1
(TECH-016). The policy file is required: without it nothing is scored.

The manifest must agree with the case folders: a missing manifest, a folder without a row, a row without a folder,
a duplicate or empty case id, a row whose set is not "challenge", or a run labelled with another set than the
runner's "scored" stops the scoring (CohortError) before any metric is computed ("cohort_check" records what was
checked). A run's own "set" is runner metadata: the runner labels every non-dev run "scored", including the
rehearsal, so "scored" on a rehearsal run is reported, not refused.

Structural eligibility is recorded on every rule row, matched or not (TECH-005), and the verdict reports two
deciding-rule measures (TECH-007): "overlap" (the VIOLATED deciding rules share a rule, as CH-08: C2 vs C2,C9) and
"exact" (the same set).

    python scripts/score_challenge.py [--out eval/results/challenge_fyp1_v1] [--codeatlas-sha SHA]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from score_governance import OUTCOMES, RULES, VERDICTS, confusion, rate, write_csv  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CHALLENGE = ROOT / "eval" / "challenge"
OUT = ROOT / "eval" / "results" / "challenge_fyp1_v1"
CATEGORIES = frozenset({"supported_approval", "stale_approval", "non_owner_approval", "edit_after_cutoff", "governance_change", "no_key", "semantic_no_match", "requirement_changed", "unexplained_change", "test_evidence", "assignee_mismatch", "demo_rehearsal"})
REHEARSAL_CATEGORY = "demo_rehearsal"  # cases.csv category_provisional of a case that is never counted
POLICY = ROOT / "eval" / "policies" / "sandbox.yaml"
CODEATLAS_SHA = "aefd533ab3f4b5881516304301ba85ac2a6716f2"

# CodeAtlas aefd533 frozen-v4 behaviour that fixes an outcome whatever the evidence says.
SRC_CUTOFF_RULE = ("src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45 "
                   "(wrapper selected for C1, C3, C4, C6, C8 at rules/__init__.py:54-58)")
SRC_C7_STUB = "src/codeatlas/evaluate/rules/c7_test_evidence.py:47-57 (selected at rules/__init__.py:43)"
SRC_NO_CRITERIA = ("src/codeatlas/pipeline.py:662-673 (frozen v4: each key gets a cutoff snapshot and `continue`, "
                   "so no requirement versions, no criteria and no semantic candidates) -> "
                   "src/codeatlas/evaluate/rules/c9_unexplained_change.py:215-223 (C9@4 condition b)")
CUTOFF_REASONS = {  # frozen_cutoff.py:6-12
    "C1": "the cutoff snapshot does not establish the requirement's complete edit timeline",
    "C3": "historical workflow categories and approval identity are unavailable",
    "C4": "historical assignee transitions do not establish stable Jira account identities",
    "C6": "the cutoff snapshot does not establish the requirement's complete edit timeline",
    "C8": "historical workflow categories and approval identity are unavailable",
}
C7_MESSAGE = "Historical requirement labels are unavailable in the frozen case."
TEST_MARKERS = ("tests/", "test/", "/test_", "_test.py", "conftest.py")  # schema/test_paths.py:13 (C9@4)

RULE_ROW = re.compile(r"^\| (C\d) [^|]*\| [^|]*\| ([A-Z_]+) \|", re.MULTILINE)
VERDICT = re.compile(r"^## Verdict\s+\*\*([A-Z]+)\*\*(.*)$", re.MULTILINE)
DECIDING = re.compile(r"(C\d)(?: and (C\d))? VIOLATED")


def is_test_path(path: str) -> bool:
    name = "/" + str(path).replace("\\", "/")
    return name.rsplit("/", 1)[-1].startswith("test_") or any(m in name for m in TEST_MARKERS)


def expected_deciding(text: str) -> list[str]:
    """Rules the EXPECTED.md verdict line names as VIOLATED ("deciding row: C3 VIOLATED, block; C1 ... also fires")."""
    m = VERDICT.search(text)
    tail = m.group(2) if m else ""
    return sorted({r for pair in DECIDING.findall(tail) for r in pair if r})


def actual_deciding(run: dict[str, Any]) -> list[str]:
    """The VIOLATED rules that produce CodeAtlas's verdict: block rules for FAIL, review rules for REVIEW."""
    sev = {"FAIL": "block", "REVIEW": "review"}.get((run.get("verdict") or {}).get("value", ""))
    return sorted(r["case"] for r in run.get("results") or [] if r["outcome"] == "VIOLATED" and r["severity"] == sev)


def read_expected(text: str) -> tuple[dict[str, str], str]:
    rules = {m.group(1): m.group(2) for m in RULE_ROW.finditer(text)}
    missing = [r for r in RULES if r not in rules]
    if missing:
        raise ValueError(f"EXPECTED.md has no row for {missing}")
    bad = {r: v for r, v in rules.items() if v not in OUTCOMES}
    if bad:
        raise ValueError(f"EXPECTED.md has unknown outcomes {bad}")
    m = VERDICT.search(text)
    if not m or m.group(1) not in VERDICTS:
        raise ValueError("EXPECTED.md has no verdict")
    return rules, m.group(1)


def c9_structural(run: dict[str, Any]) -> bool:
    """C9 VIOLATED only because the frozen run has no criteria: every changed non-test entity was touched by a
    keyed commit (so condition a cannot fire) and there are no candidates (so condition b always fires)."""
    ev = run.get("evidence") or {}
    if ev.get("candidates_top5") or ev.get("criteria") or not ev.get("frozen_jira_cutoff_keys"):
        return False
    keyed = {w.get("commit_sha") for w in ev.get("work_items") or [] if w.get("commit_sha")}
    flagged = [c for c in ev.get("changed") or [] if c.get("entity_id") and not is_test_path(c.get("file", ""))]
    return bool(flagged) and all(set(c.get("commit_shas") or []) & keyed for c in flagged)


def structural(rule: str, result: dict[str, Any], run: dict[str, Any]) -> str:
    outcome, message = result.get("outcome"), str(result.get("message") or "")
    if rule in CUTOFF_REASONS and outcome == "INSUFFICIENT_EVIDENCE" and CUTOFF_REASONS[rule] in message:
        return SRC_CUTOFF_RULE
    if rule == "C7" and outcome == "INSUFFICIENT_EVIDENCE" and C7_MESSAGE in message:
        return SRC_C7_STUB
    if rule == "C9" and outcome == "VIOLATED" and c9_structural(run):
        return SRC_NO_CRITERIA
    return ""


class CohortError(ValueError):
    """The manifest and the case folders or runs disagree: nothing is scored."""


def policy_hashes(policy: Path = POLICY) -> set[str]:
    """SHA-256 of the challenge policy file with LF and with CRLF line endings (Windows checkouts).

    The policy file is required: a missing file raises instead of switching the policy check off."""
    import hashlib

    if not policy.is_file():
        raise FileNotFoundError(f"challenge policy file not found: {policy}")
    lf = policy.read_bytes().replace(b"\r\n", b"\n")
    return {hashlib.sha256(lf).hexdigest(), hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest()}


def read_manifest(challenge_dir: Path) -> dict[str, bool]:
    """case_id -> counted, from cases.csv; a demo_rehearsal row is not counted. Raises CohortError if the manifest
    is missing or malformed: it is the authority for the counted set, so there is no fallback."""
    import csv

    path = challenge_dir / "cases.csv"
    if not path.is_file():
        raise CohortError(f"no manifest: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    problems = []
    ids = [str(row.get("case_id") or "").strip() for row in rows]
    if any(not cid for cid in ids):
        problems.append("a manifest row has no case_id")
    dupes = sorted({cid for cid in ids if cid and ids.count(cid) > 1})
    if dupes:
        problems.append(f"duplicate case_id in manifest: {dupes}")
    other_set = sorted(cid for cid, row in zip(ids, rows) if row.get("set") != "challenge")
    if other_set:
        problems.append(f"manifest rows not in the challenge set: {other_set}")
    invalid_categories = [cid for cid, row in zip(ids, rows) if row.get("category_provisional") not in CATEGORIES]
    if invalid_categories:
        problems.append(f"unrecognized cohort categories: {invalid_categories}")
    if problems:
        raise CohortError("; ".join(problems))
    return {cid: row.get("category_provisional") != REHEARSAL_CATEGORY for cid, row in zip(ids, rows)}


def identity_problem(cid: str, run: dict[str, Any], policies: set[str]) -> str:
    """Why a run cannot be scored as this case under this policy, or "" (TECH-016). Missing, null or empty
    identities are refused like mismatched ones."""
    case_id = run.get("case_id")
    if not isinstance(case_id, str) or not case_id.strip():
        return f"run has no case id (got {case_id!r}), expected {cid}"
    if case_id != cid:
        return f"run is for case {case_id}, not {cid}"
    policy = run.get("policy_sha256")
    if not isinstance(policy, str) or not policy.strip():
        return f"run has no policy hash (got {policy!r})"
    if policy not in policies:
        return f"run used policy {policy[:12]}, not the challenge policy"
    return ""


def read_run(path: Path) -> dict[str, Any]:
    """Missing/malformed run artifacts remain no-result comparisons in the full denominator."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("run record must be an object")
        return data
    except (OSError, ValueError) as error:
        return {"status": "failed", "error": f"invalid or missing run artifact: {error}"}


def compare_case(case_dir: Path, counted: bool, policies: set[str], codeatlas_sha: str = CODEATLAS_SHA
                 ) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    cid = case_dir.name
    exp_text = (case_dir / "EXPECTED.md").read_text(encoding="utf-8")
    exp_rules, exp_verdict = read_expected(exp_text)
    exp_dec = expected_deciding(exp_text)
    run = read_run(case_dir / "run" / "run.json")
    ev = run.get("evidence") or {}
    runrow = {"case_id": cid, "counted": counted, "set": run.get("set"), "status": run.get("status"), "verdict": (run.get("verdict") or {}).get("value", ""),
              "ruleset_version": (run.get("verdict") or {}).get("ruleset_version", ""),
              "bundle_hash": run.get("bundle_hash", ""), "codeatlas_sha": run.get("codeatlas_sha"),
              "policy_sha256": run.get("policy_sha256"), "decision_cutoff_utc": run.get("decision_cutoff_utc"),
              "criteria": len(ev.get("criteria") or []), "candidates_top5": len(ev.get("candidates_top5") or []),
              "frozen_keys": ",".join(ev.get("frozen_jira_cutoff_keys") or []), "wall_ms": run.get("wall_ms"),
              "error": run.get("error", "")}
    failure = ""
    if run.get("codeatlas_sha") != codeatlas_sha:
        failure = "wrong revision"
        runrow["error"] = (f"run made with CodeAtlas {str(run.get('codeatlas_sha'))[:12]}, "
                           f"scoring requires {codeatlas_sha[:12]}")
    elif problem := identity_problem(cid, run, policies):
        failure = "wrong case or policy"
        runrow["error"] = problem
    elif run.get("status") != "ok":
        failure = "run failed"
    if failure:
        rows = [{"case_id": cid, "counted": counted, "rule": rule, "expected": exp_rules[rule], "actual": "",
                 "match": False, "mismatch_kind": failure, "structural_source": "", "actual_message": ""}
                for rule in RULES]
        return rows, {"case_id": cid, "counted": counted, "expected": exp_verdict, "actual": "", "match": False,
                      "mismatch_kind": failure, "expected_deciding": ",".join(exp_dec), "actual_deciding": "",
                      "deciding_rule_overlap": False, "deciding_rule_exact": False,
                      "rule_mismatches": ",".join(RULES),
                      "structural_rule_mismatches": 0}, runrow
    actual = {r["case"]: r for r in run["results"]}
    rows = []
    for rule in RULES:
        res = actual.get(rule, {})
        pred = res.get("outcome", "")
        match = pred == exp_rules[rule]
        # Eligibility is decided from the evidence alone, for matches and mismatches alike (TECH-005): a
        # frozen-v4 structural source is recorded on every row it applies to, whatever the outcome.
        src = structural(rule, res, run)
        rows.append({"case_id": cid, "counted": counted, "rule": rule, "expected": exp_rules[rule], "actual": pred,
                     "match": match, "mismatch_kind": "" if match else ("structural" if src else "evidence"),
                     "structural_source": src, "actual_message": str(res.get("message") or "")})
    mism = [r for r in rows if not r["match"]]
    pred_verdict = run["verdict"]["value"]
    vmatch = pred_verdict == exp_verdict
    kind = "" if vmatch else ("structural only" if mism and all(r["structural_source"] for r in mism)
                              else "includes evidence" if mism else "no rule mismatch")
    act_dec = actual_deciding(run)
    # TECH-007: "overlap" means the two sets of VIOLATED deciding rules share a rule (CH-08: C2 vs C2,C9);
    # "exact" means they are the same set.
    overlap = (not exp_dec and not act_dec) or bool(set(exp_dec) & set(act_dec))
    exact = set(exp_dec) == set(act_dec)
    verdict = {"case_id": cid, "counted": counted, "expected": exp_verdict, "actual": pred_verdict, "match": vmatch,
               "mismatch_kind": kind, "expected_deciding": ",".join(exp_dec), "actual_deciding": ",".join(act_dec),
               "deciding_rule_overlap": overlap, "deciding_rule_exact": exact,
               "rule_mismatches": ",".join(r["rule"] for r in mism),
               "structural_rule_mismatches": sum(1 for r in mism if r["structural_source"])}
    return rows, verdict, runrow


def score(challenge_dir: Path | None = None, codeatlas_sha: str = CODEATLAS_SHA,
          policy: Path | None = None) -> dict[str, Any]:
    """Score every CH-* case. The policy file is required (the sandbox policy for the committed set); the manifest
    cases.csv decides which cases are counted, and any material disagreement raises CohortError."""
    if challenge_dir is None:
        challenge_dir = CHALLENGE
    if policy is None:
        if challenge_dir != CHALLENGE:
            raise ValueError("a challenge folder other than eval/challenge needs its policy file")
        policy = POLICY
    policies = policy_hashes(policy)
    manifest = read_manifest(challenge_dir)
    case_dirs = sorted(p for p in challenge_dir.glob("CH-*") if p.is_dir())
    runs_meta = {d.name: read_run(d / "run" / "run.json").get("set")
                 for d in case_dirs if read_run(d / "run" / "run.json").get("set") is not None}
    check = cohort_check(manifest, [d.name for d in case_dirs], runs_meta)
    if check["problems"]:
        raise CohortError("; ".join(check["problems"]))
    rows: list[dict[str, Any]] = []
    verdicts: list[dict[str, Any]] = []
    runs: list[dict[str, Any]] = []
    for case_dir in case_dirs:
        r, v, run = compare_case(case_dir, manifest[case_dir.name], policies, codeatlas_sha)
        rows += r
        verdicts.append(v)
        runs.append(run)
    result = {"rows": rows, "verdicts": verdicts, "runs": runs, "metrics": metrics(rows, verdicts, codeatlas_sha)}
    result["metrics"]["cohort_check"] = check
    return result


def cohort_check(manifest: dict[str, bool], folders: list[str], run_sets: dict[str, Any]) -> dict[str, Any]:
    """Does the manifest agree with the case folders and each run's own set label? "problems" are material and
    stop the scoring; the rest is reported."""
    missing_run = sorted(set(folders) - set(run_sets))
    not_in_manifest = sorted(set(folders) - set(manifest))
    without_folder = sorted(set(manifest) - set(folders))
    wrong_set = sorted(c for c, s in run_sets.items() if s != "scored")
    problems = []
    if not_in_manifest:
        problems.append(f"case folders not in cases.csv: {not_in_manifest}")
    if without_folder:
        problems.append(f"cases.csv rows without a case folder: {without_folder}")
    # Missing/invalid run artifacts remain denominator mismatches, and are non-publishable
    # through rejected_revision/identity checks; missing cohort folders still fail above.
    if wrong_set:
        problems.append(f"runs not labelled 'scored' by the runner (dev or unknown set): {wrong_set}")
    return {
        "manifest": "cases.csv",
        "counted_from_manifest": sorted(c for c, counted in manifest.items() if counted),
        "not_counted_from_manifest": sorted(c for c, counted in manifest.items() if not counted),
        "folders_not_in_manifest": not_in_manifest,
        "manifest_rows_without_folder": without_folder,
        "folders_without_run": missing_run,
        "runs_not_labelled_scored": wrong_set,
        "run_set_says_scored_for_rehearsal": sorted(c for c, s in run_sets.items()
                                                    if s == "scored" and c in manifest and not manifest[c]),
        "problems": problems,
        "note": ("the counted set follows the manifest; any problem stops the scoring. The runner labels every "
                 "non-dev run 'scored', so 'scored' on a rehearsal run is reported only"),
    }


def metrics(rows: list[dict[str, Any]], verdicts: list[dict[str, Any]],
            codeatlas_sha: str = CODEATLAS_SHA) -> dict[str, Any]:
    """Agreement over every counted case and rule. Nothing is dropped from a denominator."""
    scored = [r for r in rows if r["counted"]]
    per_rule: dict[str, Any] = {}
    for rule in RULES:
        rr = [r for r in scored if r["rule"] == rule]
        per_rule[rule] = {
            "agreement": rate(sum(r["match"] for r in rr), len(rr)),
            "mismatches_structural": sum(1 for r in rr if r["mismatch_kind"] == "structural"),
            "mismatches_evidence": sum(1 for r in rr if r["mismatch_kind"] == "evidence"),
            "mismatches_no_result": sum(1 for r in rr if r["mismatch_kind"] in ("run failed", "wrong revision", "wrong case or policy")),
            "structural_share_of_comparisons": rate(sum(r["mismatch_kind"] == "structural" for r in rr), len(rr)),
            # TECH-005: structural eligibility is measured on every row, so it is shown for matches too.
            "structural_source_rows": {"matched": sum(1 for r in rr if r["structural_source"] and r["match"]),
                                       "mismatched": sum(1 for r in rr if r["structural_source"] and not r["match"])},
            "confusion": confusion([(r["expected"], r["actual"] or "NO_RESULT") for r in rr],
                                   (*OUTCOMES, "NO_RESULT")),
        }
    vs = [v for v in verdicts if v["counted"]]
    return {
        "codeatlas_sha": codeatlas_sha,
        "denominator": "all counted cases; failed or wrong-revision runs count as mismatches",
        "scored_cases": sorted(v["case_id"] for v in vs),
        "rehearsal_not_counted": sorted(v["case_id"] for v in verdicts if not v["counted"]),
        "failed_runs": sorted(v["case_id"] for v in verdicts if v["mismatch_kind"] == "run failed"),
        "rejected_revision": sorted(v["case_id"] for v in verdicts if v["mismatch_kind"] == "wrong revision"),
        "rejected_case_or_policy": sorted(v["case_id"] for v in verdicts
                                          if v["mismatch_kind"] == "wrong case or policy"),
        "per_rule": per_rule,
        "all_rules": {"agreement": rate(sum(r["match"] for r in scored), len(scored)),
                      "mismatches_structural": sum(1 for r in scored if r["mismatch_kind"] == "structural"),
                      "mismatches_evidence": sum(1 for r in scored if r["mismatch_kind"] == "evidence"),
                      "structural_share_of_comparisons": rate(
                          sum(r["mismatch_kind"] == "structural" for r in scored), len(scored)),
                      "note": "rule-case pairs are not independent (9 per case); descriptive only"},
        "verdict": {"agreement": rate(sum(v["match"] for v in vs), len(vs)),
                    "agreement_deciding_rule_overlap": rate(sum(bool(v["match"] and v.get("deciding_rule_overlap"))
                                                                for v in vs), len(vs)),
                    "agreement_deciding_rule_exact": rate(sum(bool(v["match"] and v.get("deciding_rule_exact"))
                                                              for v in vs), len(vs)),
                    "mismatches_structural_only": sum(1 for v in vs if v["mismatch_kind"] == "structural only"),
                    "mismatches_including_evidence": sum(1 for v in vs if v["mismatch_kind"] == "includes evidence"),
                    "mismatches_no_result": sum(1 for v in vs if v["mismatch_kind"] in ("run failed", "wrong revision", "wrong case or policy")),
                    "confusion": confusion([(v["expected"], v["actual"] or "NO_RESULT") for v in vs],
                                           (*VERDICTS, "NO_RESULT"))},
    }


def write_all(result: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    rule_fields = ["case_id", "rule", "expected", "actual", "match", "mismatch_kind", "structural_source",
                   "actual_message"]
    v_fields = ["case_id", "expected", "actual", "match", "mismatch_kind", "expected_deciding", "actual_deciding",
                "deciding_rule_overlap", "deciding_rule_exact", "rule_mismatches",
                "structural_rule_mismatches"]
    write_csv(out / "rule_comparisons.csv", [r for r in result["rows"] if r["counted"]], rule_fields)
    write_csv(out / "verdicts.csv", [v for v in result["verdicts"] if v["counted"]], v_fields)
    rehearsal = "_".join(sorted(v["case_id"] for v in result["verdicts"] if not v["counted"])) or "none"
    write_csv(out / f"rehearsal_{rehearsal}_rules.csv", [r for r in result["rows"] if not r["counted"]], rule_fields)
    write_csv(out / f"rehearsal_{rehearsal}_verdict.csv", [v for v in result["verdicts"] if not v["counted"]],
              v_fields)
    write_csv(out / "runs.csv", result["runs"],
              ["case_id", "counted", "set", "status", "verdict", "ruleset_version", "bundle_hash", "codeatlas_sha",
               "policy_sha256", "decision_cutoff_utc", "criteria", "candidates_top5", "frozen_keys", "wall_ms",
               "error"])
    conf = []
    for rule, m in result["metrics"]["per_rule"].items():
        conf += [{"rule": rule, "expected": e, "actual": a, "count": n}
                 for e, row in m["confusion"].items() for a, n in row.items() if n]
    write_csv(out / "confusion_rules.csv", conf, ["rule", "expected", "actual", "count"])
    vc = result["metrics"]["verdict"]["confusion"]
    write_csv(out / "confusion_verdict.csv", [{"expected": e, "actual": a, "count": n}
                                              for e, row in vc.items() for a, n in row.items() if n],
              ["expected", "actual", "count"])
    (out / "metrics.json").write_text(json.dumps(result["metrics"], indent=2) + "\n", encoding="utf-8",
                                      newline="\n")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--codeatlas-sha", default=CODEATLAS_SHA,
                   help="the CodeAtlas commit every run must have been made with (default: the FYP-1 demo SHA)")
    a = p.parse_args(argv)
    try:
        result = score(codeatlas_sha=a.codeatlas_sha)
    except (CohortError, FileNotFoundError) as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 1
    write_all(result, a.out)
    m = result["metrics"]
    for rule, x in m["per_rule"].items():
        print(f"{rule}: {x['agreement']['text']}  structural {x['mismatches_structural']}  "
              f"evidence {x['mismatches_evidence']}")
    print(f"verdict: {m['verdict']['agreement']['text']}  structural-only {m['verdict']['mismatches_structural_only']}"
          f"  with evidence {m['verdict']['mismatches_including_evidence']}")
    print(f"deciding rules: overlap {m['verdict']['agreement_deciding_rule_overlap']['text']}  "
          f"exact {m['verdict']['agreement_deciding_rule_exact']['text']}")
    refused = False
    if m["rejected_revision"]:
        print(f"REFUSED: runs made with another CodeAtlas revision: {', '.join(m['rejected_revision'])}",
              file=sys.stderr)
        refused = True
    if m["rejected_case_or_policy"]:
        print(f"REFUSED: runs for another case or policy: {', '.join(m['rejected_case_or_policy'])}",
              file=sys.stderr)
        refused = True
    return 1 if refused else 0


if __name__ == "__main__":
    raise SystemExit(main())
