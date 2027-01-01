"""promtool test de la exclusión de preorder-supply-tick/weekly en
SynapseScheduledWorkflowStalled (INFRA-2522 / SC-9155, VMRule pocharlies-synapse-core).

Runs the rule extracted from manifests/rules.yaml against
tests/promtool/synapse-scheduled-preorder-exclusion.test.yaml
(harness: tests/promtool_rules.py).
"""

import unittest

from promtool_rules import ROOT, run_promtool, vmrule_groups

CASES = ROOT / "tests" / "promtool" / "synapse-scheduled-preorder-exclusion.test.yaml"
ALERTS = {"SynapseScheduledWorkflowStalled"}


class SynapseScheduledPreorderExclusionPromtoolTest(unittest.TestCase):
    def test_promtool_cases(self):
        rules = [r for g in vmrule_groups("pocharlies-synapse-core") for r in g["rules"] if r.get("alert") in ALERTS]
        self.assertEqual({r["alert"] for r in rules}, ALERTS)
        run_promtool(self, [{"name": "synapse-scheduled-preorder", "rules": rules}],
                     "synapse-scheduled-preorder.rules.yaml", CASES)


if __name__ == "__main__":
    unittest.main()
