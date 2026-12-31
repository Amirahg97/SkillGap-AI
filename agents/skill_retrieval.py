"""Offline concept embeddings: curated topical features, inverse-document
frequency weights and cosine similarity. NOT a pretrained language model.
Aliases map Arabic/English names to concept vectors. Unknowns abstain.
Similarity never affects the deterministic match/coverage calculation.
"""
from collections import Counter
from math import log, sqrt
from agents.skill_taxonomy import normalize_skill

MODEL_VERSION = "concept-tfidf-v1"
MIN_SCORE = 0.20
# Original, reviewable concept descriptors; dimensions are shared topics.
TOPICS = {
    "python": "programming scripting data automation backend",
    "machine learning": "model training prediction evaluation statistics data ai",
    "deep learning": "model training neural prediction evaluation ai",
    "nlp": "text language model training retrieval ai",
    "llm": "text language generation model prompt ai",
    "generative ai": "generation model prompt text ai",
    "artificial intelligence": "ai prediction model evaluation",
    "rag": "retrieval text language generation prompt knowledge",
    "api": "backend http interface service endpoints",
    "sklearn": "model training prediction evaluation statistics data",
    "sql": "database relational query data",
    "git": "version control repository commits collaboration",
    "github": "version control repository commits collaboration hosting",
    "docker": "containers images deployment infrastructure service",
    "kubernetes": "containers orchestration deployment infrastructure service",
    "javascript": "programming web scripting frontend",
    "typescript": "programming web scripting frontend types",
    "java": "programming backend types",
    "c++": "programming native types",
    "c#": "programming backend types",
    "excel": "data spreadsheet reporting visualization",
    "power bi": "data reporting visualization dashboard",
    "statistics": "statistics data evaluation prediction",
    "data analysis": "data statistics reporting visualization query",
    "data visualization": "data reporting visualization dashboard",
    "computer vision": "image neural model training prediction ai",
    "neural networks": "neural model training prediction ai",
    "fastapi": "backend http interface service endpoints python",
    "langchain": "generation retrieval prompt orchestration agents language",
    "langgraph": "orchestration agents workflow generation prompt",
    "postgresql": "database relational query data storage",
    "tensorflow": "neural model training prediction evaluation ai",
    "pytorch": "neural model training prediction evaluation ai",
    "prompt engineering": "prompt generation text language evaluation",
    "restful architecture": "backend http interface service endpoints",
}
_COUNTS = Counter(topic for topics in TOPICS.values() for topic in set(topics.split()))
_IDF = {topic: 1 + log((len(TOPICS) + 1) / (count + 1)) for topic, count in _COUNTS.items()}
_VECTORS = {name: {topic: _IDF[topic] for topic in topics.split()} for name, topics in TOPICS.items()}


def related_skills(requirement, candidates, supported_keys=(), limit=3):
    query = normalize_skill(requirement)
    if query not in _VECTORS:
        return []
    q = _VECTORS[query]
    ranked = []
    seen = set()
    for candidate in candidates:
        key = normalize_skill(candidate)
        if key == query or key in seen or key not in _VECTORS:
            continue
        seen.add(key)
        v = _VECTORS[key]
        shared = sorted(q.keys() & v.keys())
        score = sum(q[t] * v[t] for t in shared) / (
            sqrt(sum(x*x for x in q.values())) * sqrt(sum(x*x for x in v.values())))
        if score >= MIN_SCORE:
            ranked.append({"candidate_skill": candidate, "canonical_skill": key,
                           "similarity": round(score, 3), "shared_topics": shared,
                           "evidence_present": key in supported_keys,
                           "review_only": True})
    return sorted(ranked, key=lambda row: (-row["similarity"], row["canonical_skill"]))[:limit]


# Authored regression queries, not a held-out real CV dataset.
BENCHMARK = (
    ("Kubernetes", ["Docker", "Excel", "Git"], ["docker"]),
    ("جيت هب", ["جيت", "SQL", "NLP"], ["git"]),
    ("PostgreSQL", ["SQL", "Docker", "Git"], ["sql"]),
    ("FastAPI", ["REST API", "Python", "Excel"], ["api", "python"]),
    ("Power BI", ["Excel", "Data Visualization", "Git"], ["excel", "data visualization"]),
    ("LangGraph", ["LangChain", "SQL", "LLM"], ["langchain"]),
    ("RAG", ["NLP", "LangChain", "Docker"], ["nlp", "langchain"]),
    ("التعلم العميق", ["TensorFlow", "Neural Networks", "Git"], ["tensorflow", "neural networks"]),
    ("TypeScript", ["JavaScript", "SQL", "Excel"], ["javascript"]),
    ("Statistics", ["Machine Learning", "Data Analysis", "Git"], ["machine learning", "data analysis"]),
)


def evaluate_retrieval():
    recalls, reciprocal_ranks = [], []
    for query, candidates, expected in BENCHMARK:
        found = [row["canonical_skill"] for row in related_skills(query, candidates)]
        recalls.append(len(set(found) & set(expected)) / len(expected))
        reciprocal_ranks.append(next((1/i for i, key in enumerate(found, 1) if key in expected), 0))
    return {"model": MODEL_VERSION, "query_count": len(BENCHMARK),
            "recall_at_3": round(sum(recalls)/len(recalls), 3),
            "mrr": round(sum(reciprocal_ranks)/len(reciprocal_ranks), 3),
            "unknown_suggestions": len(related_skills("unknown technology", TOPICS))}
