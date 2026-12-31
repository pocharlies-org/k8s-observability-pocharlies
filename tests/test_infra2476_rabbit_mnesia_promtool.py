"""promtool test de RabbitmqMnesiaPartitionStuck (INFRA-2476).

Corre el grupo vivo del VMRule `pocharlies-rabbitmq` de manifests/rules.yaml contra
tests/promtool/rabbit-mnesia-partition.test.yaml (harness: tests/promtool_rules.py):
un hueco de up avg < 0.7 con db_nodes == running_db_nodes (3/3) NO enciende; con
running_db_nodes distinto SI enciende tras el for.
"""

import unittest

from promtool_rules import ROOT, run_promtool, vmrule_groups

CASES = ROOT / "tests" / "promtool" / "rabbit-mnesia-partition.test.yaml"


class RabbitMnesiaPartitionPromtoolTest(unittest.TestCase):
    def test_promtool_cases(self):
        run_promtool(self, vmrule_groups("pocharlies-rabbitmq"), "rabbit-mnesia.rules.yaml", CASES)


if __name__ == "__main__":
    unittest.main()
