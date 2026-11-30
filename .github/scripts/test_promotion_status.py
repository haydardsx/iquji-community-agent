import unittest
from promotion_status import BOT, approved, expected


class PromotionStatusTest(unittest.TestCase):
    def test_retargeted_stale_and_untrusted_statuses_fail(self):
        repo = "example/project"
        target = {"ref": "release/1.0.0", "sha": "1" * 40, "repo": {"full_name": repo}}
        source = {"ref": "fix/fixture", "sha": "2" * 40, "repo": {"full_name": repo}}
        pull = {"base": target, "head": source}
        context, proof = expected(repo, pull)
        success = {"creator": {"type": "Bot", "id": BOT}, "context": context, "state": "success", "description": proof}
        self.assertTrue(approved([success], context, proof))
        self.assertFalse(approved([dict(success, creator={"type": "User", "id": 1})], context, proof))
        self.assertFalse(approved([dict(success, state="failure"), success], context, proof))
        for change in ({"ref": "release/2.0.0"}, {"sha": "3" * 40}, {"ref": "main"}):
            other = expected(repo, dict(pull, base=dict(target, **change)))
            self.assertFalse(approved([success], *other))
