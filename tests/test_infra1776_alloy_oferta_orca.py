"""INFRA-1776: la oferta de emparejamiento de Orca (`orca://pair?code=…`) es una credencial y no llega a Loki."""

from pathlib import Path
import re
import unittest

import yaml

VALUES = Path(__file__).resolve().parents[1] / "alloy" / "values.yaml"


class OfertaDeOrca(unittest.TestCase):
    def test_los_logs_de_los_pods_pasan_por_el_descarte(self):
        config = yaml.safe_load(VALUES.read_text())["alloy"]["configMap"]["content"]
        origen = re.search(r'loki\.source\.kubernetes "pods" \{(.*?)\n\}', config, re.S).group(1)
        self.assertIn("forward_to = [loki.process.sin_credenciales.receiver]", origen)
        proceso = re.search(r'loki\.process "sin_credenciales" \{(.*?)\n\}', config, re.S).group(1)
        self.assertRegex("Pairing URL: orca://pair?code=abc", re.search(r'expression\s*=\s*"([^"]+)"', proceso).group(1))


if __name__ == "__main__":
    unittest.main()
