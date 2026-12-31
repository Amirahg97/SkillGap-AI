import unittest

from examples.build_portfolio_demo import OUTPUT, build_data, render_data


class PortfolioDemoTests(unittest.TestCase):
    def test_all_twelve_results_are_generated_from_analyzer(self):
        data = build_data()
        self.assertEqual(len(data["profiles"]), 4)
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

    def test_bilingual_profile_illustrates_alias_matches_and_evidence(self):
        result = build_data()["results"]["bilingual"]["ai-engineer"]
        self.assertEqual(result["skill_coverage"], 100.0)
        self.assertEqual(result["evidence_coverage"], 66.7)
        self.assertEqual(result["unsupported_required_skills"], ["ML"])
        self.assertEqual([row["match_type"] for row in result["match_trace"][:3]],
                         ["alias", "alias", "alias"])

    def test_benchmark_is_embedded_for_the_public_demo(self):
        report = build_data()["evaluation"]
        self.assertEqual(report["case_count"], 40)
        self.assertEqual(report["taxonomy"]["fp"], 0)
        self.assertGreater(report["taxonomy"]["recall"], report["surface_baseline"]["recall"])
        self.assertTrue(report["taxonomy_errors"])

    def test_source_grounding_lab_is_generated_with_real_quotes(self):
        lab = build_data()["source_demo"]
        self.assertEqual(lab["evaluation"]["proposal_count"], 35)
        self.assertEqual(lab["evaluation"]["status_correct"], 33)
        self.assertEqual(lab["report"]["skill_coverage"], 50.0)
        self.assertEqual(lab["profile"]["grounding_summary"]["excluded_count"], 2)

    def test_browser_assets_match_python_analyzer(self):
        self.assertEqual(OUTPUT.read_text(encoding="utf-8"), render_data())


if __name__ == "__main__":
    unittest.main()
