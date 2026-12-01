"""Tests for common.jira_issue on a non-Apache site (the SBX Jira Cloud sandbox): Basic auth from
CODEATLAS_JIRA_EMAIL / CODEATLAS_JIRA_TOKEN, and no Apache mail-archive fallback.

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import base64
import io
import os
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import common
import jira_archive

SBX = "https://example-sbx.atlassian.net"
APACHE = "https://issues.apache.org/jira"
CREDS = {"CODEATLAS_JIRA_EMAIL": "someone@example.com", "CODEATLAS_JIRA_TOKEN": "not-a-real-token"}


def http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("https://x", code, "denied", {}, io.BytesIO(b""))


class JiraAuthTests(unittest.TestCase):
    def setUp(self):
        common._JIRA_LOGIN_REQUIRED.clear()
        self.addCleanup(common._JIRA_LOGIN_REQUIRED.clear)

    def env(self, values):
        clean = {k: v for k, v in os.environ.items() if k not in CREDS}
        return mock.patch.dict(os.environ, {**clean, **values}, clear=True)

    def test_basic_auth_sent_when_both_vars_set(self):
        with self.env(CREDS), mock.patch.object(common, "_get", return_value=({"key": "SBX-1"}, {})) as get:
            issue = common.jira_issue(SBX, "SBX-1")
        headers = get.call_args[0][1]
        want = base64.b64encode(b"someone@example.com:not-a-real-token").decode("ascii")
        self.assertEqual(headers["Authorization"], f"Basic {want}")
        self.assertEqual(issue["source"], jira_archive.REST_SOURCE)
        self.assertIn("/rest/api/2/issue/SBX-1?expand=changelog", get.call_args[0][0])

    def test_no_auth_header_unless_both_vars_set(self):
        for values in ({}, {"CODEATLAS_JIRA_EMAIL": "someone@example.com"},
                       {"CODEATLAS_JIRA_TOKEN": "not-a-real-token"}):
            with self.subTest(values=list(values)), self.env(values), \
                    mock.patch.object(common, "_get", return_value=({"key": "SBX-1"}, {})) as get:
                common.jira_issue(SBX, "SBX-1")
                self.assertNotIn("Authorization", get.call_args[0][1])

    def test_non_apache_401_raises_without_archive_fallback(self):
        for code in (401, 403):
            with self.subTest(code=code), self.env({}), \
                    mock.patch.object(common, "_get", side_effect=http_error(code)), \
                    mock.patch.object(jira_archive, "archive_issue", side_effect=AssertionError("no archive")) as arc:
                with self.assertRaises(urllib.error.HTTPError):
                    common.jira_issue(SBX, "SBX-1")
                arc.assert_not_called()
                self.assertNotIn(SBX, common._JIRA_LOGIN_REQUIRED)

    def test_apache_401_still_falls_back_to_archive(self):
        with self.env({}), mock.patch.object(common, "_get", side_effect=http_error(401)), \
                mock.patch.object(jira_archive, "archive_issue", return_value={"key": "AIRFLOW-1"}) as arc:
            self.assertEqual(common.jira_issue(APACHE, "AIRFLOW-1"), {"key": "AIRFLOW-1"})
        arc.assert_called_once()
        self.assertIn(APACHE, common._JIRA_LOGIN_REQUIRED)

    def test_is_apache_jira(self):
        self.assertTrue(common.is_apache_jira(APACHE))
        self.assertFalse(common.is_apache_jira(SBX))


if __name__ == "__main__":
    unittest.main()
