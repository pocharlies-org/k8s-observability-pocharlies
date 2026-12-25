"""INFRA-2008: la oferta de Orca dibujada como QR o codificada (`orca%3A%2F%2Fpair`) tampoco llega a Loki."""

from pathlib import Path
import re
import unittest

import yaml

VALUES = Path(__file__).resolve().parents[1] / "alloy" / "values.yaml"


def llega(namespace, linea):
    """Lo que hacen los dos descartes de `sin_credenciales` con una línea de un pod."""
    config = yaml.safe_load(VALUES.read_text())["alloy"]["configMap"]["content"]
    proceso = re.search(r'loki\.process "sin_credenciales" \{(.*?)\n\}', config, re.S).group(1)
    for expresion in re.findall(r'stage\.drop \{\s*expression\s*=\s*"([^"]+)"', proceso):
        if re.search(expresion, linea):
            return False
    selectores = re.findall(r'stage\.match \{\s*selector\s*=\s*`\{namespace=~"([^"]+)"\} \|~ "([^"]+)"`\s*action\s*=\s*"drop"', proceso)
    return not any(re.fullmatch(ns, namespace) and re.search(expresion, linea) for ns, expresion in selectores)


# Líneas inventadas: ninguna es una oferta real.
QR = "  █▀▀▀▀▀█ ▄▀ █▀▀▀▀▀█  "
CODIFICADA = "http://ejemplo.invalid/#pairing=orca%3A%2F%2Fpair%3Fcode%3Dinventado"


class OfertaDibujadaOCodificada(unittest.TestCase):
    def test_no_llega_desde_paseo_ni_orca(self):
        for namespace in ("paseo", "orca"):
            for linea in (QR, "▄▄▄▄", CODIFICADA, CODIFICADA.replace("%3A%2F%2F", "%3a%2f%2f")):
                self.assertFalse(llega(namespace, linea), (namespace, linea))

    def test_las_demas_lineas_siguen_llegando(self):
        for namespace in ("paseo", "orca"):
            for linea in ("daemon listo", "progreso ███ 30 %", "GET /pair 200"):
                self.assertTrue(llega(namespace, linea), (namespace, linea))
        for linea in (QR, CODIFICADA):
            self.assertTrue(llega("monitoring", linea), linea)

    def test_el_enlace_en_claro_se_descarta_en_todos(self):
        for namespace in ("paseo", "orca", "monitoring"):
            self.assertFalse(llega(namespace, "Pairing URL: orca://pair?code=inventado"), namespace)


if __name__ == "__main__":
    unittest.main()
