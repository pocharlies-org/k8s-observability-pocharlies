"""promtool test of the four SynapseWorkflowFailed rules (keep-hub-health VMRule).

SC-7222: la rama no-crítica del engine exige fallo sin éxito reciente (un completado en
la ventana apaga la alerta); la rama crítica y la pata DLQ siguen disparando igual.
Runs those rules, extracted from manifests/rules.yaml, against
tests/promtool/synapse-workflow-failed.test.yaml (harness: tests/promtool_rules.py).
"""

import unittest

from promtool_rules import ROOT, run_promtool, vmrule_groups

CASES = ROOT / "tests" / "promtool" / "synapse-workflow-failed.test.yaml"


class SynapseWorkflowFailedPromtoolTest(unittest.TestCase):
    def test_promtool_cases(self):
        rules = [r for g in vmrule_groups("keep-hub-health") for r in g["rules"] if r.get("alert") == "SynapseWorkflowFailed"]
        self.assertEqual(len(rules), 4)
        run_promtool(self, [{"name": "synapse-workflow-failed", "rules": rules}], "synapse-workflow-failed.rules.yaml", CASES)


if __name__ == "__main__":
    unittest.main()
