"""promtool test of the affiliate-app.http group (SKIRM-899).

Runs the live group from manifests/rules.yaml against
tests/promtool/affiliate-http-5xx.test.yaml (harness: tests/promtool_rules.py).
A 5xx on /portal/referrals fires AffiliateApp5xxResponses labelled by route;
healthy 200 traffic (5xx counter at 0) does not.
"""

import unittest

from promtool_rules import ROOT, run_promtool, vmrule_groups

CASES = ROOT / "tests" / "promtool" / "affiliate-http-5xx.test.yaml"


class Skirm899Affiliate5xxPromtoolTest(unittest.TestCase):
    def test_promtool_cases(self):
        groups = [g for g in vmrule_groups("affiliate-app-reliability")
                  if g["name"] == "affiliate-app.http"]
        run_promtool(self, groups, "skirm-899-affiliate-5xx.rules.yaml", CASES)


if __name__ == "__main__":
    unittest.main()
