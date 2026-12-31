"""Check the matching benchmark reports confusion counts, not guessed scores."""
import unittest

from examples import evaluate_matching


class EvaluationTests(unittest.TestCase):
    def test_confusion_matrix_counts_false_matches_and_misses(self):
        pairs = [
            ("Python", "Python", True),
            ("بايثون", "Python", True),
            ("GitHub", "Git", False),
            ("بايثون للبرمجة", "Python", True),  # valid phrase beyond curated variants
        ]
        report = evaluate_matching.evaluate_pairs(pairs)
        self.assertEqual(report["taxonomy"], {
            "tp": 2, "fp": 0, "tn": 1, "fn": 1,
            "precision": 1.0, "recall": 0.6667, "f1": 0.8,
        })
        self.assertEqual(report["surface_baseline"], {
            "tp": 1, "fp": 0, "tn": 1, "fn": 2,
            "precision": 1.0, "recall": 0.3333, "f1": 0.5,
        })
        self.assertEqual(report["taxonomy_errors"], [
            {"candidate": "بايثون للبرمجة", "requirement": "Python", "expected": True, "predicted": False},
        ])

    def test_empty_evaluation_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_matching.evaluate_pairs([])


if __name__ == "__main__":
    unittest.main()
