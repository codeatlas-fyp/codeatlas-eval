"""Tests for scripts/late_requirement_edits.py (C6 late-edit rare case; standard library only, synthetic data).

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import late_requirement_edits as le
import sample_cases as sc
from common import read_csv, write_csv


def edit(at, field="description"):
    return {"created": at, "items": [{"field": field, "fromString": "old", "toString": "new"}]}


def commits(*dates):
    return [{"commit": {"committer": {"date": d}}} for d in dates]


def pool_row(pr, cat="requirement_changed", key=None, merged="2022-04-10T00:00:00Z", **kw):
    row = {"repo": "arrow", "pr_number": str(pr), "pr_url": f"u/{pr}", "merged_at": merged,
           "provisional_category": cat, "included": "yes", "keys_found": key or f"ARROW-{pr}",
           "title": f"PR {pr}", "base_at_merge": "b", "head_at_merge": "h", "merge_base_sha": "m",
           "key_locations": f"{key or f'ARROW-{pr}'}:commit+title"}
    row.update(kw)
    return row


class PureTests(unittest.TestCase):
    def test_last_commit_is_the_latest_committer_date(self):
        self.assertEqual(le.last_commit_time(commits("2022-04-02T00:00:00Z", "2022-04-05T00:00:00Z",
                                                     "2022-04-03T00:00:00Z")), "2022-04-05T00:00:00Z")
        self.assertIsNone(le.last_commit_time([]))

    def test_late_edit_window_is_after_last_commit_up_to_the_merge(self):
        issue = {"changelog": {"histories": [
            edit("2022-04-04T00:00:00.000+0000"),                   # before the last commit: not late
            edit("2022-04-06T00:00:00.000+0000"),                   # late
            edit("2022-04-07T00:00:00.000+0000", field="status"),   # late but not summary/description
            edit("2022-04-10T00:00:00.000+0000", field="summary"),  # exactly at the merge: late
            edit("2022-04-11T00:00:00.000+0000"),                   # after the merge: not late
        ]}}
        got = le.late_edit_times(issue, "2022-04-05T00:00:00Z", "2022-04-10T00:00:00Z")
        self.assertEqual(got, ["2022-04-06T00:00:00.000+0000", "2022-04-10T00:00:00.000+0000"])

    def test_seeded_order_is_fixed_and_independent_of_input_order(self):
        cands = [("arrow", "5"), ("airflow", "10"), ("spark", "3"), ("airflow", "2")]
        a = le.seeded_order(cands)
        self.assertEqual(a, le.seeded_order(list(reversed(cands))))
        self.assertEqual(sorted(a), sorted(cands))


class MainTests(unittest.TestCase):
    def run_main(self, tmp, issues, rows, cases_rows=(), add=False, status="reconstructed"):
        pool_dir = tmp / "pool"
        write_csv(pool_dir / "arrow_pool.csv", rows, list(rows[0]))
        cases = tmp / "cases.csv"
        write_csv(cases, list(cases_rows), sc._case_fields())
        args = ["--repos", "arrow", "--pool-dir", str(pool_dir), "--cases", str(cases),
                "--dev-cases", str(tmp / "none.csv"), "--report", str(tmp / "report.md")]
        with mock.patch.object(le.common, "jira_issue_for", lambda cfg, key, pr=None: issues[key]), \
                mock.patch.object(le, "reconstruct_at", lambda issue, cutoff: {"status": status}), \
                contextlib.redirect_stdout(io.StringIO()):
            le.main(args + (["--add"] if add else []))
        return (tmp / "report.md").read_text(encoding="utf-8"), read_csv(cases)

    def write_commits(self, tmp, pr, *dates):
        d = tmp / "pool" / "raw" / "arrow" / str(pr)
        d.mkdir(parents=True, exist_ok=True)
        (d / "commits.json").write_text(json.dumps(commits(*dates)), encoding="utf-8")

    def test_lists_late_not_late_unknown_and_skipped_and_adds_the_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            rows = [pool_row(1), pool_row(2), pool_row(3), pool_row(4), pool_row(5, cat="no_approval"),
                    pool_row(6, title="Revert \"x\"")]
            for pr in (1, 2, 4):
                self.write_commits(tmp, pr, "2022-04-01T00:00:00Z", "2022-04-05T00:00:00Z")
            issues = {"ARROW-1": {"changelog": {"histories": [edit("2022-04-06T00:00:00.000+0000")]}},
                      "ARROW-2": {"changelog": {"histories": [edit("2022-04-03T00:00:00.000+0000")]}},
                      "ARROW-4": {"changelog": {"histories": [edit("2022-04-08T00:00:00.000+0000")]}}}
            kept = [sc.case_row(pool_row(4), "arrow", "AR-01", "pilot", {"analysis_root": "python/"}),
                    sc.case_row(pool_row(9), "arrow", "AR-R01", "rare", {"analysis_root": "python/"})]
            text, cases = self.run_main(tmp, issues, rows, kept, add=True)
            self.assertIn("| arrow | #1 | ARROW-1 | late_edit |", text)
            self.assertIn("| arrow | #2 | ARROW-2 | edited_before_last_commit |", text)
            self.assertIn("| arrow | #3 | ARROW-3 | unknown | no cached commits.json", text)
            self.assertIn("| arrow | #4 | ARROW-4 | skipped | already a case |", text)
            self.assertNotIn("#5", text)                     # not requirement_changed
            self.assertNotIn("#6", text)                     # a revert
            self.assertIn("1. arrow #1", text)
            self.assertEqual([(c["case_id"], c["pr_number"], c["set"]) for c in cases[2:]], [("AR-R02", "1", "rare")])

    def test_a_late_edit_on_an_uncertain_key_is_listed_but_never_added(self):
        # airflow #6805 (28 Nov 2026): AIRFLOW-6240 was only in the PR description, so prepare_packets.py could not
        # score it. The row stays in the seeded order, marked, and --add takes the next row instead.
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            rows = [pool_row(1, key_locations="ARROW-1:body"), pool_row(2)]
            for pr in (1, 2):
                self.write_commits(tmp, pr, "2022-04-05T00:00:00Z")
            issues = {k: {"changelog": {"histories": [edit("2022-04-06T00:00:00.000+0000")]}}
                      for k in ("ARROW-1", "ARROW-2")}
            order = le.seeded_order([("arrow", "1"), ("arrow", "2")])
            text, cases = self.run_main(tmp, issues, rows, add=True)
            self.assertIn("| arrow | #1 | ARROW-1 | late_edit |", text)   # still reported as a late edit
            self.assertIn("#1 - not scorable: the late-edited key's link is uncertain", text)
            self.assertNotIn("#2 - not scorable", text)
            self.assertEqual([i for i, c in enumerate(order) if c[1] == "1"][0] + 1,
                             int(text.split(". arrow #1")[0].split("\n")[-1]))      # order unchanged
            self.assertEqual([(c["case_id"], c["pr_number"]) for c in cases], [("AR-R01", "2")])

    def test_only_uncertain_late_edits_means_sandbox_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.write_commits(tmp, 1, "2022-04-05T00:00:00Z")
            issues = {"ARROW-1": {"changelog": {"histories": [edit("2022-04-06T00:00:00.000+0000")]}}}
            text, cases = self.run_main(tmp, issues, [pool_row(1, key_locations="ARROW-1:body")], add=True)
            self.assertIn("has a scorable late-edited key, so C6 VIOLATED is covered only by the sandbox", text)
            self.assertEqual(cases, [])

    def test_scorable_and_late_keys(self):
        self.assertEqual(le.scorable_keys({"key_locations": "A-1:body;A-2:title;A-3:commit+body"}), {"A-2", "A-3"})
        self.assertEqual(le.scorable_keys({"key_locations": ""}), set())
        self.assertEqual(le.late_keys("last commit x, merged y; edited A-1 t1, A-1 t2, A-2 t3"), {"A-1", "A-2"})
        self.assertEqual(le.late_keys("no summary or description edit"), set())

    def test_unknown_history_is_never_a_late_edit(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.write_commits(tmp, 1, "2022-04-05T00:00:00Z")
            issues = {"ARROW-1": {"changelog": {"histories": [edit("2022-04-06T00:00:00.000+0000")]}}}
            text, cases = self.run_main(tmp, issues, [pool_row(1)], add=True, status=le.CREATED_TEXT_ONLY)
            self.assertIn("unknown | ARROW-1 edit history unknown", text)
            self.assertIn("covered only by the sandbox", text)
            self.assertEqual(cases, [])


if __name__ == "__main__":
    unittest.main()
