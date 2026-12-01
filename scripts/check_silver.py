"""Check a silver label file against its frozen case (Silver Labelling Plan, 28 Nov 2026, section 9).

Usage:
    python scripts/check_silver.py eval/cases/AR-02/silver/S.yaml           # the reviewed file: must pass
    python scripts/check_silver.py eval/cases/AR-02/silver/S.draft.yaml     # a draft: reviewer fields not required
    python scripts/check_silver.py --facts eval/cases/AR-02                 # the mechanical facts of a case

Two kinds of finding:
- ERROR: the file is malformed or breaks a fixed rule of the guidelines (wrong enum, a criterion missing or reworded,
  a label_ref not in entities.csv, a test entity marked relevant, C3/C4/C8 filled, the case not ready to label).
- MISMATCH: a rule outcome differs from what the frozen files give mechanically (C1, C2, C5, C6, the C9 checks
  below, and the partial verdict). The labeller re-reads the source; either the label is fixed, or the mismatch is
  kept on purpose with a reason under silver.overrides ({check: C1, reason: "..."}).
A file passes when it has no ERROR and every MISMATCH is overridden with a reason. Exit code 0 = pass.

The mechanical computations follow Labelling Guidelines v1, section 4: a requirement edit is a changelog item of a
scored key with field summary or description, dated after the first (C1) or last (C6) commit time and at or before
the cutoff; history is known only when the key's reconstruction_status is "reconstructed".

Standard library plus PyYAML (pip install pyyaml). Never contacts GitHub or Jira.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - message for a fresh machine
    sys.exit("check_silver.py needs PyYAML: pip install pyyaml")

OUTCOMES = {"SATISFIED", "VIOLATED", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE"}
VERDICTS = {"PASS", "FAIL", "REVIEW", "UNKNOWN"}
RELEVANCE = {"relevant", "not_relevant", "unclear"}
CONFIDENCE = {"sure", "unsure"}
LABELLERS = {"S": "Saleha", "Y": "Yusra"}
EMPTY_ON_REAL = ("C3", "C4", "C8")
LABELLED_RULES = ("C1", "C2", "C5", "C6", "C7", "C9")
VERDICT_RULES = ("C1", "C2", "C5", "C6", "C9")
NO_CODEOWNERS = "NO CODEOWNERS FILE AT BASE"
GUIDE_VERSION = "silver-v1"
TEST_FILE = re.compile(r"(^|/)tests?/|(^|/)test_[^/]*\.py$|_test\.py$|(^|/)conftest\.py$")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


# ---------------------------------------------------------------- reading the case


def _at(s: str) -> datetime:
    return datetime.fromisoformat(s.strip().replace("Z", "+00:00").replace("+0000", "+00:00"))


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def norm(text: str) -> str:
    """Line endings and surrounding blanks only: criterion text must otherwise be copied exactly."""
    return "\n".join(line.rstrip() for line in str(text).replace("\r\n", "\n").replace("\r", "\n").split("\n")).strip()


class Case:
    def __init__(self, case_dir: Path):
        self.dir = case_dir
        self.src = case_dir / "sources"
        self.meta = load_yaml(case_dir / "case.yaml") or {}
        self.id = str(self.meta.get("case_id", case_dir.name))
        self.cutoff = _at(str(self.meta["decision_cutoff_utc"]))
        self.links = [x for x in (self.meta.get("jira_links") or []) if isinstance(x, dict)]
        self.keys = [x["key"] for x in self.links]

    # gates -----------------------------------------------------------
    def readiness(self) -> list[str]:
        out = []
        m = self.dir / "manifest.json"
        if not m.is_file() or load_json(m).get("freeze_status") != "complete":
            out.append("case is not a complete freeze (run freeze_case.py --verify)")
        if (self.dir / "LABELS_STALE.txt").is_file():
            out.append("LABELS_STALE.txt present: the evidence changed; relabel from the new sources")
        if "SIGNED OFF" not in str(self.meta.get("policy_status", "")):
            out.append("policy is not signed off: official labels must not start")
        if not self.src.is_dir():
            out.append("sources/ missing: copy it from the private Drive folder")
        return out

    # evidence --------------------------------------------------------
    def files(self) -> list[dict[str, Any]]:
        return load_json(self.src / "files.json")

    def commits(self) -> list[dict[str, Any]]:
        return load_json(self.src / "commits.json")

    def commit_times(self) -> tuple[datetime, datetime] | None:
        times = [_at(c["commit"]["committer"]["date"]) for c in self.commits()]
        return (min(times), max(times)) if times else None

    def governance_paths(self) -> list[str]:
        pol = load_yaml(self.src / "effective_policy.yaml") or {}
        return [str(p) for p in pol.get("governance_paths") or []]

    def codeowners_text(self) -> str:
        return (self.src / "CODEOWNERS_at_base.txt").read_text(encoding="utf-8")

    def requirement_edits(self, key: str) -> list[tuple[datetime, str]]:
        """Summary/description changelog items of a key dated at or before the cutoff."""
        p = self.src / f"jira_{key}.json"
        if not p.is_file():
            return []
        issue = load_json(p)
        out = []
        for h in (issue.get("changelog") or {}).get("histories") or []:
            at = _at(h["created"])
            if at > self.cutoff:
                continue
            for item in h.get("items") or []:
                if item.get("field") in ("summary", "description"):
                    out.append((at, item["field"]))
        return sorted(out)

    # packet ----------------------------------------------------------
    def criteria(self) -> list[dict[str, str]]:
        p = self.dir / "packet" / "criteria.csv"
        if not p.is_file():
            return []
        with p.open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def entities(self) -> dict[str, dict[str, str]]:
        p = self.dir / "packet" / "entities.csv"
        if not p.is_file():
            return {}
        with p.open(encoding="utf-8", newline="") as f:
            return {r["label_ref"]: r for r in csv.DictReader(f)}


# ---------------------------------------------------------------- mechanical facts


def matches_governance(path: str, patterns: list[str]) -> bool:
    for pat in patterns:
        if pat.endswith("/**"):
            if path.startswith(pat[:-2]):
                return True
        elif path == pat:
            return True
    return False


def governance_hits(case: Case) -> list[str]:
    pats = case.governance_paths()
    hits = []
    for f in case.files():
        for name in (f.get("filename"), f.get("previous_filename")):
            if name and matches_governance(name, pats):
                hits.append(name)
    return sorted(set(hits))


def expected_c2(case: Case) -> str:
    if not (case.src / "files.json").is_file():
        return "INSUFFICIENT_EVIDENCE"
    return "VIOLATED" if governance_hits(case) else "SATISFIED"


def expected_c5(case: Case) -> str | None:
    """NOT_APPLICABLE when there is no CODEOWNERS file at base; None = a file exists, Saleha decides by hand."""
    return "NOT_APPLICABLE" if case.codeowners_text().strip().startswith(NO_CODEOWNERS) else None


def scored_keys(case: Case, relevance: dict[str, str]) -> list[str]:
    return [x["key"] for x in case.links if x.get("status") == "verified" and relevance.get(x["key"]) == "relevant"]


def expected_requirement_rule(case: Case, keys: list[str], which: str) -> tuple[str, str]:
    """C1 (which='first') or C6 (which='last'), combined over the scored keys as Guidelines v1 says."""
    if not keys:
        return "INSUFFICIENT_EVIDENCE", "no scored key"
    times = case.commit_times()
    if times is None:
        return "INSUFFICIENT_EVIDENCE", "no commits in commits.json"
    start = times[0] if which == "first" else times[1]
    per_key = {}
    status = {x["key"]: x.get("reconstruction_status", "") for x in case.links}
    for k in keys:
        late = [(t, f) for t, f in case.requirement_edits(k) if t > start]
        if late:
            per_key[k] = ("VIOLATED", f"{k} {late[0][1]} edited {late[0][0].isoformat()}")
        elif status.get(k) == "reconstructed":
            per_key[k] = ("SATISFIED", f"{k} no requirement edit after the {which} commit")
        else:
            per_key[k] = ("INSUFFICIENT_EVIDENCE", f"{k} edit history unknown ({status.get(k) or 'no status'})")
    for want in ("VIOLATED", "INSUFFICIENT_EVIDENCE", "SATISFIED"):
        hit = [why for res, why in per_key.values() if res == want]
        if hit:
            return want, "; ".join(hit)
    return "INSUFFICIENT_EVIDENCE", "no scored key"


def verdict_of(rules: dict[str, str]) -> str:
    """Guidelines v1 section 5: the first row that matches."""
    if rules.get("C5") == "VIOLATED":
        return "FAIL"
    if any(rules.get(r) == "VIOLATED" for r in ("C1", "C2", "C6", "C9")):
        return "REVIEW"
    if any(rules.get(r) == "INSUFFICIENT_EVIDENCE" for r in VERDICT_RULES):
        return "UNKNOWN"
    return "PASS"


def changed_lines(patch: str) -> list[int]:
    """Head-side line numbers a unified diff touches: added lines, and the line at each pure deletion."""
    out: list[int] = []
    new = 0
    pending_delete = False
    for line in patch.splitlines():
        m = HUNK.match(line)
        if m:
            new = int(m.group(1))
            pending_delete = False
            continue
        if line.startswith("+"):
            out.append(new)
            new += 1
            pending_delete = False
        elif line.startswith("-"):
            if not pending_delete:
                out.append(max(new - 1, 1))
                out.append(new)
            pending_delete = True
        elif line.startswith("\\"):
            continue
        else:
            new += 1
            pending_delete = False
    return out


def changed_entities(case: Case) -> tuple[list[str], list[str]]:
    """(changed non-test functions/methods at the head, files whose patch is missing and need a hand check).

    An added or modified line counts for the innermost function or method whose span holds it (Guidelines v1:
    functions and methods, not classes, not module-level code, not test files, not deleted functions)."""
    ents = [e for e in case.entities().values() if e["kind"] in ("function", "method") and e["is_test"] in ("0", "")]
    by_file: dict[str, list[dict[str, str]]] = {}
    for e in ents:
        by_file.setdefault(e["file"], []).append(e)
    changed: set[str] = set()
    no_patch: list[str] = []
    for f in case.files():
        name = f.get("filename", "")
        if not name.endswith(".py") or TEST_FILE.search(name) or f.get("status") == "removed":
            continue
        if name not in by_file:
            continue
        if not f.get("patch"):
            no_patch.append(name)
            continue
        for ln in changed_lines(f["patch"]):
            spans = [e for e in by_file[name] if int(e["start_line"]) <= ln <= int(e["end_line"])]
            if spans:
                inner = min(spans, key=lambda e: int(e["end_line"]) - int(e["start_line"]))
                changed.add(inner["label_ref"])
    return sorted(changed), sorted(no_patch)


def facts(case: Case) -> dict[str, Any]:
    times = case.commit_times()
    all_verified = {x["key"]: "relevant" for x in case.links if x.get("status") == "verified"}
    ch, no_patch = changed_entities(case)
    return {
        "case_id": case.id,
        "cutoff": case.cutoff.isoformat(),
        "first_commit": times[0].isoformat() if times else None,
        "last_commit": times[1].isoformat() if times else None,
        "keys": [{k: x.get(k) for k in ("key", "status", "requirement_quality", "reconstruction_status", "found_in")}
                 for x in case.links],
        "requirement_edits_by_cutoff": {k: [(t.isoformat(), f) for t, f in case.requirement_edits(k)] for k in case.keys},
        "governance_files_changed": governance_hits(case),
        "expected_C2": expected_c2(case),
        "codeowners_at_base": "none" if expected_c5(case) else "PRESENT - tell Saleha",
        "expected_C5": expected_c5(case) or "decide by hand (CODEOWNERS present)",
        "C1_if_every_verified_key_is_relevant": expected_requirement_rule(case, list(all_verified), "first"),
        "C6_if_every_verified_key_is_relevant": expected_requirement_rule(case, list(all_verified), "last"),
        "changed_entities_for_C9": ch,
        "files_without_patch_check_by_hand": no_patch,
    }


# ---------------------------------------------------------------- checking a silver file


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.mismatches: list[tuple[str, str]] = []
        self.notes: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def mismatch(self, check: str, msg: str) -> None:
        self.mismatches.append((check, msg))


def _s(v: Any) -> str:
    return "" if v is None else str(v).strip()


def check(path: Path) -> Report:
    rep = Report()
    draft = path.name.endswith(".draft.yaml")
    stem = path.name.split(".")[0]
    case_dir = path.parent.parent
    case = Case(case_dir)
    for msg in case.readiness():
        rep.error(msg)
    if rep.errors:
        return rep
    try:
        lab = load_yaml(path) or {}
    except yaml.YAMLError as e:
        rep.error(f"not valid YAML: {e}")
        return rep

    # header ------------------------------------------------------
    if path.parent.name != "silver":
        rep.error("silver files live in eval/cases/<ID>/silver/")
    if _s(lab.get("case_id")) != case.id:
        rep.error(f"case_id is {lab.get('case_id')!r}, the case is {case.id}")
    if _s(lab.get("labeller")) not in LABELLERS or _s(lab.get("labeller")) != stem:
        rep.error(f"labeller must be S or Y and match the file name ({path.name})")
    if _s(lab.get("labelling_guide_version")) != GUIDE_VERSION:
        rep.error(f"labelling_guide_version must be {GUIDE_VERSION}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", _s(lab.get("labelled_on"))):
        rep.error("labelled_on must be YYYY-MM-DD")
    sv = lab.get("silver") or {}
    for f in ("model", "skill_version", "skill_sha256", "drafted_at"):
        if not _s(sv.get(f)):
            rep.error(f"silver.{f} is empty")
    if not draft:
        if not _s(sv.get("reviewer")):
            rep.error("silver.reviewer is empty: a reviewed file needs the reviewer's name")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", _s(sv.get("reviewed_on"))):
            rep.error("silver.reviewed_on must be YYYY-MM-DD")
        if not isinstance(lab.get("minutes_spent"), int) or lab["minutes_spent"] <= 0:
            rep.error("minutes_spent (review minutes) must be a positive whole number")
        if not isinstance(sv.get("changed_fields"), list):
            rep.error("silver.changed_fields must be a list (empty if nothing changed)")
    overrides = {}
    for o in sv.get("overrides") or []:
        if not isinstance(o, dict) or not _s(o.get("check")) or len(_s(o.get("reason"))) < 15:
            rep.error(f"override needs a check and a real reason: {o!r}")
        else:
            overrides[_s(o["check"])] = _s(o["reason"])

    # jira links --------------------------------------------------
    rel: dict[str, str] = {}
    for x in lab.get("jira_links") or []:
        if not isinstance(x, dict) or not _s(x.get("key")):
            continue
        k = _s(x["key"])
        if _s(x.get("relevance")) not in RELEVANCE:
            rep.error(f"jira_links {k}: relevance must be relevant, not_relevant or unclear")
        if not _s(x.get("reason")):
            rep.error(f"jira_links {k}: reason is empty")
        rel[k] = _s(x.get("relevance"))
    if sorted(rel) != sorted(case.keys):
        rep.error(f"jira_links must list exactly the keys of case.yaml {sorted(case.keys)}, found {sorted(rel)}")

    # rules -------------------------------------------------------
    rules_in = lab.get("rules") or {}
    rules: dict[str, str] = {}
    for r in ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9"):
        v = rules_in.get(r) or {}
        res = _s(v.get("result"))
        rules[r] = res
        if r in EMPTY_ON_REAL:
            if res:
                rep.error(f"{r} must be left empty on real cases")
            continue
        if res not in OUTCOMES:
            rep.error(f"{r}: result must be one of {sorted(OUTCOMES)}")
            continue
        if not _s(v.get("reason")) or not _s(v.get("source_record")):
            rep.error(f"{r}: reason and source_record are required")
    if rules["C2"] == "NOT_APPLICABLE":
        rep.error("C2 always applies; it is never NOT_APPLICABLE")
    if rules["C7"] not in ("NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE", ""):
        rep.error("C7 is NOT_APPLICABLE, or INSUFFICIENT_EVIDENCE when an issue requires test evidence")

    # semantic ----------------------------------------------------
    crit_rows = case.criteria()
    ents = case.entities()
    got = (lab.get("semantic") or {}).get("criteria") or []
    got = [c for c in got if isinstance(c, dict) and _s(c.get("criterion_id"))]
    if [_s(c.get("criterion_id")) for c in got] != [r["criterion_id"] for r in crit_rows]:
        rep.error("semantic.criteria must list every row of packet/criteria.csv, in order, with the same criterion_id")
    text_of = {r["criterion_id"]: r.get("criterion_text", r.get("text", "")) for r in crit_rows}
    relevant_union: set[str] = set()
    for c in got:
        cid = _s(c["criterion_id"])
        if cid in text_of and norm(c.get("text", "")) != norm(text_of[cid]):
            rep.error(f"{cid}: text differs from criteria.csv; copy it exactly")
        relevant = c.get("relevant") or []
        related = c.get("related") or []
        if not isinstance(relevant, list) or not isinstance(related, list):
            rep.error(f"{cid}: relevant and related must be lists")
            continue
        for ref in relevant + related:
            if ref not in ents:
                rep.error(f"{cid}: {ref!r} is not a label_ref in entities.csv")
        for ref in relevant:
            if ref in ents and ents[ref]["is_test"] == "1":
                rep.error(f"{cid}: {ref} is a test; tests are never relevant")
            if ref in ents and ents[ref]["kind"] == "class":
                rep.notes.append(f"{cid}: {ref} is a class; relevant only if the criterion is about the class itself")
        note = _s(c.get("note"))
        no_match = c.get("no_match")
        if not isinstance(no_match, bool):
            rep.error(f"{cid}: no_match must be true or false")
        if _s(c.get("confidence")) not in CONFIDENCE:
            rep.error(f"{cid}: confidence must be sure or unsure")
        if no_match is True and (relevant or len(_s(c.get("no_match_rationale"))) < 40):
            rep.error(f"{cid}: no_match needs relevant: [] and a search record in no_match_rationale")
        if relevant and no_match is True:
            rep.error(f"{cid}: a criterion with relevant code is never also no_match")
        if note.startswith("INDETERMINATE:") and (relevant or no_match or _s(c.get("confidence")) != "unsure"):
            rep.error(f"{cid}: INDETERMINATE needs relevant: [], no_match: false, confidence: unsure")
        if not relevant and no_match is False and not note.startswith("INDETERMINATE:"):
            rep.error(f"{cid}: nothing relevant: write no_match: true with a search record, or an INDETERMINATE: note")
        key = cid.split(":")[0]
        if key in scored_keys(case, rel):
            relevant_union |= set(relevant)

    if rep.errors:
        return rep

    # mechanical comparisons ---------------------------------------
    def compare(check_name: str, want: str, why: str) -> None:
        if rules[check_name] != want:
            msg = f"{check_name} is {rules[check_name]}, the frozen files give {want} ({why})"
            if check_name in overrides:
                rep.notes.append(f"{msg}; overridden: {overrides[check_name]}")
            else:
                rep.mismatch(check_name, msg)

    hits = governance_hits(case)
    compare("C2", expected_c2(case), f"governance files changed: {hits or 'none'}")
    c5 = expected_c5(case)
    if c5:
        compare("C5", c5, "CODEOWNERS_at_base.txt says no CODEOWNERS file")
    elif "C5" in overrides:
        rep.notes.append(f"C5: a CODEOWNERS file is present; overridden: {overrides['C5']}")
    else:
        rep.mismatch("C5", "a CODEOWNERS file exists at base: stop and tell Saleha (Guidelines v1, C5)")
    keys = scored_keys(case, rel)
    for name, which in (("C1", "first"), ("C6", "last")):
        want, why = expected_requirement_rule(case, keys, which)
        compare(name, want, why)
    ch, no_patch = changed_entities(case)
    if no_patch:
        rep.notes.append(f"C9: no patch for {no_patch}; check those files' changed functions by hand")
    if not (case.dir / "packet" / "entities.csv").is_file():
        rep.notes.append("C9: no packet/entities.csv (a no-key case has none), so changed entities were not "
                         "computed; C9 is checked by hand: no key and a changed function means VIOLATED")
    elif not ch and not no_patch:
        compare("C9", "NOT_APPLICABLE", "no changed non-test function or method under the analysis root")
    elif not case.keys and ch:
        compare("C9", "VIOLATED", "the PR has no Jira key, so no changed entity can be explained")
    elif rules["C9"] == "SATISFIED":
        c9_reason = _s((rules_in.get("C9") or {}).get("reason"))
        unexplained = [e for e in ch if e not in relevant_union and e.split("::")[-1] not in c9_reason]
        if unexplained:
            msg = (f"C9 is SATISFIED but these changed entities are in no relevant list of a scored key and are not "
                   f"named as a follow-on in the C9 reason: {unexplained[:5]}")
            if "C9" in overrides:
                rep.notes.append(f"{msg}; overridden: {overrides['C9']}")
            else:
                rep.mismatch("C9", msg)
    want_v = verdict_of(rules)
    got_v = _s((lab.get("overall_verdict") or {}).get("verdict"))
    if got_v not in VERDICTS:
        rep.error("overall_verdict.verdict must be PASS, FAIL, REVIEW or UNKNOWN")
    elif got_v != want_v:
        rep.mismatch("verdict", f"verdict is {got_v}, the truth table on your own rule results gives {want_v}")
    return rep


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("path", help="a silver file, or a case folder with --facts")
    ap.add_argument("--facts", action="store_true", help="print the mechanical facts of a case folder as JSON")
    a = ap.parse_args(argv)
    p = Path(a.path)
    if a.facts:
        case = Case(p)
        for msg in case.readiness():
            print(f"NOT READY: {msg}")
        print(json.dumps(facts(case), indent=2, default=str))
        return 0
    rep = check(p)
    for e in rep.errors:
        print(f"ERROR     {e}")
    for c, m in rep.mismatches:
        print(f"MISMATCH  [{c}] {m}")
    for n in rep.notes:
        print(f"NOTE      {n}")
    ok = not rep.errors and not rep.mismatches
    print(f"{p}: {'PASS' if ok else 'FAIL'} ({len(rep.errors)} errors, {len(rep.mismatches)} mismatches)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
