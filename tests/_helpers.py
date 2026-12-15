"""Cargador comun de las reglas de correlacion para los tests.

Una sola copia del arranque de `scripts/verify-notification-coverage.py` (el
motor de compose/cel_matches) y de la lectura de
`keep/rules/correlation-rules.yaml`: test_infra405_correlation_rules y
test_sc7726_thermal_intervention_rule lo importan (el detector
`duplicados / duplicados` contaba como nueva la segunda copia).
"""

from pathlib import Path
import importlib.util

import yaml

REPO = Path(__file__).resolve().parents[1]
RULES = REPO / "keep" / "rules" / "correlation-rules.yaml"

_spec = importlib.util.spec_from_file_location(
    "verify_notification_coverage", REPO / "scripts" / "verify-notification-coverage.py"
)
coverage = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(coverage)


def load():
    spec = yaml.safe_load(RULES.read_text())
    return spec, {r["ruleName"]: r for r in coverage.compose(spec)}
