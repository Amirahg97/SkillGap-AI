import unittest

from examples import evaluate_grounding


class GroundingEvaluationTests(unittest.TestCase):
    def test_reports_missed_skill_without_inflating_accuracy(self):
        cases = [
            {"kind": "cv", "text": "Built a Python pipeline.", "proposed": ["Python", "Docker"],
             "expected": {"Python": "evidence_present", "Docker": "excluded"}},
            {"kind": "cv", "text": "Worked on an SQL assignment.", "proposed": ["SQL"],
             "expected": {"SQL": "evidence_present"}},
        ]
        report = evaluate_grounding.evaluate_cases(cases)
        self.assertEqual(report["case_count"], 2)
        self.assertEqual(report["proposal_count"], 3)
        self.assertEqual(report["status_correct"], 2)
        self.assertEqual(report["span_integrity"], {"passed": 2, "total": 2})
        self.assertEqual(report["false_accepts"], 0)
        self.assertEqual(report["errors"][0]["expected"], "evidence_present")
        self.assertEqual(report["errors"][0]["predicted"], "listed_only")

    def test_demo_quotes_and_rejected_proposals_are_reproducible(self):
        demo = evaluate_grounding.build_source_demo()
        self.assertEqual(demo["profile"]["skills"], ["Python", "ML", "Git"])
        self.assertEqual(demo["requirements"]["required_skills"], ["Python", "SQL"])
        self.assertEqual(demo["requirements"]["preferred_skills"], ["Docker"])
        self.assertEqual(demo["report"]["skill_coverage"], 50.0)
        self.assertEqual(demo["report"]["evidence_coverage"], 50.0)
        for record in demo["profile"]["skill_sources"].values():
            self.assertEqual(demo["cv_text"][record["start"]:record["end"]], record["quote"])
        self.assertGreater(demo["evaluation"]["proposal_count"], 20)
        self.assertTrue(demo["evaluation"]["errors"])


if __name__ == "__main__":
    unittest.main()
