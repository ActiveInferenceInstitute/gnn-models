"""Validate core reader selection without requiring an upstream checkout."""

import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import study

PIN = "ea5132424026d2d3659acff06abbc2eba990fb67"
SUCCESSOR = "f3645690ecc6defaabfa243ea64ecc8d9e16ac05"
TREE = "57daa7e93fc4fd6cee44d95a341434c5ae4c0a63"


class StudyCoreTests(unittest.TestCase):
    @staticmethod
    def git_for(head, tree=TREE, status=b""):
        def git(*args):
            if args == ("rev-parse", "HEAD"):
                return (head + "\n").encode()
            if args == ("rev-parse", "HEAD^{tree}"):
                return (tree + "\n").encode()
            if args == ("status", "--porcelain", "--", "src/gnn"):
                return status
            raise AssertionError(args)

        return git

    def test_core_accepts_pinned_and_tree_identical_successor(self):
        catalog = SimpleNamespace(manifest={"revision": PIN})
        self.assertEqual(study.core_revision(catalog, self.git_for(PIN)), PIN)
        self.assertEqual(study.core_revision(catalog, self.git_for(SUCCESSOR)), SUCCESSOR)

    def test_core_rejects_wrong_tree_and_dirty_src(self):
        catalog = SimpleNamespace(manifest={"revision": PIN})
        with self.assertRaisesRegex(ValueError, "tree-identical"):
            study.core_revision(catalog, self.git_for("deadbeef", tree="other"))
        with self.assertRaisesRegex(ValueError, "clean"):
            study.core_revision(catalog, self.git_for(SUCCESSOR, status=b"?? src/gnn/x.py\n"))

    def test_upstream_checks_membership_before_git_show(self):
        catalog = SimpleNamespace(
            manifest={"revision": PIN},
            entries={"missing": {"upstream_path": "input/gnn_files/missing.md"}},
        )
        calls = []

        def check_output(args, *rest, **kwargs):
            calls.append(tuple(args))
            if args[-1] == "HEAD":
                return (PIN + "\n").encode()
            if "status" in args:
                return b""
            if "ls-tree" in args:
                return b"input/gnn_files/other.md\n"
            raise AssertionError(args)

        with patch.object(study.subprocess, "check_output", side_effect=check_output):
            with self.assertRaisesRegex(ValueError, "missing.md"):
                study.upstream(catalog, Path("/unused"), "/unused/python")
        self.assertFalse(any("show" in call for call in calls))


if __name__ == "__main__":
    unittest.main()
