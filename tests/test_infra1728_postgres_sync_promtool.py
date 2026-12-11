"""promtool test of the SynchronousReplicationDegraded VMRule (INFRA-1728).

Runs the live pocharlies.postgres-sync group from manifests/rules.yaml against
tests/promtool/postgres-sync.test.yaml (harness: tests/promtool_rules.py).
"""

import unittest

from promtool_rules import ROOT, run_promtool, vmrule_groups

CASES = ROOT / "tests" / "promtool" / "postgres-sync.test.yaml"


class PostgresSyncPromtoolTest(unittest.TestCase):
    def test_promtool_cases(self):
        run_promtool(self, vmrule_groups("postgres-sync-replication"),
                     "postgres-sync.rules.yaml", CASES)


if __name__ == "__main__":
    unittest.main()
