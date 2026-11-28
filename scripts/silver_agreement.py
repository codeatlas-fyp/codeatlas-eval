"""Areej's evaluation of the silver labels (Silver Labelling Plan, 28 Nov 2026, section 10).

Usage:
    python scripts/silver_agreement.py        # write eval/results/silver_agreement.md

Reads, for every real case in eval/cases/ (pilot and rare; never dev or challenge):
    silver/S.draft.yaml, silver/S.yaml, silver/Y.draft.yaml, silver/Y.yaml   the silver labels
    adjudicated.yaml                                                          Areej's resolution (when filled)
There are no hand (gold) labels in FYP-1 (team decision, 28 Nov 2026).

Reports:
1. S vs Y on the reviewed files: per item, the share that agree, and Cohen's kappa for the rules and the verdict.
   Both labellers start from drafts of the same model, so this is agreement of two reviewed drafts, not independent
   human agreement.
2. How much each reviewer changed from the draft (fields changed / fields compared).
3. Adjudicated vs S and vs Y: how often Areej's final value differs from each reviewed label.

Standard library plus PyYAML.
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("silver_agreement.py needs PyYAML: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "eval" / "cases"
OUT = ROOT / "eval" / "results" / "silver_agreement.md"
RULES = ("C1", "C2", "C5", "C6", "C7", "C9")


def load(p: Path) -> dict[str, Any] | None:
    if not p.is_file():
        return None
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return d if str(d.get("case_id") or "").strip() else None   # a blank template is not a label


def view(d: dict[str, Any] | None, adjudicated: bool = False) -> dict[str, Any] | None:
    """The comparable items of a label or of adjudicated.yaml's final block."""
    if d is None:
        return None
    src = (d.get("final") or {}) if adjudicated else d
    if adjudicated and not src:
        return None
    rules = {r: str(((src.get("rules") or {}).get(r) or {}).get("result") or "") for r in RULES}
    rel = {str(x.get("key")): str(x.get("relevance") or "") for x in src.get("jira_links") or [] if x.get("key")}
    crit = {}
    for c in (src.get("semantic") or {}).get("criteria") or []:
        if c.get("criterion_id"):
            crit[str(c["criterion_id"])] = {"relevant": frozenset(c.get("relevant") or []),
                                            "no_match": bool(c.get("no_match")),
                                            "indeterminate": bool(c.get("indeterminate"))
                                            or str(c.get("note") or "").startswith("INDETERMINATE:")}
    return {"rules": rules, "verdict": str((src.get("overall_verdict") or {}).get("verdict") or ""),
            "relevance": rel, "criteria": crit}


def kappa(pairs: list[tuple[str, str]]) -> float | None:
    if not pairs:
        return None
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    return 1.0 if not a and not b else len(a & b) / len(a | b)


def compare(x: dict[str, Any], y: dict[str, Any]) -> dict[str, list[tuple[str, str]] | list[float]]:
    out: dict[str, Any] = {r: [(x["rules"][r], y["rules"][r])] for r in RULES}
    out["verdict"] = [(x["verdict"], y["verdict"])]
    out["relevance"] = [(x["relevance"].get(k, ""), y["relevance"].get(k, "")) for k in sorted(x["relevance"])]
    same = [k for k in x["criteria"] if k in y["criteria"]]
    out["criterion_exact"] = [(str(x["criteria"][k]["relevant"] == y["criteria"][k]["relevant"]), "True") for k in same]
    out["no_match"] = [(str(x["criteria"][k]["no_match"]), str(y["criteria"][k]["no_match"])) for k in same]
    out["jaccard"] = [jaccard(x["criteria"][k]["relevant"], y["criteria"][k]["relevant"]) for k in same]
    return out


def merge(acc: dict[str, list[Any]], part: dict[str, list[Any]]) -> None:
    for k, v in part.items():
        acc.setdefault(k, []).extend(v)


def rows_for(acc: dict[str, list[Any]], with_kappa: bool) -> list[str]:
    lines = ["| Item | n | Agree | Share | Kappa |", "| --- | --- | --- | --- | --- |"]
    for k in (*RULES, "verdict", "relevance", "no_match", "criterion_exact"):
        pairs = acc.get(k, [])
        if not pairs:
            continue
        agree = sum(a == b for a, b in pairs)
        kp = kappa(pairs) if with_kappa and k not in ("criterion_exact",) else None
        lines.append(f"| {k} | {len(pairs)} | {agree} | {agree / len(pairs):.2f} | "
                     f"{'' if kp is None else f'{kp:.2f}'} |")
    j = acc.get("jaccard", [])
    if j:
        lines.append(f"| relevant sets, mean Jaccard | {len(j)} | | {sum(j) / len(j):.2f} | |")
    return lines


def changed_share(draft: dict[str, Any], final: dict[str, Any]) -> tuple[int, int]:
    c = compare(draft, final)
    n = changed = 0
    for k in (*RULES, "verdict", "relevance"):
        for a, b in c[k]:
            n += 1
            changed += a != b
    for a, _ in c["criterion_exact"]:
        n += 1
        changed += a != "True"
    return changed, n


def real_cases() -> list[Path]:
    out = []
    for d in sorted(p for p in CASES.iterdir() if p.is_dir()):
        meta = d / "case.yaml"
        if meta.is_file():
            s = (yaml.safe_load(meta.read_text(encoding="utf-8")) or {}).get("set", "")
            if s in ("pilot", "held-out", "rare"):
                out.append(d)
    return out


def report() -> str:
    sy: dict[str, list[Any]] = {}
    overruled: dict[str, dict[str, list[Any]]] = {"S": {}, "Y": {}}
    edits = {"S": [0, 0], "Y": [0, 0]}
    status = []
    for d in real_cases():
        lab = {k: view(load(d / "silver" / f"{k}.yaml")) for k in ("S", "Y")}
        drafts = {k: view(load(d / "silver" / f"{k}.draft.yaml")) for k in ("S", "Y")}
        adj = view(load(d / "adjudicated.yaml"), adjudicated=True)
        status.append(f"| {d.name} | {'yes' if lab['S'] else 'no'} | {'yes' if lab['Y'] else 'no'} | "
                      f"{'yes' if adj else 'no'} |")
        if lab["S"] and lab["Y"]:
            merge(sy, compare(lab["S"], lab["Y"]))
        for k in ("S", "Y"):
            if drafts[k] and lab[k]:
                ch, n = changed_share(drafts[k], lab[k])
                edits[k][0] += ch
                edits[k][1] += n
            if adj and lab[k]:
                merge(overruled[k], compare(lab[k], adj))
    out = ["# Silver labels: agreement and adjudication", "",
           "Written by `scripts/silver_agreement.py`. Silver labels are drafted by Claude and reviewed by a person; "
           "S and Y start from drafts of the same model, so their agreement is not independent human agreement. "
           "There are no hand labels, so the silver labels' own error rate is not measured.", "",
           "## Cases", "", "| Case | S | Y | Adjudicated |", "| --- | --- | --- | --- |", *status, "",
           "## 1. S vs Y (reviewed files)", "", *rows_for(sy, True), "",
           "## 2. Changes made in review", "", "| Reviewer | Items changed | Items compared | Share |",
           "| --- | --- | --- | --- |"]
    for k, (ch, n) in edits.items():
        out.append(f"| {k} | {ch} | {n} | {'' if not n else f'{ch / n:.2f}'} |")
    out += ["", "## 3. Adjudicated vs each reviewed label", "",
            "Agree = the reviewed label kept Areej's final value; the rest were overruled.", ""]
    for k, acc in overruled.items():
        if acc:
            out += [f"### {k} vs adjudicated", "", *rows_for(acc, False), ""]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.parse_args(argv)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(report(), encoding="utf-8")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
