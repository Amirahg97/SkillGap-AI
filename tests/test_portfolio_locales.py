import json
import re
import unittest
from pathlib import Path

from examples.build_portfolio_demo import build_data

DEMO = Path(__file__).resolve().parents[1] / "portfolio_demo"


class LocaleTests(unittest.TestCase):
    def setUp(self):
        source = (DEMO / "locales.js").read_text(encoding="utf-8")
        self.locales = json.loads(source.split("const LOCALES = ", 1)[1].strip().removesuffix(";"))
        self.html = (DEMO / "index.html").read_text(encoding="utf-8")

    def test_every_static_label_is_translated(self):
        keys = set(re.findall(r'data-i18n="([^"]+)"', self.html))
        self.assertTrue(keys)
        self.assertEqual(set(self.locales["en"]), set(self.locales["ar"]))
        for lang in ("en", "ar"):
            for key in keys:
                self.assertTrue(self.locales[lang][key].strip(), key)
        self.assertNotEqual(self.locales["en"]["coverage_title"], self.locales["ar"]["coverage_title"])

    def test_dynamic_labels_and_templates_are_complete(self):
        data = build_data()
        keys = {
            "none", "no_gaps", "count", "result", "title", "meta",
            "language_label", "HIGH", "MEDIUM", "LOW",
            "reason_HIGH", "reason_MEDIUM", "reason_LOW",
        }
        for profile in data["profiles"]:
            keys.update(("profile_" + profile["id"], "description_" + profile["id"]))
        for role in data["roles"]:
            keys.add("role_" + role["id"])
        for lang in ("en", "ar"):
            self.assertTrue(keys <= self.locales[lang].keys())
            for key in ("count", "result"):
                self.assertEqual(set(re.findall(r"\{(\w+)\}", self.locales["en"][key])), set(re.findall(r"\{(\w+)\}", self.locales[lang][key])))


if __name__ == "__main__":
    unittest.main()
