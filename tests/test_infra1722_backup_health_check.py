"""backup-health-check reads the age of the last restic copy of each host from OVH (INFRA-1722).

Runs the real check.sh from manifests/backup-health-check.yaml with a stub aws on PATH: recent,
old, empty (`None`) and failed listings.
"""

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "manifests" / "backup-health-check.yaml"

AWS = """#!/bin/sh
case "$*" in
  *"--prefix ubuntu/snapshots/"*) out=$UBUNTU;;
  *"--prefix nvidia-dgx/snapshots/"*) out=$DGX;;
  *"--prefix gx10-ec3d/snapshots/"*) out=$GX10;;
  *"--prefix sauvage/snapshots/"*) out=$SAUVAGE;;
  *) exit 2;;
esac
[ "$out" = FAIL ] && exit 254
echo "$out"
"""


def script_text():
    docs = yaml.safe_load_all(MANIFEST.read_text())
    return next(d for d in docs if d and d["kind"] == "ConfigMap")["data"]["check.sh"]


def hours_ago(n):
    return (datetime.now(timezone.utc) - timedelta(hours=n)).strftime("%Y-%m-%dT%H:%M:%S.000Z")


class BackupHealthCheckTest(unittest.TestCase):
    def check(self, ubuntu, dgx, gx10, sauvage=None):
        with tempfile.TemporaryDirectory() as tmp:
            aws = Path(tmp) / "aws"
            aws.write_text(AWS)
            aws.chmod(0o755)
            env = {**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}", "UBUNTU": ubuntu, "DGX": dgx, "GX10": gx10,
                   "SAUVAGE": sauvage or hours_ago(1)}
            out = subprocess.run(["bash", "-c", script_text()], env=env, capture_output=True, text=True, timeout=60)
        return out.returncode, out.stdout

    def test_recent_copies_are_ok_and_dgx_has_its_own_threshold(self):
        code, out = self.check(hours_ago(1), hours_ago(50), hours_ago(1))
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("OK "), 4)
        self.assertIn("[nvidia-dgx]: latest snapshot is 50h old (<=72h)", out)

    def test_old_copy_fails(self):
        code, out = self.check(hours_ago(50), hours_ago(1), hours_ago(1))
        self.assertEqual(code, 1)
        self.assertIn("ALERT [ubuntu]: latest snapshot is 50h old (>36h)", out)

    def test_old_sauvage_copy_fails(self):
        code, out = self.check(hours_ago(1), hours_ago(1), hours_ago(1), hours_ago(50))
        self.assertEqual(code, 1)
        self.assertIn("ALERT [sauvage]: latest snapshot is 50h old (>36h)", out)

    def test_no_snapshots_fails_and_the_rest_are_still_checked(self):
        code, out = self.check("None", hours_ago(1), hours_ago(1))
        self.assertEqual(code, 1)
        self.assertIn("ALERT [ubuntu]: sin snapshots", out)
        self.assertEqual(out.count("OK "), 3)

    def test_failed_listing_fails_and_the_rest_are_still_checked(self):
        code, out = self.check(hours_ago(1), "FAIL", hours_ago(1))
        self.assertEqual(code, 1)
        self.assertIn("ALERT [nvidia-dgx]: no pude listar", out)
        self.assertEqual(out.count("OK "), 3)


if __name__ == "__main__":
    unittest.main()
