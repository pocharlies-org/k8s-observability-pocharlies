"""SparkCx7LinkDown (dgx-infra k8s/monitoring/spark-cx7/vmrule.yaml) abre UN incidente de su regla y de ninguna otra.

El alertname vive en otro repo: aquí queda fijado como clave de acople. Hermético: sin kubectl ni red.
"""

import unittest

import yaml

from keep_correlation import RULES, coverage, matches


class SparkCx7CorrelationTests(unittest.TestCase):
    def test_la_alerta_casa_solo_con_su_regla(self):
        rules = coverage.compose(yaml.safe_load(RULES.read_text()))
        self.assertEqual(matches(rules, "SparkCx7LinkDown"), ["spark-cx7-link-down"])
        self.assertEqual([r["incidentPrefix"] for r in rules].count("CX7"), 1)
        # ops-watch deriva la causa del nombre: sin números, la segunda caída reabre la misma Request
        name = next(r["incidentNameTemplate"] for r in rules if r["ruleName"] == "spark-cx7-link-down")
        self.assertFalse(any(c.isdigit() for c in name.replace("CX-7", "")))


if __name__ == "__main__":
    unittest.main()
