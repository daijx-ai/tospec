import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ROUTER = Path(__file__).with_name("router.md").read_text(encoding="utf-8")
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")


class LightTieringTest(unittest.TestCase):
    def check_cli(self, expected, *, skill=None, router=ROUTER):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "router.md"
            path.write_text(router, encoding="utf-8")
            cmd = [
                sys.executable, str(ROOT / "scripts/validate_light_tiering.py"),
                "--router", str(path),
            ]
            if skill is not None:
                path = Path(tmp) / "skill.md"
                path.write_text(skill, encoding="utf-8")
                cmd.extend(["--skill", str(path)])
            run = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0 if expected == "pass" else 1, run.stderr or run.stdout)
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], expected)
        self.assertEqual(bool(result["errors"]), expected == "fail")
        return result

    def test_bundled_skill(self):
        result = self.check_cli("pass")
        self.assertEqual(len(result["router_boundaries"]), 7)
        self.assertEqual(result["missing_from_skill"], [])

    def test_shared_no_and_separate_guidance_column(self):
        row = ROUTER.splitlines()[-1].replace("; no ", ", ").replace("irreversible action", "irreversible")
        row = row.replace("no confirmed", "bounded, read-only work; no confirmed")
        self.check_cli("pass", router=row + " Inspect the change; run tests. |")

    def test_inverted_skill(self):
        self.check_cli("fail", skill=(
            "A clearly Light task HAS confirmed product behavior and Contract, schema "
            "and persisted/shared-data, authorization and security boundary, global and "
            "cross-runtime rule, production/CI/release/deployment/runtime-configuration, "
            "local reversibility, and external-system change."
        ))

    def test_changed_polarity(self):
        for before, after in [
            ("and no confirmed", "and confirmed"),
            ("schema, authorization", "schema, has authorization"),
            ("local reversibility", "no local reversibility"),
        ]:
            with self.subTest(after=after):
                self.check_cli("fail", skill=SKILL.replace(before, after))
        self.check_cli("fail", router=ROUTER.replace("no irreversible", "allows irreversible"))

    def test_missing_boundary(self):
        result = self.check_cli("fail", skill=SKILL.replace("persisted/shared-data, ", ""))
        self.assertEqual(result["missing_from_skill"], ["schema_shared_persisted_data"])
        self.check_cli("fail", router=ROUTER.replace("no irreversible action; ", ""))

    def test_guidance_cannot_supply_a_missing_boundary(self):
        row = ROUTER.splitlines()[-1].replace("no irreversible action; ", "")
        self.check_cli("fail", router=row + " Avoid irreversible actions. |")

    def test_unknown_router_boundary(self):
        for router in [
            ROUTER.replace("change |", "change; no legal/regulatory boundary |"),
            ROUTER.replace("no confirmed", "no payments; no confirmed"),
            ROUTER.replace("irreversible action", "irreversible action or payments"),
        ]:
            with self.subTest(router=router):
                result = self.check_cli("fail", router=router)
                self.assertIn("unclassified", " ".join(result["errors"]))
