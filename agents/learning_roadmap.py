"""Actionable, bilingual practice steps derived only from verified gap categories."""
from agents.skill_taxonomy import normalize_skill

PRACTICE = {
    "sql": ("Write joins, aggregations and window queries against a synthetic dataset.",
            "اكتبي استعلامات الربط والتجميع والنوافذ على بيانات اصطناعية."),
    "docker": ("Containerize a small API and verify a reproducible clean build.",
               "ضعي واجهة API صغيرة داخل حاوية وتحققي من إمكانية إعادة البناء."),
    "kubernetes": ("Deploy a sample container locally and test rollout and rollback.",
                   "انشري حاوية تجريبية محليًا واختبري التحديث والتراجع."),
    "rag": ("Build retrieval over synthetic documents and test answer citations.",
            "ابني نظام استرجاع على مستندات اصطناعية واختبري مصادر الإجابات."),
    "langchain": ("Build a small structured-output chain using a mocked model.",
                  "ابني سلسلة بمخرجات منظمة باستخدام نموذج محاكى."),
    "fastapi": ("Implement validated endpoints and test success and error responses.",
                "طوري نقاط اتصال بتحقق من المدخلات واختبري النجاح والأخطاء."),
    "power bi": ("Build a dashboard with documented measures and reconcile totals.",
                 "ابني لوحة مؤشرات بمقاييس موثقة وطابقي المجاميع."),
    "excel": ("Create a reproducible workbook with formulas and validation checks.",
              "أنشئي مصنفًا قابلًا لإعادة الاستخدام مع صيغ وفحوص تحقق."),
    "machine learning": ("Train a baseline on synthetic data and evaluate a held-out split.",
                         "درّبي نموذجًا أساسيًا على بيانات اصطناعية وقيّميه على مجموعة اختبار مستقلة."),
    "github": ("Create a practice repository, open a pull request and run CI.",
               "أنشئي مستودعًا تدريبيًا وافتحي طلب دمج وشغّلي الاختبارات الآلية."),
}


def build_roadmap(priority_gaps):
    steps = []
    for index, gap in enumerate(priority_gaps, 1):
        skill, priority = gap["skill"], gap["priority"]
        if priority == "MEDIUM":
            en = "Document an existing project, your contribution and a reproducible result."
            ar = "وثّقي مشروعًا موجودًا ومساهمتك ونتيجة قابلة لإعادة التحقق."
        else:
            en, ar = PRACTICE.get(normalize_skill(skill), (
                "Complete a small hands-on exercise and check the output against a stated requirement.",
                "نفّذي تمرينًا عمليًا صغيرًا وتحققي من مخرجاته وفق متطلب محدد."))
        steps.append({"order": index, "skill": skill, "priority": priority,
                      "task_en": en, "task_ar": ar,
                      "deliverable_en": "A short README, reproducible example and evidence of a check.",
                      "deliverable_ar": "ملف README مختصر ومثال قابل للتكرار ودليل تحقق."})
    return steps
