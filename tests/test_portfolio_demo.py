import unittest

from examples.build_portfolio_demo import OUTPUT, build_data, render_data


class PortfolioDemoTests(unittest.TestCase):
    def test_all_nine_results_are_generated_from_analyzer(self):
        data = build_data()
        self.assertEqual(len(data["profiles"]), 3)
        self.assertEqual(len(data["roles"]), 3)
        for profile in data["profiles"]:
            for role in data["roles"]:
                result = data["results"][profile["id"]][role["id"]]
                self.assertEqual(len(result["matching_required_skills"]) + len(result["missing_required_skills"]), result["coverage_details"]["total_required"])
                self.assertGreaterEqual(result["skill_coverage"], 0)
                self.assertLessEqual(result["skill_coverage"], 100)
        self.assertEqual(data["results"]["ai"]["ai-engineer"]["skill_coverage"], 66.7)
        self.assertEqual(data["results"]["data"]["data-analyst"]["skill_coverage"], 100.0)
        self.assertEqual(data["results"]["llm"]["llm-engineer"]["skill_coverage"], 100.0)

    def test_browser_assets_match_python_analyzer(self):
        self.assertEqual(OUTPUT.read_text(encoding="utf-8"), render_data())


if __name__ == "__main__":
    unittest.main()
