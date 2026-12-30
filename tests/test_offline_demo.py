import contextlib
import io
import json
import unittest

from examples.offline_demo import main


class OfflineDemoTests(unittest.TestCase):
    def test_synthetic_demo(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            main()
        report = json.loads(output.getvalue())
        self.assertEqual(report["skill_coverage"], 66.7)
        self.assertEqual(report["missing_required_skills"], ["SQL"])
        self.assertEqual(report["unsupported_required_skills"], ["ML"])
        self.assertEqual(report["missing_preferred_skills"], ["Docker"])


if __name__ == "__main__":
    unittest.main()
