import re
from pathlib import Path
import unittest


class BranchCleanupWorkflowTest(unittest.TestCase):
    def test_cleanup_is_bound_to_the_agent_ci_workflow(self):
        workflow = Path(__file__).parents[1] / "workflows" / "branch-cleanup.yml"
        source = workflow.read_text(encoding="utf-8")

        self.assertIn("workflows: [Community Agent CI]", source)
        workflow_id = re.search(r"workflow_run\.workflow_id == (\d+)\b", source)
        self.assertIsNotNone(workflow_id)
        self.assertEqual(workflow_id.group(1), "425025794")
        self.assertIn("github.repository == 'haydardsx/iquji-community-agent'", source)
        self.assertNotIn("Community Web CI", source)


if __name__ == "__main__":
    unittest.main()
