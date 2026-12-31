import copy
import unittest

from agents.gap_analyzer import gap_analyzer
from agents.skill_retrieval import related_skills, evaluate_retrieval
from agents.report_validation import validate_report


class CompletionTests(unittest.TestCase):
    def setUp(self):
        self.state = {
            "candidate_profile": {"skills": ["دوكر", "جيت", "Python"], "skill_evidence": {"Docker": "Built an image."}},
            "job_requirements": {"required_skills": ["Kubernetes", "GitHub", "Python"], "preferred_skills": ["SQL"]},
        }

    def test_retrieval_is_explanatory_only(self):
        report = gap_analyzer(self.state)["gap_analysis"]
        self.assertEqual(report["skill_coverage"], 33.3)
        self.assertEqual(report["missing_required_skills"], ["Kubernetes", "GitHub"])
        self.assertEqual(report["semantic_suggestions"][0]["suggestions"][0]["candidate_skill"], "دوكر")
        self.assertTrue(report["semantic_suggestions"][0]["suggestions"][0]["evidence_present"])
        self.assertEqual(report["semantic_suggestions"][1]["suggestions"][0]["candidate_skill"], "جيت")

    def test_unknown_and_equivalent_names_abstain(self):
        self.assertEqual(related_skills("unknown technology X", ["Python"]), [])
        self.assertEqual(related_skills("Docker", ["دوكر"]), [])
        self.assertEqual(related_skills("Git", ["Excel"]), [])

    def test_roadmap_prioritizes_and_has_artifacts(self):
        report = gap_analyzer(self.state)["gap_analysis"]
        steps = report["learning_roadmap"]
        self.assertEqual([row["skill"] for row in steps], ["Kubernetes", "GitHub", "Python", "SQL"])
        self.assertEqual([row["priority"] for row in steps], ["HIGH", "HIGH", "MEDIUM", "LOW"])
        for row in steps:
            self.assertTrue(row["task_en"] and row["task_ar"] and row["deliverable_en"] and row["deliverable_ar"])

    def test_supervisor_detects_tampering(self):
        report = gap_analyzer(self.state)["gap_analysis"]
        self.assertTrue(validate_report({**self.state, "gap_analysis": report})["valid"])
        corrupt = copy.deepcopy(report)
        corrupt["skill_coverage"] = 100
        self.assertFalse(validate_report({**self.state, "gap_analysis": corrupt})["valid"])
        corrupt = copy.deepcopy(report)
        corrupt["learning_roadmap"].pop()
        self.assertFalse(validate_report({**self.state, "gap_analysis": corrupt})["valid"])

    def test_retrieval_benchmark(self):
        report = evaluate_retrieval()
        self.assertGreaterEqual(report["query_count"], 10)
        self.assertGreaterEqual(report["recall_at_3"], .7)
        self.assertEqual(report["unknown_suggestions"], 0)
