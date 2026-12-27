"""INFRA-2070: cada indicador casa con una sola regla de correlación y las ajenas no cambian. Hermético."""

import unittest

import yaml

from keep_correlation import RULES, coverage, matches
from promtool_rules import ROOT, run_promtool, vmrule_groups


class SreKpiCorrelationTests(unittest.TestCase):
    def test_cada_indicador_casa_solo_con_su_regla(self):
        rules = coverage.compose(yaml.safe_load(RULES.read_text()))
        esperado = {
            ("NodeCPUHighUsage", "warning"): "kpi-nodo",
            ("NodeMemoryHighUtilization", "warning"): "kpi-nodo",
            ("NodeRootDiskLowOrFilling", "critical"): "kpi-nodo",
            ("NodeDiskNearEviction", "critical"): "kpi-nodo",
            ("SliServiceDown", "warning"): "kpi-servicio",
            ("BuildkitAmd64CacheOverLimit", "warning"): "kpi-buildkit",
            ("CIRunnerNoJobsStarted", "warning"): "ci-queue-degraded",
            ("NodeMemoryMajorPagesFaults", "warning"): "node-degraded",
        }
        for (name, severity), rule in esperado.items():
            self.assertEqual(matches(rules, name, severity), [rule], name)

    def test_promtool_ci_viva_y_servicio_caido(self):
        groups = (vmrule_groups("pocharlies-arc-ci", ROOT / "manifests" / "arc-rules.yaml")
                  + vmrule_groups("pocharlies-sli-services", ROOT / "manifests" / "sli-services.yaml"))
        run_promtool(self, groups, "sre-kpi.generated.yaml", ROOT / "tests" / "promtool" / "sre-kpi.test.yaml")


if __name__ == "__main__":
    unittest.main()
