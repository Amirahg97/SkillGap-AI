"""Evaluate the concept-vector retrieval prototype on authored regression cases."""
import json
from agents.skill_retrieval import evaluate_retrieval

if __name__ == "__main__":
    print(json.dumps(evaluate_retrieval(), indent=2))
