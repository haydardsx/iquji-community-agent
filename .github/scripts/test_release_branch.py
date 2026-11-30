"""覆盖发布分支、维护改动和标签来源。"""
import copy
import os
import unittest
from unittest.mock import patch

import release_branch as policy


REPO = "example/project"
HEAD = "a" * 40
BASE = "b" * 40


def pull(source, target):
    return {"head": {"ref": source, "sha": HEAD, "repo": {"full_name": REPO}},
            "base": {"ref": target, "sha": BASE, "repo": {"full_name": REPO}}}


class ReleasePolicyTests(unittest.TestCase):
    def test_stable_branch_names(self):
        self.assertEqual(policy.release_version("release/0.2.0"), "0.2.0")
        for invalid in ("release/0.02.0", "release/v1.2.3", "release/1.2", "release/1.2.3-rc1", "main"):
            self.assertIsNone(policy.release_version(invalid))

    def test_version_and_same_repository(self):
        change = pull("release/1.2.3", "main")
        with patch.object(policy, "check_version") as check:
            policy.validate_pull(change, REPO)
            check.assert_called_once_with("1.2.3")
        change["head"]["repo"]["full_name"] = "example/fork"
        with self.assertRaises(ValueError):
            policy.validate_pull(change, REPO)

    def test_product_and_maintenance(self):
        change = pull("docs/versioning", "main")
        def entry(name, mode=b"100644"):
            return b":000000 " + mode + b" 0000000 1234567 A\0" + name + b"\0"
        for diff, allowed in ((entry(b"README.md"), True), (entry(b".github/workflows/ci.yml"), True),
                              (entry(b"docs/work.md")+entry(b"main.py"), False), (entry(b"README.md", b"120000"), False),
                              (entry(b"Cargo.toml"), False), (entry(b"package.json"), False)):
            with self.subTest(diff=diff), patch.object(policy.subprocess, "check_output", return_value=diff):
                if allowed:
                    policy.validate_pull(change, REPO)
                else:
                    with self.assertRaises(ValueError):
                        policy.validate_pull(change, REPO)

    def test_archived_branch_rejects_integrations(self):
        integration = pull("fix/panel", "release/1.2.3")
        with patch.object(policy, "api", return_value=[]):
            policy.validate_pull(integration, REPO)
        merged = dict(pull("release/1.2.3", "main"), merged_at="date")
        with patch.object(policy, "api", return_value=[merged]), self.assertRaises(ValueError):
            policy.validate_pull(integration, REPO)

    def test_tag_requires_actual_merge_and_original_branch_tip(self):
        merged = dict(pull("release/1.2.3", "main"), merged_at="date", merge_commit_sha=BASE)
        tip = {"object": {"type": "commit", "sha": HEAD}}
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO}):
            with patch.object(policy, "api", side_effect=[[merged], tip]):
                self.assertTrue(policy.merged_release(BASE, "1.2.3"))
            for field, value in (("merge_commit_sha", HEAD), ("merged_at", None)):
                with patch.object(policy, "api", return_value=[dict(merged, **{field: value})]):
                    self.assertFalse(policy.merged_release(BASE, "1.2.3"))
            for side, key, value in (("base", "ref", "trunk"), ("head", "ref", "release/0.1.0"),
                                      ("head", "repo", None), ("base", "repo", {"full_name": "example/fork"})):
                other = copy.deepcopy(merged)
                other[side][key] = value
                with patch.object(policy, "api", return_value=[other]):
                    self.assertFalse(policy.merged_release(BASE, "1.2.3"))
            with patch.object(policy, "api", side_effect=[[merged], {"object": {"type": "commit", "sha": BASE}}]):
                self.assertFalse(policy.merged_release(BASE, "1.2.3"))
