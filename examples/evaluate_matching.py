"""Reproduce a small, intentionally challenging bilingual matching benchmark.

The pairs were authored as synthetic regression examples, not sampled from
real CVs or jobs. Results measure name equivalence only, not CV extraction,
candidate proficiency, ranking fairness, or real-world hiring outcomes.
"""
import json

from agents.gap_analyzer import gap_analyzer
from agents.skill_taxonomy import MATCHING_POLICY, normalize_surface

# 20 equivalent and 20 non-equivalent pairs. Include positive cases beyond
# the curated dictionary to expose its limitations rather than hide misses.
PAIRS = (
    ("Python", "python", True),
    ("Ｐｙｔｈｏｎ", "Python", True),
    ("C++", "C++", True),
    ("Node.js", "node.js", True),
    ("التعلُّم الآلي", "Machine Learning", True),
    ("معالجة اللغة الطبيعية", "NLP", True),
    ("نماذج اللغة الكبيرة", "LLM", True),
    ("ذكاء اصطناعي توليدي", "GenAI", True),
    ("التوليد المعزز بالاسترجاع", "RAG", True),
    ("جيت", "Git", True),
    ("مايكروسوفت إكسل", "Excel", True),
    ("باور بي آي", "Power BI", True),
    ("سي شارب", "C#", True),
    ("K8s", "Kubernetes", True),
    ("Scikit-Learn", "sklearn", True),
    ("Lang Graph", "LangGraph", True),
    ("بوستغرس", "PostgreSQL", True),
    ("هندسة الأوامر", "Prompt Engineering", True),
    ("بايثون للبرمجة", "Python", True),
    ("لغة الاستعلامات البنيوية", "SQL", True),
    ("GitHub", "Git", False),
    ("جافا سكريبت", "Java", False),
    ("C#", "سي بلس بلس", False),
    ("Docker", "Kubernetes", False),
    ("PostgreSQL", "SQL", False),
    ("Deep Learning", "Machine Learning", False),
    ("LLM", "RAG", False),
    ("AI", "Generative AI", False),
    ("Python basics", "Python", False),
    ("Not Python", "Python", False),
    ("NLP", "Computer Vision", False),
    ("Power BI", "Excel", False),
    ("TensorFlow", "PyTorch", False),
    ("LangChain", "LangGraph", False),
    ("Data analysis", "Data visualization", False),
    ("FastAPI", "Flask", False),
    ("Statistics", "Machine Learning", False),
    ("TypeScript", "JavaScript", False),
    ("Node.js", "JavaScript", False),
    ("Prompt Engineering", "RAG", False),
)


def _metrics(counts):
    tp, fp, tn, fn = (counts[key] for key in ("tp", "fp", "tn", "fn"))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {**counts, "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)}


def evaluate_pairs(pairs=PAIRS):
    pairs = list(pairs)
    if not pairs:
        raise ValueError("At least one benchmark pair is required.")
    baseline_counts = dict.fromkeys(("tp", "fp", "tn", "fn"), 0)
    taxonomy_counts = baseline_counts.copy()
    errors = []
    for candidate, requirement, expected in pairs:
        baseline = normalize_surface(candidate) == normalize_surface(requirement)
        result = gap_analyzer({
            "candidate_profile": {"skills": [candidate]},
            "job_requirements": {"required_skills": [requirement]},
        })
        if result["gap_error"]:
            raise ValueError(f"Invalid benchmark pair: {candidate!r}, {requirement!r}")
        predicted = result["gap_analysis"]["coverage_details"]["matched_required"] == 1
        for prediction, counts in ((baseline, baseline_counts), (predicted, taxonomy_counts)):
            key = ("tp" if prediction else "fn") if expected else ("fp" if prediction else "tn")
            counts[key] += 1
        if predicted != expected:
            errors.append({"candidate": candidate, "requirement": requirement,
                           "expected": expected, "predicted": predicted})
    return {
        "benchmark": "synthetic-skill-pairs-v1",
        "matching_policy": MATCHING_POLICY,
        "case_count": len(pairs),
        "positive_count": sum(expected for _, _, expected in pairs),
        "negative_count": sum(not expected for _, _, expected in pairs),
        "surface_baseline": _metrics(baseline_counts),
        "taxonomy": _metrics(taxonomy_counts),
        "taxonomy_errors": errors,
        "scope": "synthetic_regression_name_equivalence_only",
    }


if __name__ == "__main__":
    print(json.dumps(evaluate_pairs(), ensure_ascii=False, indent=2))
