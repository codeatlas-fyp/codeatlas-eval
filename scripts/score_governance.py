"""Score CodeAtlas governance runs against the locked adjudicated reference (FYP-1 governance scoring v1).

Reference:  eval/cases/<ID>/adjudicated.yaml `final` (tag silver-reference-fyp1-v1; never edited).
Prediction: eval/cases/<ID>/run/run.json (scripts/run_governance_cases.py).

What is applied (eval/scoring_rules.md, eval/rules_scope.yaml):
  * a rule with estimable_on_real_data: false is excluded from the metrics ("not estimable on this pilot");
  * a case with adjudicated indeterminate: true, LABELS_STALE.txt, or historical_diff_status other than
    verified, is excluded;
  * created_text_only (scoring_rules.md, "Keys whose edit history is unknown"): for a scored key with
    reconstruction_status created_text_only, C1 and C6 are INSUFFICIENT_EVIDENCE, never SATISFIED, unless
    VIOLATED is carried by another scored key with known history. Such keys are reported separately.
  * no scored key (scoring_rules.md, "A case with no scored key"; team decision at checkpoint 2): the rules
    that need a requirement (C1, C3, C4, C6, C8, C9) are INSUFFICIENT_EVIDENCE in the reference. This is the
    primary scoring. It conflicts with the labelling guide (a no-key PR's C9 is VIOLATED), so every metric
    is also computed with the reference as adjudicated ("sensitivity_as_adjudicated" in metrics.json);
  * a case whose run failed contributes no comparison; each is written to excluded_comparisons.csv.
Dev cases (eval/dev_cases/) are never scored.

Metrics: per rule a 4x4 confusion matrix (rows = reference, columns = CodeAtlas), precision, recall and F1 with
VIOLATED as the positive class, macro-F1 over the classes present in the reference or the prediction, and exact
agreement. Verdict: agreement and a 4x4 matrix (PASS/FAIL/REVIEW/UNKNOWN). Every proportion has a 95% Wilson
interval (z = 1.96); n = 0 gives "not estimable". F1 is not a proportion and has no Wilson interval.

Structural mismatches: a mismatch caused by CodeAtlas's frozen-v4 mode rather than by the case evidence is
flagged with the file:line that forces it (see STRUCTURAL below). No verdict is recomputed.

    python scripts/score_governance.py [--out eval/results/governance_fyp1_v1]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - message for a fresh machine
    sys.exit("score_governance.py needs PyYAML: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "eval" / "cases"
SCOPE = ROOT / "eval" / "rules_scope.yaml"
OUT = ROOT / "eval" / "results" / "governance_fyp1_v1"

RULES = tuple(f"C{i}" for i in range(1, 10))
OUTCOMES = ("SATISFIED", "VIOLATED", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE")
VERDICTS = ("PASS", "FAIL", "REVIEW", "UNKNOWN")
POSITIVE = "VIOLATED"
HISTORY_RULES = ("C1", "C6")
REQUIREMENT_RULES = ("C1", "C3", "C4", "C6", "C8", "C9")  # scoring_rules.md "A case with no scored key"
HISTORY_UNKNOWN = "created_text_only"
REPOS = {"AF": "airflow", "AR": "arrow", "SP": "spark"}
Z = 1.96

# CodeAtlas bd13777 frozen-v4 behaviour that fixes an outcome whatever the evidence says.
SRC_CUTOFF_RULE = "src/codeatlas/evaluate/rules/frozen_cutoff.py:25-45 (wrapper selected at rules/__init__.py:87-91)"
SRC_C7_STUB = "src/codeatlas/evaluate/rules/c7_test_evidence.py:205-216"
SRC_NO_CRITERIA = ("src/codeatlas/pipeline.py:658-670 (frozen v4: no requirement versions, so no criteria and no "
                   "semantic candidates) -> src/codeatlas/evaluate/rules/c9_unexplained_change.py:176-190, 264-273")
CUTOFF_REASONS = {  # frozen_cutoff.py:6-12, one per wrapped rule
    "C1": "the cutoff snapshot does not establish the requirement's complete edit timeline",
    "C3": "historical workflow categories and approval identity are unavailable",
    "C4": "historical assignee transitions do not establish stable Jira account identities",
    "C6": "the cutoff snapshot does not establish the requirement's complete edit timeline",
    "C8": "historical workflow categories and approval identity are unavailable",
}
C7_MESSAGE = "Historical requirement labels are unavailable in the frozen case."
C9_TEST_PATTERNS = ("tests/", "test_", "_test.py")  # c9_unexplained_change.py:129
# the labelling guide's test files (LABELLING_GUIDE.md C9; check_silver.py TEST_FILE)
GUIDE_TEST_FILE = re.compile(r"(^|/)tests?/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$")
CAUSE_C9_TEST_PATHS = ("rule logic: every flagged entity is in a file the labelling guide counts as a test file "
                       "(e.g. conftest.py) but c9_unexplained_change.py:129 does not")


# ---------------------------------------------------------------- statistics


def wilson(k: int, n: int, z: float = Z) -> tuple[float, float] | None:
    """95% Wilson score interval for k successes in n trials; None when n = 0 (not estimable)."""
    if n <= 0:
        return None
    if not 0 <= k <= n:
        raise ValueError("need 0 <= k <= n")
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def rate(k: int, n: int) -> dict[str, Any]:
    ci = wilson(k, n)
    if ci is None:
        return {"k": k, "n": n, "value": None, "ci95": None, "text": "not estimable (n = 0)"}
    return {"k": k, "n": n, "value": k / n, "ci95": [ci[0], ci[1]],
            "text": f"{k}/{n} = {k / n:.3f} [{ci[0]:.3f}, {ci[1]:.3f}]"}


def confusion(pairs: list[tuple[str, str]], labels: tuple[str, ...]) -> dict[str, dict[str, int]]:
    """matrix[reference][predicted] = count; every label row and column present."""
    m = {r: {p: 0 for p in labels} for r in labels}
    for ref, pred in pairs:
        if ref not in m or pred not in m[ref]:
            raise ValueError(f"unknown label in pair {ref!r}, {pred!r}")
        m[ref][pred] += 1
    return m


def f1(precision: float | None, recall: float | None) -> float | None:
    if precision is None or recall is None or precision + recall == 0:
        return None if precision is None or recall is None else 0.0
    return 2 * precision * recall / (precision + recall)


def class_metrics(m: dict[str, dict[str, int]], label: str) -> dict[str, Any]:
    tp = m[label][label]
    pred_pos = sum(m[r][label] for r in m)
    ref_pos = sum(m[label].values())
    p, r = rate(tp, pred_pos), rate(tp, ref_pos)
    return {"tp": tp, "predicted": pred_pos, "reference": ref_pos, "precision": p, "recall": r,
            "f1": f1(p["value"], r["value"])}


def matrix_metrics(m: dict[str, dict[str, int]], positive: str | None = POSITIVE) -> dict[str, Any]:
    n = sum(sum(row.values()) for row in m.values())
    agree = sum(m[c][c] for c in m)
    present = [c for c in m if sum(m[c].values()) or sum(m[r][c] for r in m)]
    per_class = {c: class_metrics(m, c) for c in m}
    f1s = [per_class[c]["f1"] if per_class[c]["f1"] is not None else 0.0 for c in present]
    out: dict[str, Any] = {
        "n": n,
        "agreement": rate(agree, n),
        "macro_f1": (sum(f1s) / len(f1s)) if present else None,
        "macro_f1_classes": present,
        "per_class": per_class,
    }
    if positive is not None:
        out["positive_class"] = positive
        out["precision"] = per_class[positive]["precision"]
        out["recall"] = per_class[positive]["recall"]
        out["f1"] = per_class[positive]["f1"]
    return out


# ---------------------------------------------------------------- reading


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def repo_group(case_id: str) -> str:
    return case_id.split("-", 1)[0]


def estimable_rules(scope: dict[str, Any]) -> dict[str, bool]:
    return {r: bool((scope.get("rules") or {}).get(r, {}).get("estimable_on_real_data", False)) for r in RULES}


def scored_keys(case: dict[str, Any], final: dict[str, Any]) -> tuple[list[str], list[str]]:
    """(scored keys, scored keys whose history is unknown): verified AND adjudicated relevant."""
    relevance = {x.get("key"): x.get("relevance") for x in final.get("jira_links") or []}
    links = case.get("jira_links") or []
    keys = [x["key"] for x in links if x.get("status") == "verified" and relevance.get(x["key"]) == "relevant"]
    status = {x["key"]: x.get("reconstruction_status", "") for x in links}
    return keys, [k for k in keys if status.get(k) == HISTORY_UNKNOWN]


def reference_rules(final: dict[str, Any], keys: list[str], unknown: list[str],
                    no_key_rule: bool = True) -> tuple[dict[str, str], dict[str, str]]:
    """Reference results after the scoring_rules.md rules; returns (results, {rule: note})."""
    rules = {r: str(((final.get("rules") or {}).get(r) or {}).get("result") or "").strip() for r in RULES}
    notes: dict[str, str] = {}
    if not keys and no_key_rule:
        for r in REQUIREMENT_RULES:
            if rules.get(r) != "INSUFFICIENT_EVIDENCE":
                notes[r] = f"no scored key (scoring_rules.md): adjudicated {rules.get(r) or '(blank)'} -> INSUFFICIENT_EVIDENCE"
                rules[r] = "INSUFFICIENT_EVIDENCE"
        return rules, notes
    known = [k for k in keys if k not in unknown]
    if unknown:
        for r in HISTORY_RULES:
            if not (rules.get(r) == "VIOLATED" and known) and rules.get(r) != "INSUFFICIENT_EVIDENCE":
                notes[r] = f"created_text_only {','.join(unknown)}: {rules.get(r) or '(blank)'} -> INSUFFICIENT_EVIDENCE"
                rules[r] = "INSUFFICIENT_EVIDENCE"
    return rules, notes


def c9_structural(run: dict[str, Any]) -> bool:
    """C9 VIOLATED only because the frozen run has no semantic candidates: every changed non-test entity
    that C9 can flag was touched by a keyed commit, so (a) cannot fire and only the empty top-5 index (b) can."""
    ev = run.get("evidence") or {}
    if ev.get("candidates_top5") or ev.get("criteria") or not ev.get("frozen_jira_cutoff_keys"):
        return False
    keyed = {w.get("commit_sha") for w in ev.get("work_items") or [] if w.get("commit_sha")}
    flagged = [c for c in ev.get("changed") or []
               if c.get("entity_id") and not any(p in str(c.get("file", "")).lower() for p in C9_TEST_PATTERNS)]
    return bool(flagged) and all(set(c.get("commit_shas") or []) & keyed for c in flagged)


def c9_flags(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Each changed non-test entity C9 flags, with the condition that flags it (c9_unexplained_change.py:159-190):
    (a) every commit that touched it has no work-item key; (b) a keyed commit touched it but it is not in the top-5
    candidates of any criterion of those keys. With no candidates in the bundle, (b) is structural (frozen v4)."""
    ev = run.get("evidence") or {}
    keys_by_commit: dict[str, set[str]] = {}
    for w in ev.get("work_items") or []:
        if w.get("commit_sha"):
            keys_by_commit.setdefault(w["commit_sha"], set()).add(w["key"])
    top5: dict[str, set[str]] = {}
    for c in ev.get("candidates_top5") or []:
        top5.setdefault(str(c["criterion_id"]).split(":")[0], set()).add(c["entity_id"])
    out: dict[str, dict[str, Any]] = {}
    for c in ev.get("changed") or []:
        eid = c.get("entity_id")
        if not eid or any(p in str(c.get("file", "")).lower() for p in C9_TEST_PATTERNS) or eid in out:
            continue
        keys = set().union(*(keys_by_commit.get(s, set()) for s in c.get("commit_shas") or []))
        if not keys:
            cond, src = "a", ""
        elif not any(eid in top5.get(k, set()) for k in keys):
            cond, src = "b", ("" if ev.get("candidates_top5") else SRC_NO_CRITERIA)
        else:
            continue
        out[eid] = {"entity_id": eid, "file": c.get("file"), "condition": cond, "keys": ",".join(sorted(keys)),
                    "structural_source": src}
    return list(out.values())


def semantic_inputs(run: dict[str, Any]) -> dict[str, Any]:
    ev = run.get("evidence") or {}
    flags = c9_flags(run)
    return {"criteria": len(ev.get("criteria") or []), "candidates_top5": len(ev.get("candidates_top5") or []),
            "semantic_run_recorded": ev.get("semantic_run") is not None,
            "frozen_keys": ",".join(ev.get("frozen_jira_cutoff_keys") or []),
            "c9_outcome": next((r["outcome"] for r in run.get("results") or [] if r["case"] == "C9"), ""),
            "c9_flags_a": sum(1 for f in flags if f["condition"] == "a"),
            "c9_flags_b": sum(1 for f in flags if f["condition"] == "b"),
            "c9_flags_b_structural": sum(1 for f in flags if f["condition"] == "b" and f["structural_source"])}


def structural(rule: str, result: dict[str, Any], run: dict[str, Any]) -> str:
    """The source that forces this predicted outcome in frozen-v4 mode, or "" when the evidence decides it."""
    outcome, message = result.get("outcome"), str(result.get("message") or "")
    if rule in CUTOFF_REASONS and outcome == "INSUFFICIENT_EVIDENCE" and CUTOFF_REASONS[rule] in message:
        return SRC_CUTOFF_RULE
    if rule == "C7" and outcome == "INSUFFICIENT_EVIDENCE" and C7_MESSAGE in message:
        return SRC_C7_STUB
    if rule == "C9" and outcome == "VIOLATED" and c9_structural(run):
        return SRC_NO_CRITERIA
    return ""


# ---------------------------------------------------------------- scoring


def score(cases_dir: Path = CASES, scope_path: Path = SCOPE, no_key_rule: bool = True) -> dict[str, Any]:
    estimable = estimable_rules(load_yaml(scope_path) or {})
    comparisons: list[dict[str, Any]] = []
    verdicts: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    history_unknown: list[dict[str, Any]] = []
    runs: list[dict[str, Any]] = []
    semantic: list[dict[str, Any]] = []
    flags: list[dict[str, Any]] = []
    for folder in sorted(p for p in cases_dir.iterdir() if (p / "adjudicated.yaml").is_file()):
        adj = load_yaml(folder / "adjudicated.yaml") or {}
        case = load_yaml(folder / "case.yaml") or {}
        cid = str(adj.get("case_id") or folder.name)
        final = adj.get("final") or {}
        run_path = folder / "run" / "run.json"
        run = json.loads(run_path.read_text(encoding="utf-8")) if run_path.is_file() else {}
        group = repo_group(cid)
        runs.append({"case_id": cid, "repo": group, "status": run.get("status", "not_run"),
                     "error": run.get("error", "" if run else "no run.json"), "error_source": run.get("error_source", ""),
                     "verdict": (run.get("verdict") or {}).get("value", "")})
        if run.get("status") == "ok":
            semantic.append({"case_id": cid, "repo": group, **semantic_inputs(run)})
            flags += [{"case_id": cid, "repo": group, **f} for f in c9_flags(run)]
        keys, unknown = scored_keys(case, final)
        if unknown:
            history_unknown.append({"case_id": cid, "keys": unknown})
        ref_rules, notes = reference_rules(final, keys, unknown, no_key_rule)
        ref_verdict = str((final.get("overall_verdict") or {}).get("verdict") or "").strip()

        case_reason = ""
        if adj.get("indeterminate") is True:
            case_reason = "case adjudicated indeterminate"
        elif (folder / "LABELS_STALE.txt").exists():
            case_reason = "labels stale (LABELS_STALE.txt)"
        elif case.get("historical_diff_status") != "verified":
            case_reason = f"historical_diff_status {case.get('historical_diff_status')!r}"
        elif run.get("status") != "ok":
            src = f" ({run.get('error_source')})" if run.get("error_source") else ""
            case_reason = f"run failed: {run.get('error') or 'no run.json'}{src}"

        predicted = {r["case"]: r for r in run.get("results") or []}
        for rule in RULES:
            base = {"case_id": cid, "repo": group, "rule": rule, "reference": ref_rules[rule],
                    "predicted": (predicted.get(rule) or {}).get("outcome", "")}
            reason = case_reason
            if not reason and not estimable[rule]:
                reason = "not estimable on this pilot (rules_scope.yaml estimable_on_real_data: false)"
            if not reason and ref_rules[rule] not in OUTCOMES:
                reason = f"reference blank or invalid ({ref_rules[rule]!r})"
            if not reason and base["predicted"] not in OUTCOMES:
                reason = f"prediction missing or invalid ({base['predicted']!r})"
            if reason:
                excluded.append({**base, "item": "rule", "reason": reason})
                continue
            res = predicted[rule]
            src = structural(rule, res, run)
            match = ref_rules[rule] == res["outcome"]
            cause = "" if match else ("rule logic (frozen-v4 mode)" if src else "to review")
            if not match and not src and rule in notes and notes[rule].startswith("no scored key"):
                cause = "reference set by scoring_rules.md no-scored-key rule (" + notes[rule].split(": ", 1)[1] + ")"
            if not match and not src and rule == "C9" and res["outcome"] == "VIOLATED":
                flagged = c9_flags(run)
                if flagged and all(GUIDE_TEST_FILE.search(str(f["file"])) for f in flagged):
                    cause = CAUSE_C9_TEST_PATHS
            comparisons.append({
                **base,
                "match": match,
                "structural_source": "" if match else src,
                "reference_note": notes.get(rule, ""),
                "reference_reason": str(((final.get("rules") or {}).get(rule) or {}).get("reason") or ""),
                "codeatlas_message": res.get("message", ""),
                "codeatlas_evidence": ";".join(res.get("evidence_ids") or []),
                "cause": cause,
            })
        vbase = {"case_id": cid, "repo": group, "reference": ref_verdict,
                 "predicted": (run.get("verdict") or {}).get("value", "")}
        vreason = case_reason or ("" if ref_verdict in VERDICTS else f"reference verdict blank ({ref_verdict!r})")
        if vreason:
            excluded.append({**vbase, "rule": "verdict", "item": "verdict", "reason": vreason})
        else:
            verdicts.append({**vbase, "match": vbase["reference"] == vbase["predicted"],
                             "reference_reason": str((final.get("overall_verdict") or {}).get("reason") or "")})

    # a verdict mismatch is "structural only" when every rule mismatch of that case is structural
    by_case: dict[str, list[dict[str, Any]]] = {}
    for c in comparisons:
        by_case.setdefault(c["case_id"], []).append(c)
    for v in verdicts:
        mism = [c for c in by_case.get(v["case_id"], []) if not c["match"]]
        v["rule_mismatches"] = len(mism)
        v["structural_rule_mismatches"] = sum(1 for c in mism if c["structural_source"])
        v["mismatch_kind"] = ("" if v["match"] else
                              "structural only" if mism and all(c["structural_source"] for c in mism) else
                              "includes non-structural" if mism else "no scored rule mismatch")

    return {"comparisons": comparisons, "verdicts": verdicts, "excluded": excluded, "runs": runs,
            "history_unknown": history_unknown, "estimable": estimable, "semantic": semantic, "c9_flags": flags,
            "dev": dev_runs(cases_dir.parent / "dev_cases"),
            "metrics": metrics(comparisons, verdicts, estimable)}


def dev_runs(dev_dir: Path) -> list[dict[str, Any]]:
    """Dev cases: run only, never scored (scoring_rules.md)."""
    out = []
    for folder in sorted(dev_dir.glob("*/run/run.json")) if dev_dir.is_dir() else []:
        run = json.loads(folder.read_text(encoding="utf-8"))
        row = {"case_id": run.get("case_id", folder.parent.parent.name), "status": run.get("status"),
               "verdict": (run.get("verdict") or {}).get("value", ""), "error": run.get("error", "")}
        row.update({r["case"]: r["outcome"] for r in run.get("results") or []})
        if run.get("status") == "ok":
            row.update(semantic_inputs(run))
        out.append(row)
    return out


def per_repo(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    out = {g: {"n": 0, "agree": 0} for g in REPOS}
    for r in rows:
        out.setdefault(r["repo"], {"n": 0, "agree": 0})
        out[r["repo"]]["n"] += 1
        out[r["repo"]]["agree"] += int(bool(r["match"]))
    return out


def metrics(comparisons: list[dict[str, Any]], verdicts: list[dict[str, Any]],
            estimable: dict[str, bool]) -> dict[str, Any]:
    rules: dict[str, Any] = {}
    for rule in RULES:
        rows = [c for c in comparisons if c["rule"] == rule]
        if not estimable[rule]:
            rules[rule] = {"estimable": False, "text": "not estimable on this pilot"}
            continue
        m = confusion([(c["reference"], c["predicted"]) for c in rows], OUTCOMES)
        mm = matrix_metrics(m)
        nonstruct = [c for c in rows if c["match"] or not c["structural_source"]]
        rules[rule] = {"estimable": True, "confusion": m, **mm, "per_repo": per_repo(rows),
                       "structural_mismatches": sum(1 for c in rows if not c["match"] and c["structural_source"]),
                       "agreement_without_structural": rate(sum(1 for c in nonstruct if c["match"]), len(nonstruct))}
    vm = confusion([(v["reference"], v["predicted"]) for v in verdicts], VERDICTS)
    vmet = matrix_metrics(vm, positive=None)
    clean = [v for v in verdicts if v["match"] or v["mismatch_kind"] != "structural only"]
    pooled = [c for c in comparisons if estimable[c["rule"]]]
    return {
        "rules": rules,
        "verdict": {"confusion": vm, **vmet, "per_repo": per_repo(verdicts),
                    "mismatches_structural_only": sum(1 for v in verdicts if v["mismatch_kind"] == "structural only"),
                    "mismatches_with_non_structural": sum(1 for v in verdicts if v["mismatch_kind"] == "includes non-structural"),
                    "agreement_excluding_structural_only_cases": rate(sum(1 for v in clean if v["match"]), len(clean))},
        "pooled_rule_agreement": {**rate(sum(1 for c in pooled if c["match"]), len(pooled)), "per_repo": per_repo(pooled)},
    }


# ---------------------------------------------------------------- writing


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_confusion(path: Path, m: dict[str, dict[str, int]]) -> None:
    labels = list(m)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["reference \\ predicted", *labels, "total"])
        for r in labels:
            w.writerow([r, *(m[r][p] for p in labels), sum(m[r].values())])
        w.writerow(["total", *(sum(m[r][p] for r in labels) for p in labels), sum(sum(x.values()) for x in m.values())])


def sensitivity(primary: dict[str, Any], alt: dict[str, Any]) -> dict[str, Any]:
    """The metrics that change when the reference is taken as adjudicated (no no-scored-key rewrite)."""
    pm, am = primary["metrics"], alt["metrics"]
    rules = {r: am["rules"][r] for r in RULES
             if am["rules"][r].get("estimable") and am["rules"][r]["confusion"] != pm["rules"][r]["confusion"]}
    out: dict[str, Any] = {"rules": rules,
                           "affected_comparisons": [{k: c[k] for k in ("case_id", "rule", "reference_note")}
                                                    for c in primary["comparisons"]
                                                    if c["reference_note"].startswith("no scored key")]}
    if am["pooled_rule_agreement"]["k"] != pm["pooled_rule_agreement"]["k"]:
        out["pooled_rule_agreement"] = am["pooled_rule_agreement"]
    if am["verdict"]["confusion"] != pm["verdict"]["confusion"]:
        out["verdict"] = am["verdict"]
    return out


def write_all(result: dict[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "rule_comparisons.csv", result["comparisons"],
              ["case_id", "repo", "rule", "reference", "predicted", "match", "cause", "structural_source",
               "reference_note", "reference_reason", "codeatlas_message", "codeatlas_evidence"])
    write_csv(out / "verdicts.csv", result["verdicts"],
              ["case_id", "repo", "reference", "predicted", "match", "mismatch_kind", "rule_mismatches",
               "structural_rule_mismatches", "reference_reason"])
    write_csv(out / "excluded_comparisons.csv", result["excluded"],
              ["case_id", "repo", "item", "rule", "reference", "predicted", "reason"])
    write_csv(out / "semantic_inputs.csv", result["semantic"],
              ["case_id", "repo", "frozen_keys", "criteria", "candidates_top5", "semantic_run_recorded", "c9_outcome",
               "c9_flags_a", "c9_flags_b", "c9_flags_b_structural"])
    write_csv(out / "c9_flags.csv", result["c9_flags"],
              ["case_id", "repo", "entity_id", "file", "condition", "keys", "structural_source"])
    write_csv(out / "dev_runs.csv", result["dev"],
              ["case_id", "status", "verdict", *RULES, "criteria", "candidates_top5", "c9_flags_a", "c9_flags_b", "error"])
    write_csv(out / "runs.csv", result["runs"], ["case_id", "repo", "status", "verdict", "error", "error_source"])
    for rule, m in result["metrics"]["rules"].items():
        if m.get("estimable"):
            write_confusion(out / f"confusion_{rule}.csv", m["confusion"])
    write_confusion(out / "confusion_verdict.csv", result["metrics"]["verdict"]["confusion"])
    meta = {"estimable": result["estimable"], "history_unknown_keys": result["history_unknown"],
            "metrics": result["metrics"], "sensitivity_as_adjudicated": result.get("sensitivity", {}), "z": Z,
            "notes": ["Wilson 95% intervals on every proportion; F1 has none.",
                      "macro_f1 averages F1 over classes present in the reference or the prediction.",
                      "Reference rules applied: created_text_only (0 keys on this pilot if history_unknown_keys "
                      "is empty) and no scored key (primary). sensitivity_as_adjudicated holds every metric that "
                      "changes when the no-scored-key rewrite is not applied."]}
    (out / "metrics.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", type=Path, default=OUT)
    args = p.parse_args(argv)
    result = score()
    result["sensitivity"] = sensitivity(result, score(no_key_rule=False))
    write_all(result, args.out)
    m = result["metrics"]
    print(f"comparisons {len(result['comparisons'])}, excluded {len(result['excluded'])}, "
          f"verdicts {len(result['verdicts'])}")
    for rule, r in m["rules"].items():
        print(f"  {rule}: {r['agreement']['text'] if r.get('estimable') else r['text']}")
    print(f"  verdict: {m['verdict']['agreement']['text']}")
    for rule, r in result["sensitivity"]["rules"].items():
        print(f"  sensitivity (as adjudicated) {rule}: {r['agreement']['text']}")
    if "pooled_rule_agreement" in result["sensitivity"]:
        print(f"  sensitivity (as adjudicated) pooled: {result['sensitivity']['pooled_rule_agreement']['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
