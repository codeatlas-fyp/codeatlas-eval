"""Silver labels (Silver Labelling Plan, 28 Nov 2026): check_silver.py, silver_agreement.py and the freeze carry-over.

    python -m unittest discover -s tests -v

Standard library plus PyYAML, no network. Each test builds a small frozen case in a temporary folder.
"""

from __future__ import annotations

import copy
import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

if yaml is not None:
    import check_silver as cs
    import silver_agreement as sa
    import freeze_case as fc
    from test_freeze_atomic import ROW, quiet
    from test_freeze_audit import snapshot_collect

PATCH = "\n".join([
    "@@ -10,6 +10,7 @@ class Hook:",
    "     def run(self):",
    "         x = 1",
    "+        x = 2",
    "         return x",
    " ",
    "     def other(self):",
    "         return 0",
])
CRITERIA = [
    {"criterion_id": "PROJ-1:v1:ac1", "key": "PROJ-1", "version_no": "1", "criterion_text": "Run returns two.\nAlways."},
    {"criterion_id": "PROJ-1:v1:ac2", "key": "PROJ-1", "version_no": "1", "criterion_text": "Export a PDF report."},
]
ENTITIES = [
    ("pkg/hook.py::Hook", "class", "pkg/hook.py", 9, 20, "0"),
    ("pkg/hook.py::Hook.run", "method", "pkg/hook.py", 10, 13, "0"),
    ("pkg/hook.py::Hook.other", "method", "pkg/hook.py", 15, 16, "0"),
    ("tests/test_hook.py::test_run", "function", "tests/test_hook.py", 1, 3, "1"),
]


def build_case(root: Path, *, files=None, edits=(), reconstruction="reconstructed", codeowners=None,
               keys=("PROJ-1",), policy="SIGNED OFF 23 Nov 2026") -> Path:
    d = root / "eval" / "cases" / "AF-09"
    if d.exists():
        shutil.rmtree(d)
    src = d / "sources"
    src.mkdir(parents=True)
    links = "".join(f"\n  - {{key: {k}, found_in: [title], status: verified, requirement_quality: descriptive_issue, "
                    f"reconstruction_status: {reconstruction}, state_at_cutoff: reconstructed, source: jira_rest_cache}}"
                    for k in keys)
    (d / "case.yaml").write_text(
        "case_id: AF-09\nset: pilot\nrepo: apache/airflow\ndecision_cutoff_utc: 2020-01-10T12:00:00Z\n"
        f"jira_keys: [{', '.join(keys) or 'none'}]\njira_links:{links or ' []'}\n"
        f"policy_status: \"Baseline policy v0.1 - status: {policy}\"\n", encoding="utf-8")
    (d / "manifest.json").write_text(json.dumps({"freeze_status": "complete"}), encoding="utf-8")
    (src / "files.json").write_text(json.dumps(files if files is not None else [
        {"filename": "pkg/hook.py", "status": "modified", "patch": PATCH}]), encoding="utf-8")
    (src / "commits.json").write_text(json.dumps([
        {"sha": "a1", "commit": {"message": "[PROJ-1] start", "committer": {"date": "2020-01-02T10:00:00Z"}}},
        {"sha": "a2", "commit": {"message": "[PROJ-1] finish", "committer": {"date": "2020-01-05T10:00:00Z"}}}]),
        encoding="utf-8")
    (src / "effective_policy.yaml").write_text(
        "governance_paths:\n  - CODEOWNERS\n  - .github/workflows/**\n  - .pre-commit-config.yaml\n", encoding="utf-8")
    (src / "CODEOWNERS_at_base.txt").write_text(codeowners or "NO CODEOWNERS FILE AT BASE\n", encoding="utf-8")
    for k in keys:
        hist = [{"created": t, "items": [{"field": f, "toString": "new"}]} for t, f in edits]
        (src / f"jira_{k}.json").write_text(json.dumps({"key": k, "changelog": {"histories": hist}}), encoding="utf-8")
    pk = d / "packet"
    pk.mkdir()
    if keys:
        with (pk / "criteria.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(CRITERIA[0]))
            w.writeheader()
            w.writerows(CRITERIA)
    with (pk / "entities.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["entity_id", "label_ref", "kind", "file", "start_line", "end_line", "is_test", "signature"])
        for ref, kind, file, s, e, t in ENTITIES:
            w.writerow([ref.replace("/", ".").replace("::", "."), ref, kind, file, s, e, t, ""])
    (d / "silver").mkdir()
    return d


GOOD = {
    "case_id": "AF-09", "labeller": "S", "labelled_on": "2026-11-29", "labelling_guide_version": "silver-v1",
    "minutes_spent": 25,
    "silver": {"model": "claude-opus-5-5", "skill_version": "codeatlas-silver-label 1.0", "skill_sha256": "ab" * 32,
               "drafted_at": "2026-11-29T08:00:00Z", "draft_minutes": 9, "reviewer": "Saleha Muhammad",
               "reviewed_on": "2026-11-29", "changed_fields": [], "overrides": []},
    "jira_links": [{"key": "PROJ-1", "relevance": "relevant", "reason": "commit a1 implements the issue"}],
    "rules": {
        "C1": {"result": "SATISFIED", "reason": "no edit after the first commit", "source_record": "jira_PROJ-1.json"},
        "C2": {"result": "SATISFIED", "reason": "no governance file changed", "source_record": "files.json"},
        "C3": {"result": "", "reason": "", "source_record": ""},
        "C4": {"result": "", "reason": "", "source_record": ""},
        "C5": {"result": "NOT_APPLICABLE", "reason": "no CODEOWNERS file at the base commit",
               "source_record": "CODEOWNERS_at_base.txt"},
        "C6": {"result": "SATISFIED", "reason": "no edit after the last commit", "source_record": "jira_PROJ-1.json"},
        "C7": {"result": "NOT_APPLICABLE", "reason": "no requirement asks for test evidence", "source_record": "jira_PROJ-1_at_cutoff.txt"},
        "C8": {"result": "", "reason": "", "source_record": ""},
        "C9": {"result": "SATISFIED", "reason": "Hook.run is relevant to ac1", "source_record": "files.json, commits.json"},
    },
    "overall_verdict": {"verdict": "PASS", "reason": "PASS: no rule violated or insufficient"},
    "semantic": {"criteria": [
        {"criterion_id": "PROJ-1:v1:ac1", "text": "Run returns two.\nAlways.", "relevant": ["pkg/hook.py::Hook.run"],
         "related": [], "no_match": False, "no_match_rationale": "", "confidence": "sure", "note": ""},
        {"criterion_id": "PROJ-1:v1:ac2", "text": "Export a PDF report.", "relevant": [], "related": [],
         "no_match": True, "no_match_rationale": "git grep -i pdf, report, export over the whole repo: no code writes a PDF",
         "confidence": "sure", "note": ""}]},
}


@unittest.skipIf(yaml is None, "PyYAML not installed: pip install pyyaml")
class CheckSilverTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_check(self, label, name="S.yaml", **case_kwargs):
        d = build_case(self.root, **case_kwargs)
        p = d / "silver" / name
        p.write_text(yaml.safe_dump(label, sort_keys=False, allow_unicode=True), encoding="utf-8")
        return cs.check(p)

    def test_a_correct_file_passes(self):
        rep = self.run_check(copy.deepcopy(GOOD))
        self.assertEqual(rep.errors, [])
        self.assertEqual(rep.mismatches, [])

    def test_not_ready_cases_are_refused(self):
        rep = self.run_check(copy.deepcopy(GOOD), policy="DRAFT")
        self.assertTrue(any("not signed off" in e for e in rep.errors))

    def test_rules_left_empty_on_real_cases(self):
        lab = copy.deepcopy(GOOD)
        lab["rules"]["C3"] = {"result": "SATISFIED", "reason": "x", "source_record": "y"}
        self.assertTrue(any("C3 must be left empty" in e for e in self.run_check(lab).errors))

    def test_criteria_must_be_copied_in_order_and_exactly(self):
        lab = copy.deepcopy(GOOD)
        lab["semantic"]["criteria"][0]["text"] = "Run returns 2."
        self.assertTrue(any("text differs" in e for e in self.run_check(lab).errors))
        lab = copy.deepcopy(GOOD)
        lab["semantic"]["criteria"].reverse()
        self.assertTrue(any("in order" in e for e in self.run_check(lab).errors))

    def test_tests_and_unknown_refs_are_never_relevant(self):
        lab = copy.deepcopy(GOOD)
        lab["semantic"]["criteria"][0]["relevant"] = ["tests/test_hook.py::test_run", "pkg/hook.py::Hook.gone"]
        errs = self.run_check(lab).errors
        self.assertTrue(any("tests are never relevant" in e for e in errs))
        self.assertTrue(any("not a label_ref" in e for e in errs))

    def test_no_match_needs_a_search_record(self):
        lab = copy.deepcopy(GOOD)
        lab["semantic"]["criteria"][1]["no_match_rationale"] = "nothing"
        self.assertTrue(any("search record" in e for e in self.run_check(lab).errors))

    def test_empty_relevant_needs_no_match_or_indeterminate(self):
        lab = copy.deepcopy(GOOD)
        lab["semantic"]["criteria"][1]["no_match"] = False
        self.assertTrue(any("nothing relevant" in e for e in self.run_check(lab).errors))

    def test_governance_change_must_be_c2_violated(self):
        files = [{"filename": "pkg/hook.py", "status": "modified", "patch": PATCH},
                 {"filename": ".github/workflows/ci.yml", "status": "modified", "patch": "@@ -1 +1 @@\n-a\n+b"}]
        rep = self.run_check(copy.deepcopy(GOOD), files=files)
        self.assertEqual([c for c, _ in rep.mismatches], ["C2"])

    def test_edit_after_first_commit_is_c1_violated_and_after_last_is_c6(self):
        rep = self.run_check(copy.deepcopy(GOOD), edits=[("2020-01-03T00:00:00.000+0000", "description")])
        self.assertEqual([c for c, _ in rep.mismatches], ["C1"])
        rep = self.run_check(copy.deepcopy(GOOD), edits=[("2020-01-07T00:00:00.000+0000", "summary")])
        self.assertEqual(sorted(c for c, _ in rep.mismatches), ["C1", "C6"])

    def test_edit_after_the_cutoff_is_ignored(self):
        rep = self.run_check(copy.deepcopy(GOOD), edits=[("2020-02-01T00:00:00.000+0000", "summary")])
        self.assertEqual(rep.mismatches, [])

    def test_unknown_history_is_never_satisfied(self):
        rep = self.run_check(copy.deepcopy(GOOD), reconstruction="created_text_only")
        self.assertEqual(sorted(c for c, _ in rep.mismatches), ["C1", "C6"])

    def test_not_relevant_key_leaves_no_scored_key(self):
        lab = copy.deepcopy(GOOD)
        lab["jira_links"][0]["relevance"] = "not_relevant"
        for r in ("C1", "C6"):
            lab["rules"][r] = {"result": "INSUFFICIENT_EVIDENCE", "reason": "no scored key", "source_record": "case.yaml"}
        lab["rules"]["C9"] = {"result": "INSUFFICIENT_EVIDENCE", "reason": "key not scored", "source_record": "files.json"}
        lab["overall_verdict"]["verdict"] = "UNKNOWN"
        rep = self.run_check(lab)
        self.assertEqual(rep.errors, [])
        self.assertEqual(rep.mismatches, [])

    def test_codeowners_present_goes_to_saleha(self):
        rep = self.run_check(copy.deepcopy(GOOD), codeowners="pkg/ @alice\n")
        self.assertIn("tell Saleha", rep.mismatches[0][1])

    def test_verdict_follows_the_truth_table(self):
        lab = copy.deepcopy(GOOD)
        lab["overall_verdict"]["verdict"] = "REVIEW"
        self.assertEqual([c for c, _ in self.run_check(lab).mismatches], ["verdict"])

    def test_c9_satisfied_needs_every_changed_entity_explained(self):
        lab = copy.deepcopy(GOOD)
        lab["semantic"]["criteria"][0]["relevant"] = ["pkg/hook.py::Hook"]
        lab["rules"]["C9"]["reason"] = "explained by the class"
        rep = self.run_check(lab)
        self.assertEqual([c for c, _ in rep.mismatches], ["C9"])

    def test_no_key_case_c9_is_violated(self):
        lab = copy.deepcopy(GOOD)
        lab["jira_links"] = []
        lab["semantic"]["criteria"] = []
        for r in ("C1", "C6"):
            lab["rules"][r] = {"result": "INSUFFICIENT_EVIDENCE", "reason": "no scored key", "source_record": "case.yaml"}
        lab["overall_verdict"]["verdict"] = "UNKNOWN"
        rep = self.run_check(lab, keys=())
        self.assertEqual([c for c, _ in rep.mismatches], ["C9"])

    def test_no_packet_skips_the_c9_computation(self):
        lab = copy.deepcopy(GOOD)
        lab["jira_links"] = []
        lab["semantic"]["criteria"] = []
        for r in ("C1", "C6"):
            lab["rules"][r] = {"result": "INSUFFICIENT_EVIDENCE", "reason": "no scored key", "source_record": "case.yaml"}
        lab["rules"]["C9"] = {"result": "VIOLATED", "reason": "no Jira key; Hook.run changed", "source_record": "files.json"}
        lab["overall_verdict"]["verdict"] = "REVIEW"
        d = build_case(self.root, keys=())
        shutil.rmtree(d / "packet")
        p = d / "silver" / "S.yaml"
        p.write_text(yaml.safe_dump(lab, sort_keys=False), encoding="utf-8")
        rep = cs.check(p)
        self.assertEqual((rep.errors, rep.mismatches), ([], []))
        self.assertTrue(any("no packet" in n for n in rep.notes))

    def test_an_override_with_a_reason_passes(self):
        lab = copy.deepcopy(GOOD)
        lab["silver"]["overrides"] = [{"check": "C1", "reason": "archive edit is a whitespace-only reformat, see note"}]
        rep = self.run_check(lab, edits=[("2020-01-03T00:00:00.000+0000", "description")])
        self.assertEqual(rep.mismatches, [])
        self.assertTrue(any("overridden" in n for n in rep.notes))

    def test_draft_does_not_need_reviewer_fields(self):
        lab = copy.deepcopy(GOOD)
        lab["silver"].update(reviewer="", reviewed_on="")
        lab["minutes_spent"] = 0
        self.assertEqual(self.run_check(lab, name="S.draft.yaml").errors, [])
        self.assertTrue(self.run_check_again_final(lab))

    def run_check_again_final(self, lab):
        p = self.root / "eval/cases/AF-09/silver/S.yaml"
        p.write_text(yaml.safe_dump(lab, sort_keys=False), encoding="utf-8")
        return any("reviewer" in e for e in cs.check(p).errors)

    def test_labeller_must_match_file_name(self):
        lab = copy.deepcopy(GOOD)
        lab["labeller"] = "Y"
        self.assertTrue(any("match the file name" in e for e in self.run_check(lab).errors))

    def test_changed_lines_and_entities(self):
        self.assertEqual(cs.changed_lines(PATCH), [12])
        self.assertEqual(cs.changed_lines("@@ -5,3 +5,2 @@\n a\n-b\n c"), [5, 6])
        d = build_case(self.root)
        self.assertEqual(cs.changed_entities(cs.Case(d)), (["pkg/hook.py::Hook.run"], []))

    def test_facts_are_printed(self):
        d = build_case(self.root, edits=[("2020-01-03T00:00:00.000+0000", "description")])
        f = cs.facts(cs.Case(d))
        self.assertEqual(f["expected_C2"], "SATISFIED")
        self.assertEqual(f["C1_if_every_verified_key_is_relevant"][0], "VIOLATED")
        self.assertEqual(f["C6_if_every_verified_key_is_relevant"][0], "SATISFIED")


@unittest.skipIf(yaml is None, "PyYAML not installed: pip install pyyaml")
class AgreementTests(unittest.TestCase):
    def test_kappa_and_jaccard(self):
        self.assertAlmostEqual(sa.kappa([("a", "a"), ("b", "b")]), 1.0)
        self.assertIsNone(sa.kappa([("a", "a"), ("a", "a")]))
        self.assertAlmostEqual(sa.jaccard(frozenset({"x"}), frozenset({"x", "y"})), 0.5)
        self.assertEqual(sa.jaccard(frozenset(), frozenset()), 1.0)

    def test_report_compares_s_y_drafts_and_adjudication(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = build_case(Path(tmp))
            s, y = copy.deepcopy(GOOD), copy.deepcopy(GOOD)
            y["labeller"] = "Y"
            y["rules"]["C2"]["result"] = "VIOLATED"
            draft = copy.deepcopy(GOOD)
            draft["rules"]["C9"]["result"] = "INSUFFICIENT_EVIDENCE"
            for name, lab in (("S.yaml", s), ("Y.yaml", y), ("S.draft.yaml", draft)):
                (d / "silver" / name).write_text(yaml.safe_dump(lab), encoding="utf-8")
            adj = {"case_id": "AF-09", "final": {k: copy.deepcopy(GOOD[k]) for k in
                                                ("jira_links", "rules", "overall_verdict", "semantic")}}
            (d / "adjudicated.yaml").write_text(yaml.safe_dump(adj), encoding="utf-8")
            with mock.patch.object(sa, "CASES", d.parent):
                text = sa.report()
            self.assertIn("| C2 | 1 | 0 | 0.00 |", text)                  # S and Y disagree on C2
            self.assertIn("| S | 1 |", text)                              # one item changed in S's review
            self.assertIn("### Y vs adjudicated", text)
            y_part = text.split("### Y vs adjudicated")[1]
            self.assertIn("| C2 | 1 | 0 | 0.00 |", y_part)                # Y overruled on C2


class FingerprintTests(unittest.TestCase):
    def test_crlf_and_lf_give_the_same_fingerprint(self):
        import preflight_silver as ps
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.md", Path(tmp) / "b.md"
            a.write_bytes(b"line one\nline two\n")
            b.write_bytes(b"line one\r\nline two\r\n")
            self.assertEqual(ps.skill_fingerprint(a), ps.skill_fingerprint(b))


@unittest.skipIf(yaml is None, "PyYAML not installed: pip install pyyaml")
class FreezeKeepsSilverTests(unittest.TestCase):
    def test_silver_is_outside_the_manifest_and_carried_on_refresh(self):
        import test_freeze_audit as tfa
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            tfa.EVIDENCE["text"] = "issue text v1\n"
            with mock.patch.object(fc, "collect", side_effect=snapshot_collect):
                quiet(fc.freeze, dict(ROW), out, allow_draft=True)
                final = out / "AF-01"
                (final / "silver").mkdir()
                (final / "silver" / "S.yaml").write_text("case_id: AF-01\n", encoding="utf-8")
                self.assertEqual(fc.verify_case(final), [])
                tfa.EVIDENCE["text"] = "issue text v2\n"
                quiet(fc.freeze, dict(ROW), out, refresh=True, allow_draft=True)
            self.assertEqual((final / "silver" / "S.yaml").read_text(encoding="utf-8"), "case_id: AF-01\n")
            self.assertIn("silver/", fc.stale_note(final))
            tfa.EVIDENCE["text"] = "issue text v1\n"


if __name__ == "__main__":
    unittest.main()
