#!/usr/bin/env python3
"""Quick stdlib tests for license_explainer (no pip installs needed)."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import license_explainer as le

SAMPLES = Path(__file__).with_name("samples")


class TestDetection(unittest.TestCase):
    def test_known_samples(self) -> None:
        expected = {
            "mit": "MIT",
            "apache-2.0": "Apache-2.0",
            "gpl-3.0": "GPL-3.0-or-later",
            "bsd-3-clause": "BSD-3-Clause",
            "mpl-2.0": "MPL-2.0",
            "unlicense": "Unlicense",
        }
        for folder, lic_id in expected.items():
            with self.subTest(folder=folder):
                path = le.find_license(SAMPLES / folder)
                self.assertIsNotNone(path)
                result = le.detect_license(path.read_text(encoding="utf-8"))
                self.assertEqual(result["id"], lic_id)
                self.assertFalse(result["tricky"])

    def test_unknown_sample_is_not_guessed(self) -> None:
        path = le.find_license(SAMPLES / "custom-unknown")
        self.assertIsNotNone(path)
        result = le.detect_license(path.read_text(encoding="utf-8"))
        self.assertEqual(result["id"], "unknown")
        report = le.explain(result)
        self.assertIn("don't recognize", report)
        self.assertIn("not legal advice", report)
        self.assertNotIn("You can:", report)

    def test_readme_mentioning_mit_is_not_a_license(self) -> None:
        readme = SAMPLES / "readme-mentions-mit" / "README.md"
        self.assertIsNone(le.find_license(SAMPLES / "readme-mentions-mit"))
        self.assertEqual(le.detect_license(readme.read_text(encoding="utf-8"))["id"], "unknown")

    def test_short_license_stub_is_not_guessed(self) -> None:
        stub = le.find_license(SAMPLES / "license-stub")
        self.assertIsNotNone(stub)
        self.assertEqual(le.detect_license(stub.read_text(encoding="utf-8"))["id"], "unknown")

    def test_license_notes_filename_is_skipped(self) -> None:
        self.assertIsNone(le.find_license(SAMPLES / "license-notes"))

    def test_cli_reports_unknown_when_only_readme_mentions_mit(self) -> None:
        output = io.StringIO()
        with patch("sys.stdout", output):
            code = le.main([str(SAMPLES / "readme-mentions-mit")])
        self.assertEqual(code, 1)
        self.assertIn("Recognized: Unknown license", output.getvalue())
        self.assertNotIn("You can:", output.getvalue())

    def test_modified_mit_is_flagged_tricky(self) -> None:
        path = le.find_license(SAMPLES / "mit-modified")
        self.assertIsNotNone(path)
        result = le.detect_license(path.read_text(encoding="utf-8"))
        self.assertEqual(result["id"], "MIT (modified)")
        self.assertTrue(result["tricky"])
        self.assertIn("HEADS UP", le.explain(result))

    def test_explain_sections_and_disclaimer(self) -> None:
        result = le.detect_license((SAMPLES / "mit" / "LICENSE").read_text(encoding="utf-8"))
        report = le.explain(result)
        for heading in ("You can:", "You must:", "Watch out:", "not legal advice"):
            self.assertIn(heading, report)

    def test_find_license_prefers_root_and_accepts_copying(self) -> None:
        self.assertEqual(le.find_license(SAMPLES / "apache-2.0").name, "COPYING")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "LICENSE.md").write_text("in docs", encoding="utf-8")
            self.assertEqual(le.find_license(root).name, "LICENSE.md")
            (root / "LICENSE").write_text("at root", encoding="utf-8")
            self.assertEqual(le.find_license(root).name, "LICENSE")


class TestAiFallback(unittest.TestCase):
    def test_env_key_roundtrip_and_missing_var(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            le.save_key("sk-or-example-999", env_file)
            self.assertEqual(le.load_key(env_file), "sk-or-example-999")
            self.assertIn("OPENROUTER_API_KEY=sk-or-example-999", env_file.read_text(encoding="utf-8"))
            # Updating the key keeps any other lines intact.
            env_file.write_text("# my settings\nOTHER=1\nOPENROUTER_API_KEY=old\n", encoding="utf-8")
            le.save_key("sk-or-new-888", env_file)
            self.assertEqual(le.load_key(env_file), "sk-or-new-888")
            self.assertIn("OTHER=1", env_file.read_text(encoding="utf-8"))
            env_file.write_text("OTHER=1\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                le.load_key(env_file)

    def test_openrouter_request_and_response(self) -> None:
        fake_body = json.dumps(
            {"choices": [{"message": {"content": "You can: read it.\nYou must: ask first.\nWatch out: vague."}}]}
        ).encode("utf-8")
        fake_response = io.BytesIO(fake_body)
        fake_response.__enter__ = lambda self: self
        fake_response.__exit__ = lambda self, *args: False

        with patch.object(le.urllib.request, "urlopen", return_value=fake_response) as mocked:
            text = le.ask_openrouter("Custom terms", "sk-test", "openrouter/free", "unknown")

        self.assertIn("You can: read it.", text)
        request = mocked.call_args.args[0]
        self.assertEqual(request.full_url, le.OPENROUTER_URL)
        self.assertEqual(request.get_header("Authorization"), "Bearer sk-test")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], "openrouter/free")
        self.assertEqual(payload["reasoning"], {"effort": "low"})
        self.assertGreaterEqual(payload["max_tokens"], 2000)
        self.assertIn("Custom terms", payload["messages"][1]["content"])

    def test_openrouter_empty_content_is_a_clean_error(self) -> None:
        fake_body = json.dumps(
            {
                "model": "some/reasoning:free",
                "choices": [{"finish_reason": "length", "message": {"content": None}}],
                "usage": {"completion_tokens_details": {"reasoning_tokens": 400}},
            }
        ).encode("utf-8")
        def fake_urlopen(_request, _timeout=None):
            response = io.BytesIO(fake_body)
            response.__enter__ = lambda self: self
            response.__exit__ = lambda self, *args: False
            return response

        with patch.object(le.urllib.request, "urlopen", side_effect=fake_urlopen) as mocked:
            with self.assertRaisesRegex(RuntimeError, "returned no answer"):
                le.ask_openrouter("Custom terms", "sk-test")
        self.assertEqual(mocked.call_count, 3)

    def test_console_safe_replaces_unprintable_punctuation(self) -> None:
        self.assertEqual(
            le.console_safe("MIT\u2011style \u201cAS IS\u201d \u2022 no warranty"),
            'MIT-style "AS IS" - no warranty',
        )


if __name__ == "__main__":
    unittest.main()
