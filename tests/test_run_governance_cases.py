"""Tests for scripts/run_governance_cases.py: the clone folder comes from eval/repos.json by `github`, the V1 real
cases (and AF-D01) still map to airflow/arrow/spark exactly as before, and the command recorded for every V1 run
is reproduced byte-for-byte. Nothing is run and no case folder is written.

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import run_governance_cases as rg  # noqa: E402

ROOT = rg.ROOT
V1_CASES = sorted((ROOT / "eval" / "cases").glob("*/case.yaml")) + [ROOT / "eval" / "dev_cases" / "AF-D01" / "case.yaml"]


def fake_args() -> argparse.Namespace:
    return argparse.Namespace(python="python", codeatlas_src=Path("src"), store=Path("store"))


class RepoFolderTest(unittest.TestCase):
    def test_sandbox_maps_to_its_clone_folder(self):
        self.assertEqual(rg.repo_folder("codeatlas-fyp/codeatlas-sandbox"), "sandbox")

    def test_apache_repos_map_as_in_v1(self):
        for name in ("airflow", "arrow", "spark"):
            self.assertEqual(rg.repo_folder(f"apache/{name}"), name)

    def test_unknown_or_duplicate_repo_is_refused(self):
        with self.assertRaises(SystemExit):
            rg.repo_folder("someone/else")
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "repos.json"
            f.write_text(json.dumps({"repos": [{"name": "a", "github": "x/y"}, {"name": "b", "github": "x/y"}]}),
                         encoding="utf-8")
            with self.assertRaises(SystemExit):
                rg.repo_folder("x/y", f)


class V1UnchangedTest(unittest.TestCase):
    def test_every_v1_case_maps_to_the_same_folder_as_before(self):
        self.assertEqual(len(V1_CASES), 29)
        for case_yaml in V1_CASES:
            github = rg.case_field(case_yaml.read_text(encoding="utf-8"), "repo")
            old = github.rsplit("/", 1)[-1]  # the V1 rule
            with self.subTest(case=case_yaml.parent.name):
                self.assertIn(old, {"airflow", "arrow", "spark"})
                self.assertEqual(rg.repo_folder(github), old)

    def test_recorded_v1_commands_are_reproduced(self):
        """The `command` in every committed V1 run.json equals what build_command now records."""
        checked = 0
        for case_yaml in V1_CASES:
            run_json = case_yaml.parent / "run" / "run.json"
            if not run_json.exists():
                continue
            recorded = json.loads(run_json.read_text(encoding="utf-8"))["command"]
            _, shown = rg.build_command(case_yaml.parent, fake_args())
            with self.subTest(case=case_yaml.parent.name):
                self.assertEqual(" ".join(shown), recorded)
            checked += 1
        self.assertEqual(checked, 29)

    def test_executed_argv_points_at_the_v1_clone(self):
        for case_yaml in V1_CASES:
            argv, _ = rg.build_command(case_yaml.parent, fake_args())
            repo_path = Path(argv[argv.index("--repo-path") + 1])
            with self.subTest(case=case_yaml.parent.name):
                self.assertEqual(repo_path.parent, (ROOT / "eval" / "repos").resolve())
                self.assertIn(repo_path.name, {"airflow", "arrow", "spark"})


class ChallengeCommandTest(unittest.TestCase):
    def test_challenge_cases_use_the_sandbox_clone(self):
        cases = sorted((ROOT / "eval" / "challenge").glob("CH-*/case.yaml"))
        self.assertEqual(len(cases), 13)
        for case_yaml in cases:
            _, shown = rg.build_command(case_yaml.parent, fake_args())
            with self.subTest(case=case_yaml.parent.name):
                self.assertEqual(shown[shown.index("--repo-path") + 1], "eval/repos/sandbox")


if __name__ == "__main__":
    unittest.main()
