"""Contract tests for bilingual, evidence-aware skill matching."""
import unittest

from agents.gap_analyzer import gap_analyzer, normalize_skill, unique_skills


def analyze(candidate, required, *, evidence=None, preferred=None):
    return gap_analyzer({
        "candidate_profile": {"skills": candidate, "skill_evidence": evidence or {}},
        "job_requirements": {"required_skills": required, "preferred_skills": preferred or []},
    })["gap_analysis"]


class MultilingualMatchingTests(unittest.TestCase):
    def test_arabic_translation_and_diacritics_match_english(self):
        result = analyze(["بايثون", "تَعَلُّم الآلَة", "معالجة اللغات الطبيعية"], ["Python", "ML", "NLP"])
        self.assertEqual(result["skill_coverage"], 100.0)

    def test_arabic_requirements_and_aliases_are_deduplicated(self):
        result = analyze(["Python"], ["بايثون", "Python", "SQL"], preferred=["لغة بايثون", "Docker"])
        self.assertEqual(result["coverage_details"], {"matched_required": 1, "total_required": 2})
        self.assertEqual(result["missing_preferred_skills"], ["Docker"])
        self.assertEqual(unique_skills(["بايثون", "Python", "لغة بايثون"]), ["بايثون"])

    def test_related_concepts_never_count_as_equivalent(self):
        result = analyze(["GitHub", "JavaScript", "Deep Learning", "LLM", "PostgreSQL"],
                         ["Git", "Java", "Machine Learning", "RAG", "SQL"])
        self.assertEqual(result["skill_coverage"], 0.0)

    def test_unknown_labels_are_not_guessed_or_partially_matched(self):
        result = analyze(["XQ-tool", "Python basics", "Not Python"], ["XQ", "Python"])
        self.assertEqual(result["skill_coverage"], 0.0)

    def test_evidence_coverage_uses_required_denominator_and_aliases(self):
        result = analyze(["بايثون", "تعلم الآلة", "SQL"], ["Python", "ML", "Docker"],
                         evidence={"Python": "Built a script.", "SQL": "Created an SQL query."})
        self.assertEqual(result["skill_coverage"], 66.7)
        self.assertEqual(result["evidence_coverage"], 33.3)
        self.assertEqual(result["evidence_coverage_details"], {"supported_required": 1, "total_required": 3})
        self.assertEqual(result["unsupported_required_skills"], ["ML"])

    def test_evidence_key_alone_does_not_create_a_candidate_match(self):
        result = analyze(["Python"], ["Python", "SQL"], evidence={"SQL": "Claim without listed skill"})
        self.assertEqual(result["evidence_coverage"], 0.0)
        self.assertEqual(result["missing_required_skills"], ["SQL"])

    def test_each_requirement_has_explainable_status(self):
        result = analyze(["بايثون", "ML"], ["Python", "ML", "SQL"], preferred=["Docker"],
                         evidence={"لغة بايثون": "Built a script."})
        self.assertEqual(result["match_trace"], [
            {"requirement": "Python", "category": "required", "canonical_skill": "python",
             "candidate_skill": "بايثون", "match_type": "alias", "status": "evidence_present"},
            {"requirement": "ML", "category": "required", "canonical_skill": "machine learning",
             "candidate_skill": "ML", "match_type": "exact", "status": "listed_only"},
            {"requirement": "SQL", "category": "required", "canonical_skill": "sql",
             "candidate_skill": None, "match_type": "none", "status": "missing"},
            {"requirement": "Docker", "category": "preferred", "canonical_skill": "docker",
             "candidate_skill": None, "match_type": "none", "status": "missing"},
        ])
        self.assertEqual(result["matching_policy"], "bilingual-taxonomy-v1")

    def test_arabic_normalization_preserves_meaningful_programming_symbols(self):
        self.assertEqual(normalize_skill("سي شارب"), "c#")
        self.assertEqual(normalize_skill("سي بلس بلس"), "c++")
        self.assertNotEqual(normalize_skill("سي شارب"), normalize_skill("سي بلس بلس"))
        self.assertEqual(normalize_skill("نَــوْع مُخصّص"), normalize_skill("نوع مخصص"))


if __name__ == "__main__":
    unittest.main()
