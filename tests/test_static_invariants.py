"""Static checks for security invariants in the static frontend and schema."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class StaticInvariantTests(unittest.TestCase):
    def test_no_credentials_are_bundled_in_frontend(self):
        app_js = (ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", app_js),
            "a JWT-like key must not be committed in app.js",
        )
        self.assertNotIn("supabase.co", app_js.lower())

    def test_frontend_has_no_inline_event_handlers(self):
        app_js = (ROOT / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("onclick=", app_js)
        self.assertNotIn("javascript:", app_js.lower())

    def test_rls_does_not_allow_anon_updates_or_unrestricted_inserts(self):
        schema = (ROOT / "schema.sql").read_text(encoding="utf-8")
        self.assertNotIn("Allow updates on ideas", schema)
        self.assertNotIn("WITH CHECK (true)", schema)
        self.assertIn("status = 'pending'", schema)

    def test_csp_meta_is_present(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("Content-Security-Policy", html)

    def test_workflows_pin_actions_and_validate_inputs(self):
        workflows = list((ROOT / ".github" / "workflows").glob("*.yml"))
        self.assertTrue(workflows)
        for wf in workflows:
            text = wf.read_text(encoding="utf-8")
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith("uses:"):
                    ref = stripped.split("uses:", 1)[1].strip().split()[0]
                    if ref.startswith("./") or ref.startswith("docker://"):
                        continue
                    self.assertRegex(
                        ref,
                        r"@[0-9a-f]{40}$",
                        f"{wf.name} uses a mutable action reference: {ref}",
                    )
        for name in ("daily_builder.yml", "overnight_builder.yml"):
            text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
            for line in text.splitlines():
                if "github.event.inputs." in line:
                    self.assertIn(
                        ": ${{ github.event.inputs.",
                        line,
                        f"{name} interpolates workflow input directly into a shell line: {line.strip()}",
                    )


if __name__ == "__main__":
    unittest.main()
