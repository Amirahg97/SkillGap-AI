"""Versioned, conservative English/Arabic terminology matching.

A canonical ID represents equivalent skill names, not related technologies.
No external model, fuzzy string match, translation service, or inference
from a broader category is used. Unknown names remain literal.
"""
import re
import unicodedata
from typing import Any

MATCHING_POLICY = "bilingual-taxonomy-v1"

# Explicit equivalence only. For example, GitHub is not Git, SQL is not
# PostgreSQL, and Deep Learning is not automatically Machine Learning.
EQUIVALENT_NAMES = {
    "python": ("python programming", "بايثون", "لغة بايثون", "برمجة بايثون"),
    "machine learning": ("ml", "تعلم الآلة", "التعلم الآلي", "تعلم آلي", "تعلم الماكينة"),
    "deep learning": ("dl", "التعلم العميق", "تعلم عميق"),
    "nlp": ("natural language processing", "معالجة اللغة الطبيعية", "معالجة اللغات الطبيعية"),
    "llm": ("llms", "large language model", "large language models",
            "النماذج اللغوية الكبيرة", "نماذج اللغة الكبيرة", "نماذج لغوية كبيرة"),
    "generative ai": ("gen ai", "genai", "الذكاء الاصطناعي التوليدي", "ذكاء اصطناعي توليدي"),
    "artificial intelligence": ("ai", "الذكاء الاصطناعي", "ذكاء اصطناعي"),
    "rag": ("retrieval augmented generation", "التوليد المعزز بالاسترجاع", "توليد معزز بالاسترجاع"),
    "api": ("apis", "rest api", "rest apis", "restful api", "واجهات برمجة التطبيقات", "واجهة برمجة التطبيقات"),
    "sklearn": ("scikit learn", "scikit-learn", "scikit_learn", "scikit learn library"),
    "sql": ("structured query language", "لغة الاستعلامات الهيكلية", "لغة الاستعلام المهيكلة", "اس كيو ال"),
    "git": ("جيت",),
    "github": ("جيت هب", "قيت هب"),
    "docker": ("دوكر", "داكر"),
    "kubernetes": ("k8s", "كوبرنيتس"),
    "javascript": ("js", "جافاسكريبت", "جافا سكريبت"),
    "typescript": ("ts", "تايب سكريبت"),
    "java": ("جافا",),
    "c++": ("سي بلس بلس", "cpp"),
    "c#": ("سي شارب", "c sharp"),
    "excel": ("microsoft excel", "اكسل", "إكسل", "مايكروسوفت إكسل"),
    "power bi": ("powerbi", "باور بي آي", "باور بي اي"),
    "statistics": ("الإحصاء", "علم الإحصاء"),
    "data analysis": ("تحليل البيانات",),
    "data visualization": ("تصوير البيانات", "تصور البيانات", "عرض البيانات بصريا"),
    "computer vision": ("cv computer vision", "الرؤية الحاسوبية", "رؤية حاسوبية"),
    "neural networks": ("artificial neural networks", "ann", "الشبكات العصبية الاصطناعية", "شبكات عصبية اصطناعية"),
    "fastapi": ("fast api", "فاست اي بي آي"),
    "langchain": ("lang chain", "لانغ تشين"),
    "langgraph": ("lang graph", "لانغ غراف"),
    "postgresql": ("postgres", "بوستغرس", "بوستجريس"),
    "tensorflow": ("tensor flow", "تنسرفلو"),
    "pytorch": ("py torch", "باي تورش"),
    "prompt engineering": ("هندسة الأوامر", "هندسة المطالبات"),
    "restful architecture": ("rest architecture",),
}

_ARABIC_MARKS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")
_ARABIC_LETTERS = str.maketrans("أإآٱى", "ااااي")


def normalize_surface(skill: Any) -> str:
    """Normalize orthography without dropping meaningful C++/C#/.NET syntax."""
    if not isinstance(skill, str):
        return ""
    normalized = unicodedata.normalize("NFKC", skill).casefold().strip()
    normalized = _ARABIC_MARKS.sub("", normalized).translate(_ARABIC_LETTERS)
    normalized = normalized.replace("_", " ").replace("-", " ")
    normalized = re.sub(r"[^\w+#.]+", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized if any(character.isalnum() for character in normalized) else ""


def _build_aliases() -> dict[str, str]:
    aliases = {}
    for canonical, variants in EQUIVALENT_NAMES.items():
        for item in (canonical, *variants):
            key = normalize_surface(item)
            previous = aliases.get(key)
            if previous is not None and previous != canonical:
                raise ValueError(f"Ambiguous skill alias: {item}")
            aliases[key] = canonical
    return aliases


SKILL_ALIASES = _build_aliases()


def normalize_skill(skill: Any) -> str:
    """Return a canonical ID for known names; otherwise preserve the literal."""
    normalized = normalize_surface(skill)
    return SKILL_ALIASES.get(normalized, normalized)
