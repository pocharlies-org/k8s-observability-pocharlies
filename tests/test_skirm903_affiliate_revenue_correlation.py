"""SKIRM-903 — contrato de la regla de correlación `affiliate-revenue`.

Las dos alertas de revenue de afiliados (VMRule `affiliate-revenue` en
manifests/rules.yaml) son warning: sin regla propia Keep las guarda y no avisa.
Los alias importados aquí son los de `keep_correlation`, el contrato común.
"""

import unittest
from pathlib import Path

from keep_correlation import CorrelationContract, vmrule_alerts

MANIFESTS_DIR = Path(__file__).resolve().parent.parent / "manifests"


class AffiliateRevenueCorrelationTests(CorrelationContract, unittest.TestCase):
    RULE = "affiliate-revenue"
    VMRULE_FILE = MANIFESTS_DIR / "rules.yaml"
    VMRULE = "affiliate-revenue"
    INCIDENT_NAME = "Afiliados: {{ alertname }}"

    def test_vmrule_has_two_warnings(self):
        self.assertEqual(
            self.alerts,
            {"AffiliateAttributionFailure": "warning", "AffiliateNoConversions": "warning"},
        )

    def test_labels_and_runbook(self):
        labels = vmrule_alerts(self.VMRULE_FILE, self.VMRULE)
        for name, rule_labels in labels.items():
            self.assertEqual(rule_labels.get("area"), "revenue", name)
            self.assertEqual(rule_labels.get("component"), "affiliate", name)


if __name__ == "__main__":
    unittest.main()
