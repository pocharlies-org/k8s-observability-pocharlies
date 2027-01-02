"""INFRA-2526: solo Traefik y el frontend pueden decir quién es el usuario de Keep.

Estático siempre; con `nginx` en PATH (o NGINX_BIN) además arranca la config real
contra un backend falso y comprueba qué cabeceras llegan por cada puerto."""
import ipaddress
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NGINX = os.environ.get("NGINX_BIN") or shutil.which("nginx")
IDENTITY = ("x-auth-request-user", "x-auth-request-email", "x-auth-request-groups",
            "x-auth-request-preferred-username", "x-auth-request-access-token",
            "x-forwarded-user", "x-forwarded-email", "x-forwarded-groups")


def load(path):
    return yaml.safe_load((ROOT / path).read_text())


CONF = load("manifests/keep-identity-proxy.yaml")["data"]["nginx.conf"]


class Static(unittest.TestCase):
    def test_keep_only_listens_on_loopback(self):
        backend = load("keep/values.yaml")["backend"]
        self.assertIn("127.0.0.1:8079", backend["command"])
        self.assertNotIn("0.0.0.0:8080", backend["command"])
        self.assertEqual({e["name"]: e.get("value") for e in backend["env"]}["PORT"], "8079")
        sidecar = backend["extraInitContainers"][0]
        self.assertEqual(sidecar["restartPolicy"], "Always")

    def test_services_and_policy(self):
        sso = load("manifests/keep-backend-sso-service.yaml")["spec"]["ports"][0]
        self.assertEqual((sso["port"], sso["targetPort"]), (8080, 8081))
        open_rule, trusted = load("manifests/keep-backend-networkpolicy.yaml")["spec"]["ingress"]
        self.assertNotIn("from", open_rule)
        self.assertEqual([p["port"] for p in open_rule["ports"]], [8080])
        self.assertEqual([p["port"] for p in trusted["ports"]], [8081])
        dashboard = [f for f in trusted["from"]
                     if f.get("namespaceSelector", {}).get("matchLabels", {}).get("kubernetes.io/metadata.name") == "control-nexus"]
        self.assertEqual(len(dashboard), 1)
        self.assertEqual(dashboard[0]["podSelector"]["matchExpressions"][0]["values"],
                         ["dgx-dashboard-backend", "dgx-dashboard-productor"])

    def test_traefik_routes_and_frontend_use_trusted_service(self):
        for doc in yaml.safe_load_all((ROOT / "manifests/ingressroutes.yaml").read_text()):
            if doc and doc["kind"] == "IngressRoute":
                for route in doc["spec"]["routes"]:
                    self.assertNotIn("keep-backend", [s["name"] for s in route["services"]])
        env = {e["name"]: e.get("value") for e in load("keep/values.yaml")["frontend"]["env"]}
        self.assertEqual(env["API_URL"], "http://keep-backend-sso:8080")


def admitted(port, namespace, labels, ip):
    """Semántica de NetworkPolicy (ingress) sobre el manifiesto: ¿entra este pod al puerto?"""
    def selects(selector, have):
        ok = all(have.get(k) == v for k, v in selector.get("matchLabels", {}).items())
        for e in selector.get("matchExpressions", []):
            assert e["operator"] == "In", e
            ok = ok and have.get(e["key"]) in e["values"]
        return ok

    def peer(p):
        if "ipBlock" in p:
            return ipaddress.ip_address(ip) in ipaddress.ip_network(p["ipBlock"]["cidr"])
        if "namespaceSelector" in p:
            if not selects(p["namespaceSelector"], {"kubernetes.io/metadata.name": namespace}):
                return False
        elif namespace != "monitoring":
            return False
        return selects(p.get("podSelector", {}), labels)

    for rule in load("manifests/keep-backend-networkpolicy.yaml")["spec"]["ingress"]:
        if port in [x["port"] for x in rule["ports"]]:
            if "from" not in rule or any(peer(p) for p in rule["from"]):
                return True
    return False


class WhoReaches(unittest.TestCase):
    DASHBOARD = [("control-nexus", {"app": "dgx-dashboard-backend"}),
                 ("control-nexus", {"app": "dgx-dashboard-productor",
                                    "app.kubernetes.io/name": "dgx-dashboard-productor"})]
    OTHERS = [("default", {}),
              ("sre-pruebas", {"app": "cualquiera"}),
              ("default", {"app": "dgx-dashboard-backend"}),
              ("control-nexus", {"app": "dgx-dashboard-worker"}),
              ("control-nexus", {}),
              ("monitoring", {"app": "atlassian-mcp-probe"}),
              ("paseo", {"app.kubernetes.io/name": "orca-atlantic"})]

    def test_dashboard_pods_reach_trusted_port(self):
        for namespace, labels in self.DASHBOARD:
            self.assertTrue(admitted(8081, namespace, labels, "10.42.4.77"), labels)

    def test_any_other_pod_is_rejected_on_trusted_port_but_not_on_8080(self):
        for namespace, labels in self.OTHERS:
            self.assertFalse(admitted(8081, namespace, labels, "10.42.4.77"), (namespace, labels))
            self.assertTrue(admitted(8080, namespace, labels, "10.42.4.77"), (namespace, labels))


class Echo(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.dumps({k.lower(): v for k, v in self.headers.items()}).encode()
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@unittest.skipUnless(NGINX, "sin nginx")
class Behaviour(unittest.TestCase):
    def test_headers_per_port(self):
        back = ThreadingHTTPServer(("127.0.0.1", 0), Echo)
        threading.Thread(target=back.serve_forever, daemon=True).start()
        with tempfile.TemporaryDirectory() as tmp:
            conf = (CONF.replace("/tmp/", tmp + "/").replace("listen 8080", "listen 127.0.0.1:38080")
                    .replace("listen 8081", "listen 127.0.0.1:38081")
                    .replace("127.0.0.1:8079", "127.0.0.1:%d" % back.server_port))
            path = Path(tmp, "nginx.conf")
            path.write_text(conf)
            proc = subprocess.Popen([NGINX, "-c", str(path), "-p", tmp, "-g", "daemon off;"],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                sent = {h: "falso" for h in IDENTITY}
                sent.update({"X-API-KEY": "k", "Authorization": "Basic eDp5",
                             "X_Auth_Request_Email": "falso"})
                got = {}
                for port in (38080, 38081):
                    for _ in range(50):
                        try:
                            req = urllib.request.Request("http://127.0.0.1:%d/alerts/event" % port,
                                                         data=b"{}", headers=sent, method="POST")
                            got[port] = json.load(urllib.request.urlopen(req, timeout=2))
                            break
                        except OSError:
                            time.sleep(0.1)
                for header in IDENTITY:
                    self.assertNotIn(header, got[38080])
                    self.assertEqual(got[38081][header], "falso")
                self.assertNotIn("x_auth_request_email", got[38080])
                self.assertEqual(got[38080]["x-api-key"], "k")
                self.assertEqual(got[38080]["authorization"], "Basic eDp5")
            finally:
                proc.terminate()
                proc.wait(timeout=10)
                back.shutdown()


if __name__ == "__main__":
    unittest.main()
