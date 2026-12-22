"""SparkCx7LinkDown (dgx-infra k8s/monitoring/spark-cx7/vmrule.yaml) abre UN incidente de su regla y de ninguna otra.

El alertname vive en otro repo: aquí queda fijado como clave de acople. Hermético: sin kubectl ni red.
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


class SparkCx7CorrelationTests(unittest.TestCase):
    def test_la_alerta_casa_solo_con_su_regla(self):
        rules = coverage.compose(yaml.safe_load((REPO / "keep/rules/correlation-rules.yaml").read_text()))
        hit = [r for r in rules if coverage.cel_matches(r["celQuery"], "SparkCx7LinkDown", "warning")]
        self.assertEqual([r["ruleName"] for r in hit], ["spark-cx7-link-down"])
        self.assertEqual([r["incidentPrefix"] for r in rules].count("CX7"), 1)
        # ops-watch deriva la causa del nombre: sin números, la segunda caída reabre la misma Request
        self.assertFalse(any(c.isdigit() for c in hit[0]["incidentNameTemplate"].replace("CX-7", "")))


if __name__ == "__main__":
    unittest.main()
