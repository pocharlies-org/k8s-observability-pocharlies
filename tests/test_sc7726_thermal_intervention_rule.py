"""SC-7726: la regla de intervención térmica vive en el texto del aviso.

El GB10 hard-halta entre 95 y 97 °C (acpitz) y el halt tumba los DaemonSets del
gpu-operator; `workload-degraded` dispara entonces y tapa el fallo del nodo
(SC-5385). La entrega de SC-7726 no es una alerta nueva: es la regla de
intervención escrita en el `groupDescription` de la regla EXISTENTE — el texto
que lee quien recibe el incidente. Este test la fija: si el texto pierde los
umbrales (93/95 °C), la condición de carga o la prohibición del cap (decisión
de Dani, SC-5385), el aviso vuelve a ser el de antes y el test falla.

Hermetic: sin kubectl ni red (mismo patrón que test_infra405_correlation_rules).
"""

from pathlib import Path
import importlib.util
import unittest

import yaml

REPO = Path(__file__).resolve().parents[1]
RULES = REPO / "keep" / "rules" / "correlation-rules.yaml"

_spec = importlib.util.spec_from_file_location(
    "verify_notification_coverage", REPO / "scripts" / "verify-notification-coverage.py"
)
coverage = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(coverage)

# Fragmentos literales de la regla de intervención (número + condición).
REQUIRED = [
    "95 y 97 °C",            # banda de halt medida (SC-5385/INFRA-1322)
    "ESPERADO",              # reclasificación: el nodo, no el workload
    "spark-thermal-halt",    # la causa con la que se correlaciona
    "93 °C",                 # umbral del aviso previo (Gx10ThermalHaltImminent)
    "no meter",              # condición de carga en 93
    "95 °C",                 # umbral de intervención
    "leases exclusivos",     # qué se para
    "dgxN-gpu-clock-cap",    # qué se comprueba, no qué se cambia
    "decisión de Dani",      # invariante SC-5385
]


class ThermalInterventionRuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = yaml.safe_load(RULES.read_text())
        cls.rules = {r["ruleName"]: r for r in coverage.compose(spec)}

    def test_workload_degraded_exists_unchanged(self):
        rule = self.rules.get("workload-degraded")
        self.assertIsNotNone(rule, "falta la regla workload-degraded")
        # El CEL y la clave de causa no se tocan (SC-5386): sólo el texto.
        self.assertEqual(rule["incidentPrefix"], "WORK")
        self.assertEqual(rule["groupingCriteria"], ["namespace", "workload"])

    def test_intervention_rule_in_alert_text(self):
        desc = self.rules["workload-degraded"]["groupDescription"]
        for frag in REQUIRED:
            self.assertIn(frag, desc, f"la regla de intervención perdió «{frag}»")


if __name__ == "__main__":
    unittest.main()
