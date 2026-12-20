"""Contract for the node-down correlation rule (INFRA-1760).

El aviso de un nodo caído tiene que llegar a la mesa sre con el nombre del nodo.
Las tres alertas de disponibilidad (KubeNodeNotReady, KubeNodeUnreachable,
KubeletInstanceUnreachable) traen `node`, así que `node-down` las agrupa por
[node] y su incidentNameTemplate lo lleva: ops-watch deriva el título de la
Request del nombre del incidente, y `jira_rest.py buscar <nodo>` la encuentra.

`node-degraded` conserva el resto de la familia Node*/KubeNode* (sin agrupar por
nodo: las Node* de node-exporter no traen `node`). Los dos templates contienen
«Nodos degradados» porque ops-watch prefiltra los incidentes de nodo
acknowledged con `name.contains("Nodos degradados")`.

Hermetic: no kubectl, no network.
"""

from pathlib import Path
import importlib.util
import unittest

import yaml

REPO = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location(
    "verify_coverage", REPO / "scripts" / "verify-notification-coverage.py")
coverage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coverage)

NODE_DOWN_ALERTS = ("KubeNodeNotReady", "KubeNodeUnreachable", "KubeletInstanceUnreachable")
NODE_DEGRADED_ALERTS = ("NodeDiskPressure", "KubeNodePressure")


class NodeDownCorrelationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rules = yaml.safe_load((REPO / "keep" / "rules" / "correlation-rules.yaml").read_text())
        cls.rules = coverage.compose(rules)
        cls.by_name = {r["ruleName"]: r for r in cls.rules}

    def test_availability_alerts_match_only_node_down(self):
        for alert in NODE_DOWN_ALERTS:
            hits = [r["ruleName"] for r in self.rules if coverage.cel_matches(r["celQuery"], alert, "warning")]
            self.assertEqual(hits, ["node-down"], alert)

    def test_node_degraded_keeps_the_rest_of_the_family(self):
        for alert in NODE_DEGRADED_ALERTS:
            hits = [r["ruleName"] for r in self.rules if coverage.cel_matches(r["celQuery"], alert, "warning")]
            self.assertEqual(hits, ["node-degraded"], alert)

    def test_grouped_by_node_and_the_name_carries_it(self):
        rule = self.by_name["node-down"]
        self.assertEqual(rule["groupingCriteria"], ["node"])
        self.assertIn("{{ node }}", rule["incidentNameTemplate"])
        # ops-watch busca los incidentes de nodo acknowledged por este texto.
        self.assertIn("Nodos degradados", rule["incidentNameTemplate"])
        self.assertEqual([r["incidentPrefix"] for r in self.rules].count(rule["incidentPrefix"]), 1)

    def test_two_nodes_get_distinct_request_titles(self):
        template = self.by_name["node-down"]["incidentNameTemplate"]
        a = template.replace("{{ node }}", "garagepi-almacen")
        b = template.replace("{{ node }}", "ks5-cp-1")
        self.assertNotEqual(a, b)
        self.assertIn("garagepi-almacen", a)

    def test_not_double_caught_by_safety_net(self):
        net = self.by_name["critical-safety-net"]["celQuery"]
        for alert in NODE_DOWN_ALERTS:
            self.assertFalse(coverage.cel_matches(net, alert, "warning"), alert)

    def test_same_matrix_with_celpy_when_installed(self):
        try:
            import celpy
        except ImportError:
            self.skipTest("celpy not installed")
        env = celpy.Environment()
        for alert in NODE_DOWN_ALERTS + NODE_DEGRADED_ALERTS:
            act = {"name": celpy.celtypes.StringType(alert),
                   "severity": celpy.celtypes.StringType("warning"),
                   "labels": celpy.json_to_cel({}), "annotations": celpy.json_to_cel({}),
                   "source": celpy.json_to_cel(["prometheus"])}
            hit = [r["ruleName"] for r in self.rules
                   if bool(env.program(env.compile(r["celQuery"])).evaluate(act))]
            expected = ["node-down"] if alert in NODE_DOWN_ALERTS else ["node-degraded"]
            self.assertEqual(hit, expected, alert)


if __name__ == "__main__":
    unittest.main()
