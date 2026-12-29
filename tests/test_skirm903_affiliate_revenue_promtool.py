"""promtool test de las reglas de revenue de afiliados (SKIRM-903).

Ejecuta la VMRule `affiliate-revenue` de manifests/rules.yaml contra
tests/promtool/affiliate-revenue.test.yaml (harness: tests/promtool_rules.py).
"""

import unittest

from promtool_rules import ROOT, run_promtool, vmrule_groups

CASES = ROOT / "tests" / "promtool" / "affiliate-revenue.test.yaml"


class AffiliateRevenuePromtoolTest(unittest.TestCase):
    def test_promtool_cases(self):
        groups = vmrule_groups("affiliate-revenue")
        run_promtool(self, groups, "affiliate-revenue.rules.yaml", CASES)


if __name__ == "__main__":
    unittest.main()
