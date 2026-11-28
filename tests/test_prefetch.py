"""prefetch_cases.py (Silver Labelling Plan, section 6): parsing only, no network.

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import prefetch_cases as pc


class PrefetchParsingTests(unittest.TestCase):
    def test_root_prefix(self):
        self.assertEqual(pc.root_prefix("/"), "")
        self.assertEqual(pc.root_prefix(""), "")
        self.assertEqual(pc.root_prefix("python/"), "python/")
        self.assertEqual(pc.root_prefix("python/pyspark"), "python/pyspark/")
        self.assertEqual(pc.root_prefix("python\\pyspark\\\r".strip()), "python/pyspark/")

    def test_python_blobs_keeps_py_under_the_root_only(self):
        entries = [b"100644 blob aaa\tpython/pyarrow/a.py", b"100644 blob bbb\tpython/pyarrow/b.pyx",
                   b"100644 blob ccc\tcpp/x.py", b"040000 tree ddd\tpython/sub", b"100644 blob eee\tpython/c.py"]
        out = b"\x00".join(entries) + b"\x00"
        self.assertEqual(pc.python_blobs(out, "python/"), ["aaa", "eee"])
        self.assertEqual(pc.python_blobs(out, ""), ["aaa", "ccc", "eee"])

    def test_read_case_ignores_comments_and_crlf(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "case.yaml").write_bytes(b"repo: apache/arrow\r\nhead_at_merge: abc123     # 2nd parent\r\n"
                                          b"analysis_root: python/\r\n")
            self.assertEqual(pc.read_case(d), {"repo": "arrow", "head": "abc123", "root": "python/"})


if __name__ == "__main__":
    unittest.main()
