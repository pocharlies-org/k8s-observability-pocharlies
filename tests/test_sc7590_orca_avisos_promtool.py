"""promtool test of the pocharlies-orca-avisos VMRule (SC-7590).

Runs the live group from manifests/orca-avisos-rules.yaml against
tests/promtool/orca-avisos.test.yaml (harness: tests/promtool_rules.py).
"""

import unittest

from promtool_rules import ROOT, run_promtool, vmrule_groups

CASES = ROOT / "tests" / "promtool" / "orca-avisos.test.yaml"
RULES_FILE = ROOT / "manifests" / "orca-avisos-rules.yaml"


class OrcaAvisosPromtoolTest(unittest.TestCase):
    def test_promtool_cases(self):
        run_promtool(self, vmrule_groups("pocharlies-orca-avisos", RULES_FILE),
                     "orca-avisos.rules.yaml", CASES)


if __name__ == "__main__":
    unittest.main()
