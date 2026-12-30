import unittest

from agents.gap_analyzer import gap_analyzer, normalize_skill, unique_skills


class GapAnalyzerTests(unittest.TestCase):
    def analyze(self, candidate, required, preferred=None, evidence=None):
        return gap_analyzer({
            "candidate_profile": {"skills": candidate, "skill_evidence": evidence or {}},
            "job_requirements": {"required_skills": required, "preferred_skills": preferred or []},
        })

    def test_coverage_uses_unique_required_skills(self):
        result = self.analyze(["Python", "ML"], ["python", "Machine Learning", "Python", "SQL"], ["Docker"])
        self.assertIsNone(result["gap_error"])
        analysis = result["gap_analysis"]
        self.assertEqual(analysis["skill_coverage"], 66.7)
        self.assertEqual(analysis["coverage_details"], {"matched_required": 2, "total_required": 3})
        self.assertEqual(analysis["missing_required_skills"], ["SQL"])

    def test_preferred_skills_do_not_change_required_coverage(self):
        analysis = self.analyze(["Python", "Docker"], ["Python", "SQL"], ["Docker"])["gap_analysis"]
        self.assertEqual(analysis["skill_coverage"], 50.0)
        self.assertEqual(analysis["matching_preferred_skills"], ["Docker"])

    def test_invalid_list_entries_are_not_skills(self):
        self.assertEqual(unique_skills([None, 42, {}, ["Python"], "", "  ", "Python"]), ["Python"])
        self.assertEqual(normalize_skill(None), "")

    def test_malformed_skill_container_returns_controlled_error(self):
        for invalid in (None, "Python", {"Python": "yes"}, 7):
            with self.subTest(invalid=invalid):
                result = self.analyze(invalid, ["Python"])
                self.assertEqual(result["gap_error_source"], "profile")
                self.assertEqual(result["gap_analysis"], {})

    def test_malformed_required_container_returns_controlled_error(self):
        result = self.analyze(["Python"], None)
        self.assertEqual(result["gap_error_source"], "requirements")

    def test_empty_evidence_list_entries_are_not_support(self):
        analysis = self.analyze(["Python"], ["Python"], evidence={"Python": [" ", None, {}]})["gap_analysis"]
        self.assertEqual(analysis["unsupported_required_skills"], ["Python"])
        self.assertEqual(analysis["priority_gaps"][0]["priority"], "MEDIUM")

    def test_real_evidence_list_and_alias(self):
        analysis = self.analyze(["Machine Learning"], ["ML"], evidence={"ML": ["Trained a classifier"]})["gap_analysis"]
        self.assertEqual(analysis["unsupported_required_skills"], [])
        self.assertEqual(analysis["skill_coverage"], 100.0)

    def test_distinct_tools_are_not_equivalent(self):
        analysis = self.analyze(["GitHub", "JavaScript", "C++"], ["Git", "Java", "C#"])["gap_analysis"]
        self.assertEqual(analysis["skill_coverage"], 0.0)

    def test_skill_normalization_preserves_programming_symbols(self):
        self.assertEqual(normalize_skill("C++"), "c++")
        self.assertEqual(normalize_skill("C#"), "c#")
        self.assertEqual(normalize_skill("Node.js"), "node.js")
        self.assertEqual(normalize_skill("Ｐｙｔｈｏｎ"), "python")

    def test_required_takes_precedence_over_preferred(self):
        analysis = self.analyze(["Python"], ["SQL"], ["sql", "AWS"])["gap_analysis"]
        self.assertEqual(analysis["missing_preferred_skills"], ["AWS"])
        self.assertEqual([gap["skill"] for gap in analysis["priority_gaps"]], ["SQL", "AWS"])

    def test_no_required_skills_does_not_return_misleading_score(self):
        result = self.analyze(["Python"], [])
        self.assertEqual(result["gap_error_source"], "requirements")
        self.assertEqual(result["gap_analysis"], {})

    def test_bad_profile_and_job_types(self):
        self.assertEqual(gap_analyzer({})["gap_error_source"], "profile")
        self.assertEqual(gap_analyzer({"candidate_profile": {}})["gap_error_source"], "requirements")


if __name__ == "__main__":
    unittest.main()
