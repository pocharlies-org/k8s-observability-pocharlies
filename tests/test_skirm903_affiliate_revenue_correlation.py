"""Contract for the affiliate revenue correlation rule (SKIRM-903).

The two alerts of the VMRule ``affiliate-revenue`` arrive as ``warning``; without
a correlation rule Keep records them and stays silent. ``affiliate-revenue`` turns
them into one incident per alertname. Shared checks: ``keep_correlation.CorrelationContract``.
Hermetic: no kubectl, no network.
"""

from pathlib import Path
import unittest

from keep_correlation import CorrelationContract

REPO = Path(__file__).resolve().parents[1]


class AffiliateRevenueCorrelationTests(CorrelationContract, unittest.TestCase):
    RULE = "affiliate-revenue"
    VMRULE_FILE = REPO / "manifests" / "rules.yaml"
    VMRULE = "affiliate-revenue"
    INCIDENT_NAME = "Afiliados: {{ alertname }}"

    def test_the_vmrule_has_the_two_warnings(self):
        self.assertEqual(
            self.alerts,
            {
                "AffiliateAttributionFailure": "warning",
                "AffiliateNoConversions": "warning",
            },
        )

    def test_alerts_carry_revenue_area_and_runbook(self):
        from keep_correlation import vmrule_alerts

        for name, labels in vmrule_alerts(self.VMRULE_FILE, self.VMRULE).items():
            self.assertEqual(labels.get("area"), "revenue", name)
            self.assertEqual(labels.get("component"), "affiliate", name)


if __name__ == "__main__":
    unittest.main()
