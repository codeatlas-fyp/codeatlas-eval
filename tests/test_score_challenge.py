"""Tests for scripts/score_challenge.py: EXPECTED.md parsing, deciding rules, structural vs evidence mismatches,
the manifest deciding what is counted, and fail-closed identity, policy and cohort checks (temporary folders only,
no network).

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import score_challenge as sc  # noqa: E402

RULE_NAMES = {"C1": "Requirement changed after work began", "C2": "PR modifies its own governance",
              "C3": "Requirement not approved", "C4": "Assignee is not the implementer",
              "C5": "Code owner did not approve the head commit", "C6": "Implementation built on a superseded version",
              "C7": "Test evidence", "C8": "Priority changed without authority", "C9": "Unexplained code change"}


def expected_md(rules: dict[str, str], verdict: str, tail: str = "") -> str:
    rows = "\n".join(f"| {r} {RULE_NAMES[r]} | review | {v} | reason | src |" for r, v in rules.items())
    return (f"# X\n\n## Expected rule results\n\n| rule | severity | expected | reason | source |\n|---|---|---|---|---|\n"
            f"{rows}\n\n## Verdict\n\n**{verdict}**{tail}\n")


SAT = {f"C{i}": "SATISFIED" for i in range(1, 10)} | {"C7": "NOT_APPLICABLE"}


def result(case: str, outcome: str, severity: str = "review", message: str = "") -> dict:
    return {"case": case, "outcome": outcome, "severity": severity, "required": True, "message": message,
            "evidence_ids": []}


def frozen_run(verdict: str, results: list[dict], changed: list[dict] | None = None) -> dict:
    return {"status": "ok", "codeatlas_sha": sc.CODEATLAS_SHA,
            "verdict": {"value": verdict, "ruleset_version": "x"}, "results": results,
            "evidence": {"criteria": [], "candidates_top5": [], "frozen_jira_cutoff_keys": ["SBX-1"],
                         "work_items": [{"key": "SBX-1", "commit_sha": "a" * 40}],
                         "changed": changed if changed is not None else
                         [{"entity_id": "m.f", "file": "m.py", "commit_shas": ["a" * 40]}]}}


def all_results(over: dict[str, dict]) -> list[dict]:
    base = {r: result(r, v) for r, v in SAT.items()}
    base.update(over)
    return list(base.values())


class ParseTest(unittest.TestCase):
    def test_rules_and_verdict(self):
        rules, verdict = sc.read_expected(expected_md(SAT, "PASS", " (no rule VIOLATED or INSUFFICIENT_EVIDENCE)"))
        self.assertEqual(rules["C7"], "NOT_APPLICABLE")
        self.assertEqual(verdict, "PASS")

    def test_missing_rule_is_refused(self):
        with self.assertRaises(ValueError):
            sc.read_expected(expected_md({k: v for k, v in SAT.items() if k != "C4"}, "PASS"))

    def test_deciding_rules(self):
        text = expected_md(SAT, "FAIL", " (deciding row: C3 VIOLATED, block; C1 and C6 VIOLATED, review, also fire)")
        self.assertEqual(sc.expected_deciding(text), ["C1", "C3", "C6"])
        self.assertEqual(sc.expected_deciding(expected_md(SAT, "PASS", " (no rule VIOLATED or ...)")), [])

    def test_real_expected_files_parse(self):
        for f in sorted((sc.CHALLENGE).glob("CH-*/EXPECTED.md")):
            with self.subTest(case=f.parent.name):
                rules, verdict = sc.read_expected(f.read_text(encoding="utf-8"))
                self.assertEqual(len(rules), 9)


class ClassifyTest(unittest.TestCase):
    def test_cutoff_wrapper_is_structural(self):
        res = result("C3", "INSUFFICIENT_EVIDENCE", "block", "SBX-1: " + sc.CUTOFF_REASONS["C3"])
        self.assertEqual(sc.structural("C3", res, frozen_run("REVIEW", [])), sc.SRC_CUTOFF_RULE)

    def test_c7_stub_is_structural(self):
        res = result("C7", "INSUFFICIENT_EVIDENCE", message=sc.C7_MESSAGE)
        self.assertEqual(sc.structural("C7", res, frozen_run("REVIEW", [])), sc.SRC_C7_STUB)

    def test_c9_without_criteria_is_structural_only_when_every_entity_is_keyed(self):
        res = result("C9", "VIOLATED")
        self.assertEqual(sc.structural("C9", res, frozen_run("REVIEW", [])), sc.SRC_NO_CRITERIA)
        unkeyed = frozen_run("REVIEW", [], [{"entity_id": "m.g", "file": "m.py", "commit_shas": ["b" * 40]}])
        self.assertEqual(sc.structural("C9", res, unkeyed), "")

    def test_c9_ignores_test_files_as_c9_at_4_does(self):
        run = frozen_run("REVIEW", [], [{"entity_id": "m.f", "file": "m.py", "commit_shas": ["a" * 40]},
                                        {"entity_id": "c.fx", "file": "conftest.py", "commit_shas": ["b" * 40]}])
        self.assertEqual(sc.structural("C9", result("C9", "VIOLATED"), run), sc.SRC_NO_CRITERIA)

    def test_other_outcome_is_evidence(self):
        self.assertEqual(sc.structural("C5", result("C5", "VIOLATED", "block"), frozen_run("FAIL", [])), "")


POLICY_BYTES = b"version: 1\n"


def policy_hash() -> str:
    import hashlib

    return hashlib.sha256(POLICY_BYTES).hexdigest()


class ScoreTest(unittest.TestCase):
    def make(self, root: Path, cid: str, exp: str, run: dict, identity: bool = True) -> None:
        """One case folder. With `identity`, the run carries this case's id and the test policy hash unless the
        run already sets them."""
        d = root / cid / "run"
        d.mkdir(parents=True)
        (root / cid / "EXPECTED.md").write_text(exp, encoding="utf-8")
        if identity:
            run = {"case_id": cid, "policy_sha256": policy_hash(), "set": "scored"} | run
        (d / "run.json").write_text(json.dumps(run), encoding="utf-8")

    def finish(self, root: Path, rehearsal: tuple[str, ...] = ("CH-18-R",), extra: str = "") -> Path:
        """Write cases.csv for every case folder (rehearsal rows are demo_rehearsal) and the policy; return it."""
        rows = [f"{d.name},challenge,{'demo_rehearsal' if d.name in rehearsal else 'supported_approval'}"
                for d in sorted(root.glob("CH-*"))]
        (root / "cases.csv").write_text("case_id,set,category_provisional\n" + "\n".join(rows) + "\n" + extra,
                                        encoding="utf-8")
        policy = root / "sandbox.yaml"
        policy.write_bytes(POLICY_BYTES)
        return policy

    def score(self, root: Path, **kwargs) -> dict:
        return sc.score(root, policy=self.finish(root), **kwargs)

    def test_rehearsal_not_counted_and_kinds(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c3 = result("C3", "INSUFFICIENT_EVIDENCE", "block", "K: " + sc.CUTOFF_REASONS["C3"])
            self.make(root, "CH-01", expected_md(SAT, "PASS", " (no rule VIOLATED or ...)"),
                      frozen_run("REVIEW", all_results({"C3": c3, "C9": result("C9", "VIOLATED")})))
            self.make(root, "CH-02", expected_md(SAT | {"C5": "VIOLATED"}, "FAIL", " (deciding row: C5 VIOLATED, block)"),
                      frozen_run("FAIL", all_results({"C5": result("C5", "SATISFIED", "block"),
                                                      "C2": result("C2", "VIOLATED")})))
            self.make(root, "CH-18-R", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})))
            out = self.score(root)
            m = out["metrics"]
            self.assertEqual(m["scored_cases"], ["CH-01", "CH-02"])
            self.assertEqual(m["verdict"]["agreement"]["n"], 2)
            self.assertEqual(m["per_rule"]["C3"]["mismatches_structural"], 1)
            self.assertEqual(m["per_rule"]["C5"]["mismatches_evidence"], 1)
            v = {x["case_id"]: x for x in out["verdicts"]}
            self.assertEqual(v["CH-01"]["mismatch_kind"], "structural only")
            self.assertTrue(v["CH-02"]["match"])
            self.assertFalse(v["CH-02"]["deciding_rule_overlap"])  # FAIL from no block rule: matched by chance
            self.assertFalse(v["CH-02"]["deciding_rule_exact"])
            self.assertFalse(v["CH-18-R"]["counted"])

    def test_failed_run_counts_as_a_mismatch_in_the_full_denominator(self):
        # TECH-016 / R04: a failed run is not filtered out of the denominator.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make(root, "CH-01", expected_md(SAT, "PASS"),
                      {"status": "failed", "error": "boom", "codeatlas_sha": sc.CODEATLAS_SHA})
            self.make(root, "CH-02", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})))
            out = self.score(root)
            m = out["metrics"]
            self.assertEqual(m["failed_runs"], ["CH-01"])
            self.assertEqual((m["verdict"]["agreement"]["k"], m["verdict"]["agreement"]["n"]), (1, 2))
            self.assertEqual(m["per_rule"]["C1"]["agreement"]["n"], 2)
            self.assertEqual(m["verdict"]["mismatches_no_result"], 1)
            self.assertEqual(m["verdict"]["confusion"]["PASS"]["NO_RESULT"], 1)

    def test_run_from_another_codeatlas_revision_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            other = frozen_run("PASS", all_results({})) | {"codeatlas_sha": "b" * 40}
            self.make(root, "CH-01", expected_md(SAT, "PASS"), other)
            out = self.score(root)
            m = out["metrics"]
            self.assertEqual(m["rejected_revision"], ["CH-01"])
            self.assertEqual((m["verdict"]["agreement"]["k"], m["verdict"]["agreement"]["n"]), (0, 1))
            self.assertIn("scoring requires", out["runs"][0]["error"])
            with mock.patch.object(sc, "CHALLENGE", root), mock.patch.object(sc, "POLICY", root / "sandbox.yaml"), \
                    mock.patch.object(sc, "write_all"):
                self.assertEqual(sc.main(["--out", str(root / "out")]), 1)
            # The same run is accepted when its revision is the one being scored.
            self.assertEqual(self.score(root, codeatlas_sha="b" * 40)["metrics"]["rejected_revision"], [])

    def test_no_metric_drops_structural_mismatches_from_its_denominator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c3 = result("C3", "INSUFFICIENT_EVIDENCE", "block", "K: " + sc.CUTOFF_REASONS["C3"])
            self.make(root, "CH-01", expected_md(SAT, "PASS"), frozen_run("REVIEW", all_results({"C3": c3})))
            m = self.score(root)["metrics"]
            self.assertNotIn("agreement_excluding_structural", json.dumps(m))
            self.assertEqual(m["per_rule"]["C3"]["structural_share_of_comparisons"]["text"].split(" ")[0], "1/1")


class AuditAcceptanceTest(unittest.TestCase):
    """FINAL_AUDIT TECH-005, TECH-007 and TECH-016 acceptance cases."""

    make = ScoreTest.make
    finish = ScoreTest.finish
    score = ScoreTest.score

    def test_structural_eligibility_is_the_same_for_a_match_and_a_mismatch(self):
        # TECH-005: CH-01 expects C3 INSUFFICIENT_EVIDENCE (match), CH-02 expects SATISFIED (mismatch); both rows
        # have the same frozen cutoff source and must get the same eligibility disposition.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            c3 = result("C3", "INSUFFICIENT_EVIDENCE", "block", "K: " + sc.CUTOFF_REASONS["C3"])
            self.make(root, "CH-01", expected_md(SAT | {"C3": "INSUFFICIENT_EVIDENCE"}, "REVIEW"),
                      frozen_run("REVIEW", all_results({"C3": c3})))
            self.make(root, "CH-02", expected_md(SAT, "PASS"), frozen_run("REVIEW", all_results({"C3": c3})))
            out = self.score(root)
            c3_rows = {r["case_id"]: r for r in out["rows"] if r["rule"] == "C3"}
            self.assertTrue(c3_rows["CH-01"]["match"])
            self.assertFalse(c3_rows["CH-02"]["match"])
            self.assertEqual(c3_rows["CH-01"]["structural_source"], c3_rows["CH-02"]["structural_source"])
            self.assertEqual(out["metrics"]["per_rule"]["C3"]["structural_source_rows"], {"matched": 1, "mismatched": 1})
            self.assertEqual(out["metrics"]["per_rule"]["C3"]["agreement"]["text"].split(" ")[0], "1/2")

    def test_partial_deciding_rule_overlap_is_not_exact(self):
        # TECH-007: CH-08 expected C2 and returned C2 and C9.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make(root, "CH-08", expected_md(SAT | {"C2": "VIOLATED"}, "FAIL", " (deciding row: C2 VIOLATED, block)"),
                      frozen_run("FAIL", all_results({"C2": result("C2", "VIOLATED", "block"),
                                                      "C9": result("C9", "VIOLATED", "block")})))
            out = self.score(root)
            v = out["verdicts"][0]
            self.assertTrue(v["deciding_rule_overlap"])
            self.assertFalse(v["deciding_rule_exact"])
            m = out["metrics"]["verdict"]
            self.assertEqual(m["agreement_deciding_rule_overlap"]["text"].split(" ")[0], "1/1")
            self.assertEqual(m["agreement_deciding_rule_exact"]["text"].split(" ")[0], "0/1")

    def test_run_for_another_case_or_policy_is_refused(self):
        # TECH-016: revision, case identity and policy are all checked before scoring.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ok = frozen_run("PASS", all_results({}))
            self.make(root, "CH-01", expected_md(SAT, "PASS"), ok)
            self.make(root, "CH-02", expected_md(SAT, "PASS"), ok | {"case_id": "CH-01"})  # CH-01's run copied
            self.make(root, "CH-03", expected_md(SAT, "PASS"), ok | {"policy_sha256": "0" * 64})
            m = self.score(root)["metrics"]
            self.assertEqual(m["rejected_case_or_policy"], ["CH-02", "CH-03"])
            self.assertEqual((m["verdict"]["agreement"]["k"], m["verdict"]["agreement"]["n"]), (1, 3))
            # CRLF and LF checkouts of the same policy file are the same policy.
            self.assertEqual(len(sc.policy_hashes(root / "sandbox.yaml")), 2)


class FailClosedTest(unittest.TestCase):
    """Areej's PR #11 review: identity, policy and cohort problems are refused, never scored or only reported."""

    make = ScoreTest.make
    finish = ScoreTest.finish
    score = ScoreTest.score

    def one(self, root: Path, run_extra: dict, identity: bool = True) -> dict:
        self.make(root, "CH-01", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})) | run_extra,
                  identity=identity)
        return self.score(root)

    def test_missing_null_or_empty_case_id_is_refused(self):
        for bad in ({"case_id": None}, {"case_id": ""}, {"case_id": "  "}, {"case_id": 7}, "absent"):
            with self.subTest(case_id=bad), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                if bad == "absent":
                    out = self.one(root, {"policy_sha256": policy_hash(), "set": "scored"}, identity=False)
                else:
                    out = self.one(root, bad)
                m = out["metrics"]
                self.assertEqual(m["rejected_case_or_policy"], ["CH-01"])
                self.assertEqual(m["verdict"]["agreement"]["k"], 0)
                self.assertIn("no case id", out["runs"][0]["error"])

    def test_missing_null_or_empty_policy_hash_is_refused(self):
        for bad in ({"policy_sha256": None}, {"policy_sha256": ""}, "absent"):
            with self.subTest(policy=bad), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                if bad == "absent":
                    out = self.one(root, {"case_id": "CH-01", "set": "scored"}, identity=False)
                else:
                    out = self.one(root, bad)
                self.assertEqual(out["metrics"]["rejected_case_or_policy"], ["CH-01"])
                self.assertIn("no policy hash", out["runs"][0]["error"])

    def test_missing_policy_file_stops_the_scoring(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make(root, "CH-01", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})))
            self.finish(root)
            with self.assertRaises(FileNotFoundError):
                sc.score(root, policy=root / "missing.yaml")
            with self.assertRaises(ValueError):  # another folder without a policy is not scored without one
                sc.score(root)
            with mock.patch.object(sc, "CHALLENGE", root), mock.patch.object(sc, "POLICY", root / "missing.yaml"), \
                    mock.patch.object(sc, "write_all") as written:
                self.assertEqual(sc.main([]), 1)
                written.assert_not_called()

    def test_material_cohort_problems_stop_the_scoring(self):
        cases = {
            "manifest missing": lambda root: (root / "cases.csv").unlink(),
            "folder not in manifest": lambda root: self.make(
                root, "CH-02", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({}))),
            "row without folder": lambda root: (root / "cases.csv").write_text(
                (root / "cases.csv").read_text(encoding="utf-8") + "CH-99,challenge,y\n", encoding="utf-8"),
            "duplicate row": lambda root: (root / "cases.csv").write_text(
                (root / "cases.csv").read_text(encoding="utf-8") + "CH-01,challenge,x\n", encoding="utf-8"),
            "empty case id": lambda root: (root / "cases.csv").write_text(
                (root / "cases.csv").read_text(encoding="utf-8") + ",challenge,x\n", encoding="utf-8"),
            "row outside the challenge set": lambda root: (root / "cases.csv").write_text(
                (root / "cases.csv").read_text(encoding="utf-8").replace("CH-01,challenge", "CH-01,scored"),
                encoding="utf-8"),
            "dev run": lambda root: (root / "CH-01" / "run" / "run.json").write_text(json.dumps(
                frozen_run("PASS", all_results({})) | {"case_id": "CH-01", "policy_sha256": policy_hash(),
                                                       "set": "dev"}), encoding="utf-8"),
        }
        for name, damage in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.make(root, "CH-01", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})))
                policy = self.finish(root)
                damage(root)
                with self.assertRaises(sc.CohortError):
                    sc.score(root, policy=policy)
        with tempfile.TemporaryDirectory() as tmp:  # main refuses and writes nothing
            root = Path(tmp)
            self.make(root, "CH-01", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})))
            self.finish(root)
            (root / "cases.csv").unlink()
            with mock.patch.object(sc, "CHALLENGE", root), mock.patch.object(sc, "POLICY", root / "sandbox.yaml"), \
                    mock.patch.object(sc, "write_all") as written:
                self.assertEqual(sc.main([]), 1)
                written.assert_not_called()

    def test_manifest_decides_what_is_counted(self):
        # Not the case id: a rehearsal row under another id is not counted, and CH-18-R is counted when the
        # manifest says it is an ordinary case.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for cid in ("CH-01", "CH-05", "CH-18-R"):
                self.make(root, cid, expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})))
            out = sc.score(root, policy=self.finish(root, rehearsal=("CH-05",)))
            self.assertEqual(out["metrics"]["scored_cases"], ["CH-01", "CH-18-R"])
            self.assertEqual(out["metrics"]["rehearsal_not_counted"], ["CH-05"])
            self.assertEqual(out["metrics"]["cohort_check"]["not_counted_from_manifest"], ["CH-05"])

    def test_scored_label_on_a_rehearsal_run_is_reported_not_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make(root, "CH-01", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})))
            self.make(root, "CH-18-R", expected_md(SAT, "PASS"), frozen_run("PASS", all_results({})))
            check = self.score(root)["metrics"]["cohort_check"]
            self.assertEqual(check["run_set_says_scored_for_rehearsal"], ["CH-18-R"])
            self.assertEqual(check["problems"], [])


class CommittedResultsTest(unittest.TestCase):
    def test_committed_results_are_reproduced_exactly(self):
        """The fail-closed checks change no valid historical metric: rescoring the committed runs gives the
        committed CSVs byte for byte (line endings aside) and the same metrics apart from the extended cohort_check."""
        committed = sc.OUT
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            sc.write_all(sc.score(), out)
            for f in sorted(committed.glob("*.csv")):
                with self.subTest(file=f.name):
                    # Same bytes apart from line endings: a Windows checkout (core.autocrlf) turns the
                    # committed LF files into CRLF.
                    self.assertEqual((out / f.name).read_bytes().replace(b"\r\n", b"\n"),
                                     f.read_bytes().replace(b"\r\n", b"\n"))
            old = json.loads((committed / "metrics.json").read_text(encoding="utf-8"))
            new = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
            old.pop("cohort_check")
            new.pop("cohort_check")
            self.assertEqual(new, old)

    def test_committed_challenge_runs_keep_their_unconditional_counts(self):
        m = sc.score()["metrics"]
        self.assertEqual(m["rejected_revision"], [])
        self.assertEqual(m["rejected_case_or_policy"], [])
        self.assertEqual(m["verdict"]["agreement"]["text"].split(" ")[0], "7/12")
        self.assertEqual(m["all_rules"]["agreement"]["text"].split(" ")[0], "32/108")


if __name__ == "__main__":
    unittest.main()


class CategoryValidationTest(unittest.TestCase):
    def test_unknown_and_empty_categories_fail_closed(self):
        for category in ["unknown", "", "typo_rehearsal"]:
            with self.subTest(category=category), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                (root/"cases.csv").write_text("case_id,set,category_provisional\nCH-01,challenge,"+category+"\n",encoding="utf-8")
                with self.assertRaises(sc.CohortError):sc.read_manifest(root)


class MissingRunDenominatorTest(unittest.TestCase):
    make=ScoreTest.make
    finish=ScoreTest.finish
    def test_missing_and_invalid_run_keep_full_denominator(self):
        for content in [None,"{broken", "[]"]:
            with self.subTest(content=content), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                self.make(root,"CH-01",expected_md(SAT,"PASS"),frozen_run("PASS",all_results({})))
                policy=self.finish(root)
                path=root/"CH-01/run/run.json"
                if content is None:path.unlink()
                else:path.write_text(content,encoding="utf-8")
                result=sc.score(root,policy=policy)
                self.assertEqual(len(result["rows"]),9)
                self.assertFalse(any(row["match"] for row in result["rows"]))
                self.assertEqual(result["metrics"]["verdict"]["agreement"]["n"],1)
