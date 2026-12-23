"""INFRA-1929: los valores de `token=` y `otp=` (URLs de `/ws` y `/pair` en traefik-lan) no llegan a Loki."""

from pathlib import Path
import re
import unittest

import yaml

VALUES = Path(__file__).resolve().parents[1] / "alloy" / "values.yaml"


def tachar(linea):
    """Lo que hace `stage.replace`: cambia cada grupo capturado, en todas las coincidencias."""
    config = yaml.safe_load(VALUES.read_text())["alloy"]["configMap"]["content"]
    proceso = re.search(r'loki\.process "sin_credenciales" \{(.*?)\n\}', config, re.S).group(1)
    etapa = re.search(r'stage\.replace \{\s*expression\s*=\s*`([^`]+)`\s*replace\s*=\s*"([^"]*)"', proceso)
    assert etapa, "falta el stage.replace que tacha token= y otp="
    expresion, nuevo = etapa.groups()
    return re.sub(expresion, lambda m: m.group(0)[: m.start(1) - m.start()] + nuevo, linea)


class TachadoDeCredenciales(unittest.TestCase):
    def test_los_valores_se_tachan_y_el_resto_de_la_linea_queda(self):
        casos = {
            '"GET /ws?token=Ab_1-2.c HTTP/2.0" 101': '"GET /ws?token=TACHADO HTTP/2.0" 101',
            '"GET /pair/status?otp=AB12:cd HTTP/2.0" 200': '"GET /pair/status?otp=TACHADO HTTP/2.0" 200',
            '{"RequestPath":"/ws?token=abc\\u0026x=1","s":101}': '{"RequestPath":"/ws?token=TACHADO\\u0026x=1","s":101}',
            '"/ws?TOKEN=abc%3D%3D&OTP=xyz" "-"': '"/ws?TOKEN=TACHADO&OTP=TACHADO" "-"',
            "/go?next=%2Fws%3Ftoken%3Dabc 302": "/go?next=%2Fws%3Ftoken%3DTACHADO 302",
        }
        for entrada, salida in casos.items():
            self.assertEqual(tachar(entrada), salida)


if __name__ == "__main__":
    unittest.main()
