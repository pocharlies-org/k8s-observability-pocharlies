"""VeleroBackupStale (INFRA-1940): the promtool cases and its Keep correlation rule.

The alert name is read from the live VMRule. Keep only notifies incidents, so the alert needs
one rule, and only one: Keep has no priority between rules. Hermetic: no kubectl, no network.
"""

import unittest

import yaml

from keep_correlation import RULES, coverage, matches, vmrule_alerts
from promtool_rules import ROOT, run_promtool, vmrule_groups

MANIFEST = ROOT / "manifests" / "velero-rules.yaml"
VMRULE = "pocharlies-velero"
RULE = "velero-backup-stale"


class VeleroPromtoolTest(unittest.TestCase):
    def test_promtool_cases(self):
        run_promtool(self, vmrule_groups(VMRULE, MANIFEST), "velero.rules.yaml",
                     ROOT / "tests" / "promtool" / "velero.test.yaml")


class VeleroCorrelationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = coverage.compose(yaml.safe_load(RULES.read_text()))
        cls.rule = next(r for r in cls.rules if r["ruleName"] == RULE)

    def test_the_alert_opens_one_incident(self):
        alerts = vmrule_alerts(MANIFEST, VMRULE)
        self.assertTrue(alerts)
        for name, labels in alerts.items():
            self.assertEqual(matches(self.rules, name, labels["severity"]), [RULE], name)

    def test_one_incident_per_schedule_with_a_stable_name(self):
        # ops-watch derives keep-causa from the incident name: it carries the schedule, no numbers.
        self.assertEqual(self.rule["groupingCriteria"], ["schedule"])
        self.assertIn("{{ schedule }}", self.rule["incidentNameTemplate"])
        self.assertFalse(any(ch.isdigit() for ch in self.rule["incidentNameTemplate"]))
        self.assertEqual((self.rule["createOn"], self.rule["resolveOn"]), ("any", "all_resolved"))
        prefixes = [r["incidentPrefix"] for r in self.rules]
        self.assertEqual(prefixes.count(self.rule["incidentPrefix"]), 1)


if __name__ == "__main__":
    unittest.main()
