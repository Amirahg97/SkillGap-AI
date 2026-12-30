"""Reproduce skill coverage using synthetic data and no external services."""

import json

from agents.gap_analyzer import gap_analyzer


def main():
    state = {
        "candidate_profile": {
            "skills": ["Python", "Machine Learning", "Git"],
            "skill_evidence": {"Python": "Built a data-cleaning script."},
        },
        "job_requirements": {
            "required_skills": ["Python", "ML", "SQL"],
            "preferred_skills": ["Docker", "Git"],
        },
    }
    result = gap_analyzer(state)
    if result["gap_error"]:
        raise RuntimeError(result["gap_error"])
    print(json.dumps(result["gap_analysis"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
