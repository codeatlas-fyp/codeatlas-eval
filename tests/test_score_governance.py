"""Tests for scripts/score_governance.py: Wilson intervals, confusion counts, exclusions, n = 0, the
created_text_only reference rule and the frozen-v4 structural flags (no network, temporary folders only).

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import score_governance as sg  # noqa: E402

SCOPE = """rules:
  C1: {estimable_on_real_data: true}
  C2: {estimable_on_real_data: true}
  C3: {estimable_on_real_data: false}
  C4: {estimable_on_real_data: false}
  C5: {estimable_on_real_data: false}
  C6: {estimable_on_real_data: true}
  C7: {estimable_on_real_data: true}
  C8: {estimable_on_real_data: false}
  C9: {estimable_on_real_data: true}
"""
REF = {"C1": "SATISFIED", "C2": "SATISFIED", "C3": "", "C4": "", "C5": "NOT_APPLICABLE", "C6": "SATISFIED",
       "C7": "NOT_APPLICABLE", "C8": "", "C9": "SATISFIED"}


def adjudicated(case_id: str, rules: dict[str, str], verdict: str = "PASS", indeterminate: bool = False,
                key: str = "AIRFLOW-1") -> str:
    lines = [f"case_id: {case_id}", "final:", "  jira_links:", f"  - {{key: {key}, relevance: relevant}}",
             "  rules:"]
    lines += [f"    {r}: {{result: '{v}', reason: 'r {r}'}}" for r, v in rules.items()]
    lines += [f"  overall_verdict: {{verdict: {verdict}, reason: 'v'}}", f"indeterminate: {str(indeterminate).lower()}"]
    return "\n".join(lines) + "\n"


def case_yaml(key: str = "AIRFLOW-1", reconstruction: str = "reconstructed") -> str:
    return (f"case_id: X\nhistorical_diff_status: verified\njira_links:\n"
            f"  - {{key: {key}, status: verified, reconstruction_status: {reconstruction}}}\n")


def frozen_results(c9: str = "VIOLATED", key: str = "AIRFLOW-1") -> list[dict]:
    msg = {"C1": f"{key}: {sg.CUTOFF_REASONS['C1']}", "C6": f"{key}: {sg.CUTOFF_REASONS['C6']}",
           "C3": f"{key}: {sg.CUTOFF_REASONS['C3']}", "C4": f"{key}: {sg.CUTOFF_REASONS['C4']}",
           "C8": f"{key}: {sg.CUTOFF_REASONS['C8']}", "C7": sg.C7_MESSAGE}
    out = []
    for r in sg.RULES:
        outcome = {"C2": "SATISFIED", "C5": "NOT_APPLICABLE", "C9": c9}.get(r, "INSUFFICIENT_EVIDENCE")
        out.append({"case": r, "outcome": outcome, "severity": "review", "required": True,
                    "message": msg.get(r, "m"), "evidence_ids": []})
    return out


def run_json(results: list[dict], verdict: str = "REVIEW", criteria: bool = False) -> dict:
    return {"status": "ok", "verdict": {"value": verdict}, "results": results,
            "evidence": {"frozen_jira_cutoff_keys": ["AIRFLOW-1"], "criteria": [{"criterion_id": "a"}] if criteria else [],
                         "candidates_top5": [],
                         "work_items": [{"key": "AIRFLOW-1", "commit_sha": "c1"}],
                         "changed": [{"entity_id": "m.f", "file": "airflow/m.py", "commit_shas": ["c1"]},
                                     {"entity_id": "t.g", "file": "tests/test_m.py", "commit_shas": ["c2"]}]}}


class Wilson(unittest.TestCase):
    def test_known_values(self):
        lo, hi = sg.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, places=4)
        self.assertAlmostEqual(hi, 0.7634, places=4)
        lo, hi = sg.wilson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.2775, places=4)
        lo, hi = sg.wilson(10, 10)
        self.assertAlmostEqual(lo, 0.7225, places=4)
        self.assertEqual(hi, 1.0)

    def test_n_zero_not_estimable(self):
        self.assertIsNone(sg.wilson(0, 0))
        r = sg.rate(0, 0)
        self.assertIsNone(r["value"])
        self.assertIn("not estimable", r["text"])

    def test_rejects_k_above_n(self):
        with self.assertRaises(ValueError):
            sg.wilson(3, 2)


class Confusion(unittest.TestCase):
    def test_counts_and_metrics(self):
        pairs = [("VIOLATED", "VIOLATED"), ("VIOLATED", "SATISFIED"), ("SATISFIED", "VIOLATED"),
                 ("SATISFIED", "SATISFIED"), ("SATISFIED", "SATISFIED"), ("NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE")]
        m = sg.confusion(pairs, sg.OUTCOMES)
        self.assertEqual(m["VIOLATED"]["VIOLATED"], 1)
        self.assertEqual(m["SATISFIED"]["SATISFIED"], 2)
        self.assertEqual(m["NOT_APPLICABLE"]["INSUFFICIENT_EVIDENCE"], 1)
        self.assertEqual(sum(sum(r.values()) for r in m.values()), 6)
        mm = sg.matrix_metrics(m)
        self.assertEqual(mm["agreement"]["k"], 3)
        self.assertEqual(mm["precision"]["k"], 1)
        self.assertEqual(mm["precision"]["n"], 2)
        self.assertEqual(mm["recall"]["n"], 2)
        self.assertAlmostEqual(mm["f1"], 0.5)
        # macro-F1 over the four present classes: V 0.5, S 2/3, NA 0, IE 0
        self.assertAlmostEqual(mm["macro_f1"], (0.5 + 2 / 3) / 4)

    def test_empty_matrix(self):
        mm = sg.matrix_metrics(sg.confusion([], sg.OUTCOMES))
        self.assertEqual(mm["n"], 0)
        self.assertIsNone(mm["agreement"]["value"])
        self.assertIsNone(mm["precision"]["value"])
        self.assertIsNone(mm["f1"])
        self.assertIsNone(mm["macro_f1"])

    def test_unknown_label_rejected(self):
        with self.assertRaises(ValueError):
            sg.confusion([("SATISFIED", "MAYBE")], sg.OUTCOMES)


class Scoring(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cases = self.root / "cases"
        self.cases.mkdir()
        self.scope = self.root / "scope.yaml"
        self.scope.write_text(SCOPE, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, cid, adj, case, run=None):
        d = self.cases / cid
        (d / "run").mkdir(parents=True)
        (d / "adjudicated.yaml").write_text(adj, encoding="utf-8")
        (d / "case.yaml").write_text(case, encoding="utf-8")
        if run is not None:
            (d / "run" / "run.json").write_text(json.dumps(run), encoding="utf-8")

    def test_exclusions_and_structural(self):
        self.add("AF-01", adjudicated("AF-01", REF), case_yaml(), run_json(frozen_results()))
        self.add("AR-01", adjudicated("AR-01", REF), case_yaml(), {"status": "failed", "error": "error (ConfigError): x",
                                                                 "error_source": "frozen.py:371"})
        self.add("SP-01", adjudicated("SP-01", REF, indeterminate=True), case_yaml(), run_json(frozen_results()))
        res = sg.score(self.cases, self.scope)
        # AF-01: 5 estimable rules compared, 4 not estimable excluded
        af = [c for c in res["comparisons"] if c["case_id"] == "AF-01"]
        self.assertEqual(sorted(c["rule"] for c in af), ["C1", "C2", "C6", "C7", "C9"])
        reasons = {(e["case_id"], e["rule"]): e["reason"] for e in res["excluded"]}
        self.assertIn("not estimable", reasons[("AF-01", "C3")])
        self.assertIn("frozen.py:371", reasons[("AR-01", "C1")])
        self.assertIn("run failed", reasons[("AR-01", "verdict")])
        self.assertIn("indeterminate", reasons[("SP-01", "C9")])
        self.assertEqual(len([e for e in res["excluded"] if e["case_id"] in ("AR-01", "SP-01")]), 20)
        flags = {c["rule"]: c["structural_source"] for c in af}
        self.assertIn("frozen_cutoff.py", flags["C1"])
        self.assertIn("frozen_cutoff.py", flags["C6"])
        self.assertIn("c7_test_evidence.py", flags["C7"])
        self.assertIn("pipeline.py:658-670", flags["C9"])
        self.assertEqual(flags["C2"], "")
        v = res["verdicts"]
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]["mismatch_kind"], "structural only")
        self.assertEqual(res["metrics"]["rules"]["C3"]["text"], "not estimable on this pilot")
        self.assertEqual(res["metrics"]["verdict"]["agreement"]["k"], 0)

    def test_c9_not_structural_when_keyless_commit_or_criteria(self):
        run = run_json(frozen_results())
        run["evidence"]["changed"][0]["commit_shas"] = ["c9"]   # production entity touched by a keyless commit
        self.add("AF-01", adjudicated("AF-01", REF), case_yaml(), run)
        self.add("AF-02", adjudicated("AF-02", REF), case_yaml(), run_json(frozen_results(), criteria=True))
        res = sg.score(self.cases, self.scope)
        c9 = {c["case_id"]: c for c in res["comparisons"] if c["rule"] == "C9"}
        self.assertEqual(c9["AF-01"]["structural_source"], "")
        self.assertEqual(c9["AF-01"]["cause"], "to review")
        self.assertEqual(c9["AF-02"]["structural_source"], "")

    def test_c9_flags_split(self):
        run = run_json(frozen_results())
        run["evidence"]["changed"] += [{"entity_id": "m.h", "file": "airflow/n.py", "commit_shas": ["c9"]},
                                       {"entity_id": "m.f", "file": "airflow/m.py", "commit_shas": ["c1"]}]
        flags = {f["entity_id"]: f for f in sg.c9_flags(run)}
        self.assertEqual(sorted(flags), ["m.f", "m.h"])          # test entity skipped, duplicate counted once
        self.assertEqual(flags["m.f"]["condition"], "b")
        self.assertIn("pipeline.py:658-670", flags["m.f"]["structural_source"])
        self.assertEqual(flags["m.h"]["condition"], "a")
        self.assertEqual(flags["m.h"]["structural_source"], "")
        info = sg.semantic_inputs(run)
        self.assertEqual((info["criteria"], info["candidates_top5"], info["c9_flags_a"], info["c9_flags_b"],
                          info["c9_flags_b_structural"]), (0, 0, 1, 1, 1))
        run["evidence"]["candidates_top5"] = [{"criterion_id": "AIRFLOW-1:v1:ac1", "entity_id": "m.f"}]
        self.assertEqual([f["entity_id"] for f in sg.c9_flags(run)], ["m.h"])   # m.f explained by top-5

    def test_c9_conftest_cause(self):
        run = run_json(frozen_results())
        run["evidence"]["changed"] = [{"entity_id": "p.conftest.f", "file": "python/p/conftest.py", "commit_shas": ["c7"]}]
        self.add("AR-03", adjudicated("AR-03", dict(REF, C9="NOT_APPLICABLE")), case_yaml(), run)
        res = sg.score(self.cases, self.scope)
        c9 = next(c for c in res["comparisons"] if c["rule"] == "C9")
        self.assertEqual(c9["structural_source"], "")
        self.assertEqual(c9["cause"], sg.CAUSE_C9_TEST_PATHS)

    def test_no_scored_key_rule_and_sensitivity(self):
        no_key_case = "case_id: X\nhistorical_diff_status: verified\njira_links: []\n"
        ref = dict(REF, C1="INSUFFICIENT_EVIDENCE", C6="INSUFFICIENT_EVIDENCE", C9="VIOLATED")
        run = run_json(frozen_results())
        for r in run["results"]:       # a no-key run: C1/C6/C7 are not wrapped; C9 flags a keyless commit
            r["outcome"] = {"C1": "INSUFFICIENT_EVIDENCE", "C6": "INSUFFICIENT_EVIDENCE", "C7": "NOT_APPLICABLE",
                            "C9": "VIOLATED"}.get(r["case"], r["outcome"])
            r["message"] = "no work item" if r["case"] in ("C1", "C6") else r["message"]
        run["evidence"]["work_items"], run["evidence"]["frozen_jira_cutoff_keys"] = [], []
        self.add("SP-03", adjudicated("SP-03", ref, verdict="REVIEW"), no_key_case, run)
        primary = sg.score(self.cases, self.scope)
        c9 = next(c for c in primary["comparisons"] if c["rule"] == "C9")
        self.assertEqual(c9["reference"], "INSUFFICIENT_EVIDENCE")
        self.assertFalse(c9["match"])
        self.assertIn("no-scored-key", c9["cause"])
        self.assertIn("adjudicated VIOLATED", c9["reference_note"])
        alt = sg.score(self.cases, self.scope, no_key_rule=False)
        self.assertTrue(next(c for c in alt["comparisons"] if c["rule"] == "C9")["match"])
        sens = sg.sensitivity(primary, alt)
        self.assertEqual(sorted(sens["rules"]), ["C9"])
        self.assertEqual(sens["rules"]["C9"]["agreement"]["k"], 1)
        self.assertEqual(sens["pooled_rule_agreement"]["k"], primary["metrics"]["pooled_rule_agreement"]["k"] + 1)
        self.assertNotIn("verdict", sens)                 # the rule rewrites rules, never the verdict
        self.assertEqual([a["rule"] for a in sens["affected_comparisons"]], ["C9"])

    def test_created_text_only_reference(self):
        ref = dict(REF, C6="VIOLATED")
        self.add("AR-01", adjudicated("AR-01", ref, key="ARROW-1"), case_yaml("ARROW-1", "created_text_only"),
                 run_json(frozen_results(key="ARROW-1")))
        res = sg.score(self.cases, self.scope)
        refs = {c["rule"]: c for c in res["comparisons"]}
        self.assertEqual(refs["C1"]["reference"], "INSUFFICIENT_EVIDENCE")   # SATISFIED never stands
        self.assertEqual(refs["C6"]["reference"], "INSUFFICIENT_EVIDENCE")   # no known-history key carries it
        self.assertIn("created_text_only", refs["C1"]["reference_note"])
        self.assertEqual(res["history_unknown"], [{"case_id": "AR-01", "keys": ["ARROW-1"]}])

    def test_known_history_key_carries_violation(self):
        unknown, keys = ["ARROW-2"], ["ARROW-1", "ARROW-2"]
        rules, notes = sg.reference_rules({"rules": {"C1": {"result": "VIOLATED"}, "C6": {"result": "SATISFIED"}}},
                                          keys, unknown)
        self.assertEqual(rules["C1"], "VIOLATED")
        self.assertEqual(rules["C6"], "INSUFFICIENT_EVIDENCE")
        self.assertNotIn("C1", notes)

    def test_no_comparisons_all_not_estimable(self):
        res = sg.score(self.cases, self.scope)
        self.assertEqual(res["comparisons"], [])
        self.assertIn("not estimable", res["metrics"]["rules"]["C1"]["agreement"]["text"])
        self.assertIn("not estimable", res["metrics"]["verdict"]["agreement"]["text"])

    def test_write_all(self):
        self.add("AF-01", adjudicated("AF-01", REF), case_yaml(), run_json(frozen_results()))
        res = sg.score(self.cases, self.scope)
        out = self.root / "out"
        sg.write_all(res, out)
        for name in ("rule_comparisons.csv", "verdicts.csv", "excluded_comparisons.csv", "metrics.json",
                     "confusion_C1.csv", "confusion_verdict.csv", "runs.csv"):
            self.assertTrue((out / name).is_file(), name)
        self.assertFalse((out / "confusion_C3.csv").exists())
        row = (out / "confusion_C9.csv").read_text(encoding="utf-8").splitlines()[1]
        self.assertTrue(row.startswith("SATISFIED,0,1,0,0,1"))


if __name__ == "__main__":
    unittest.main()
