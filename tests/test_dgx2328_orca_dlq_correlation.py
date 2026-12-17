"""DGX-2328: la DLQ del adaptador de Orca es flujo de datos (synapse-pipeline), no plano de control.

Por su prefijo `Synapse` caía en `synapse-control-plane` y el mismo atasco salía dos veces en Keep: SYNC
«Plano de control de Synapse degradado» y SYNP «RabbitmqDlqGrowth dlq.adapter.orca.wake» (17-12).
"""

import unittest

import yaml

from keep_correlation import RULES, coverage, matches


class OrcaDlqCorrelationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = coverage.compose(yaml.safe_load(RULES.read_text()))

    def test_the_orca_dlq_opens_only_its_pipeline_incident(self):
        self.assertEqual(matches(self.rules, "SynapseAdapterOrcaDlq"), ["synapse-pipeline"])

    def test_a_control_plane_alert_still_goes_to_the_control_plane(self):
        self.assertEqual(matches(self.rules, "SynapseDown"), ["synapse-control-plane"])


if __name__ == "__main__":
    unittest.main()
