"""INFRA-2476: exporter de db_nodes vs running_db_nodes de Mnesia (management API).

Hermetico: un HTTPServer local hace de management API (/api/nodes) y comprueba
Basic auth + disable_stats. Verifica que el script del ConfigMap:
  - publica rabbitmq_mnesia_db_nodes y rabbitmq_mnesia_running_db_nodes por broker;
  - si un broker no responde NO emite sus gauges (solo probe_success=0), que es lo
    que evita que un hueco de scrape encienda RabbitmqMnesiaPartitionStuck;
  - y que la anotacion checksum/script del Deployment coincide con el sha256 real
    del script (sin ella editar el ConfigMap no reinicia el pod).
"""

import base64
import hashlib
import importlib.util
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifests" / "rabbitmq-mnesia-exporter.yaml"


def manifest_docs():
    return [d for d in yaml.safe_load_all(MANIFEST.read_text()) if d]


def load_exporter(env):
    cm = next(d for d in manifest_docs() if d.get("kind") == "ConfigMap")
    saved = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    spec = importlib.util.spec_from_loader("rmq_exp", loader=None)
    mod = importlib.util.module_from_spec(spec)
    try:
        exec(compile(cm["data"]["exporter.py"], "exporter.py", "exec"), mod.__dict__)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return mod


class FakeMgmt(BaseHTTPRequestHandler):
    nodes = []
    auth_seen = None
    query_seen = None
    fail = False

    def do_GET(self):
        FakeMgmt.auth_seen = self.headers.get("Authorization")
        FakeMgmt.query_seen = self.path
        if FakeMgmt.fail:
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b"unavailable")
            return
        body = json.dumps(FakeMgmt.nodes).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


def node(name, running):
    return {"name": name, "type": "disc", "running": running}


class RabbitMnesiaExporterTest(unittest.TestCase):
    def test_checksum_annotation_matches_script(self):
        cm = next(d for d in manifest_docs() if d.get("kind") == "ConfigMap")
        dep = next(d for d in manifest_docs() if d.get("kind") == "Deployment")
        script = cm["data"]["exporter.py"]
        expected = "sha256:" + hashlib.sha256(script.encode()).hexdigest()
        self.assertEqual(dep["spec"]["template"]["metadata"]["annotations"]["checksum/script"], expected)

    def test_renders_db_and_running_per_broker(self):
        FakeMgmt.nodes = [node("rabbit@shared-rabbitmq-0", True),
                          node("rabbit@shared-rabbitmq-1", True),
                          node("rabbit@shared-rabbitmq-2", False)]
        FakeMgmt.fail = False
        srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeMgmt)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            mod = load_exporter({
                "RABBITMQ_BROKERS": "127.0.0.1",
                "RABBITMQ_MGMT_HOST_SUFFIX": "",
                "RABBITMQ_MGMT_PORT": str(srv.server_address[1]),
                "RABBITMQ_USER": "u",
                "RABBITMQ_PASSWORD": "p",
            })
            mod.poll_once()
            out = mod.render()
        finally:
            srv.shutdown()
            srv.server_close()
        expected_auth = "Basic " + base64.b64encode(b"u:p").decode()
        self.assertEqual(FakeMgmt.auth_seen, expected_auth)
        self.assertIn("disable_stats=true", FakeMgmt.query_seen)
        self.assertIn('rabbitmq_mnesia_db_nodes{broker="127.0.0.1"} 3', out)
        self.assertIn('rabbitmq_mnesia_running_db_nodes{broker="127.0.0.1"} 2', out)
        self.assertIn('rabbitmq_mnesia_probe_success{broker="127.0.0.1"} 1', out)

    def test_broker_error_emits_no_gauges(self):
        FakeMgmt.fail = True
        srv = ThreadingHTTPServer(("127.0.0.1", 0), FakeMgmt)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            mod = load_exporter({
                "RABBITMQ_BROKERS": "127.0.0.1",
                "RABBITMQ_MGMT_HOST_SUFFIX": "",
                "RABBITMQ_MGMT_PORT": str(srv.server_address[1]),
                "RABBITMQ_USER": "u",
                "RABBITMQ_PASSWORD": "p",
            })
            mod.poll_once()
            out = mod.render()
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertNotIn("rabbitmq_mnesia_db_nodes{", out)
        self.assertNotIn("rabbitmq_mnesia_running_db_nodes{", out)
        self.assertIn('rabbitmq_mnesia_probe_success{broker="127.0.0.1"} 0', out)

    def test_manifest_uses_existing_broker_secret(self):
        dep = next(d for d in manifest_docs() if d.get("kind") == "Deployment")
        self.assertEqual(dep["metadata"]["namespace"], "databases")
        env = {e["name"]: e for e in dep["spec"]["template"]["spec"]["containers"][0]["env"]}
        for name, key in (("RABBITMQ_USER", "RABBITMQ_DEFAULT_USER"),
                          ("RABBITMQ_PASSWORD", "RABBITMQ_DEFAULT_PASS")):
            ref = env[name]["valueFrom"]["secretKeyRef"]
            self.assertEqual(ref["name"], "rabbitmq-secrets")
            self.assertEqual(ref["key"], key)


if __name__ == "__main__":
    unittest.main()
