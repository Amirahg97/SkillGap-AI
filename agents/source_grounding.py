"""Conservative, source-grounded validation of model-proposed skill names.

This is a local NLP span validator, not a learned NER model: only quoted,
boundary-aware, affirmative mentions and explicit job categories count.
It deliberately abstains on unclear context. Offsets index Python strings
(code points) in the exact trimmed text supplied to the extraction agent.
"""
import re
import unicodedata

from agents.gap_analyzer import unique_skills
from agents.skill_taxonomy import EQUIVALENT_NAMES, normalize_skill, normalize_surface

GROUNDING_POLICY = "source-span-v1"
MAX_SOURCE_CHARS = 30000
MAX_CLAUSE_CHARS = 350
MAX_PROPOSALS = 150
_ARABIC_FOLD = str.maketrans("أإآٱى", "ااااي")
_ARABIC_MARKS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")
_TOKEN = re.compile(r"(?:\.[^\W_]+|[^\W_]+)(?:(?:\.[^\W_]+)|[+#]+)*")
_SEPARATOR = re.compile(r"[\s_-]+")
# Sentence boundaries avoid splitting Node.js or .NET, but stop separate
# claims sharing a line from accidentally lending evidence to each other.
_CLAUSE_BOUNDARY = re.compile(r"[;؛!?؟]+|(?<=\.)[ \t]+(?=\S)")
_CONTROL = re.compile(r"\b(?:ignore|disregard|override|system prompt|developer message|assistant message|return json|pretend|fabricate|set (?:the )?coverage)\b|تجاهل|تجاهلي|تعليمات النظام|اضف مهارة|اضيفي مهارة|اختلق|افترض", re.I)
_NEGATION = re.compile(r"\b(?:no|not|never|without|lack(?:s|ing)?|unfamiliar|not yet|plan to learn|currently learning|want to learn|interested in)\b|\b(?:لا|لم|لن|بدون|غير|ليس|ليست)\s|\b(?:اتطلع|ارغب في تعلم|انوي تعلم|سوف اتعلم)\b", re.I)
_THIRD_PARTY = re.compile(r"\b(?:my colleague|my coworker|my friend|a colleague|a coworker)\b|\b(?:زميلي|زميلتي|صديقي|صديقتي)\b", re.I)
_ALTERNATIVE = re.compile(r"\b(?:or|either|او)\b", re.I)
_ACTION = re.compile(r"\b(?:built|developed|implemented|used|created|trained|deployed|completed|designed|automated|maintained|tested|certified|earned|analyzed|worked with|coursework in)\b|(?:طورت|بنيت|انشات|نفذت|استخدمت|دربت|درست|اكملت|صممت|حللت|حصلت علي|عملت باستخدام)", re.I)
_REQUIRED = re.compile(r"\b(?:required|mandatory|must|essential|minimum qualifications|minimum requirements|must have)\b|(?:مطلوب[ةه]?|الزامي[ةه]?|يشترط|شرط اساسي|يجب|متطلبات اساسية)", re.I)
_PREFERRED = re.compile(r"\b(?:preferred|optional|desirable|nice to have|a plus|advantage)\b|(?:مفضل[ةه]?|يفضل|اختياري[ةه]?|ميزة اضافية|من الافضل)", re.I)
_OTHER_HEADING = re.compile(r"^(?:responsibilities|about us|benefits|education|experience|company|المسؤوليات|المهام|المزايا|عن الشركة|التعليم|الخبرة)\b", re.I)


def _fold(text):
    # Preserve punctuation and whitespace for boundary checks; punctuation
    # such as '+' and '#' is part of a programming language name.
    return _ARABIC_MARKS.sub("", unicodedata.normalize("NFKC", text).casefold()).translate(_ARABIC_FOLD)


def _tokenize(text):
    return list(_TOKEN.finditer(_fold(text)))


def _proposal_labels(skills):
    return [skill for skill in unique_skills(skills)[:MAX_PROPOSALS] if len(skill) <= 120]


def _catalog(proposals):
    """Include ALL known aliases to protect against substring/nested matches."""
    phrases = {}
    for canonical, aliases in EQUIVALENT_NAMES.items():
        for name in (canonical, *aliases):
            words = tuple(token.group() for token in _tokenize(name))
            if words:
                phrases[words] = canonical
    for name in proposals:
        words = tuple(token.group() for token in _tokenize(name))
        if words:
            phrases.setdefault(words, normalize_skill(name))
    # Map first token to possible phrases; choose longest non-overlapping match.
    index = {}
    for words, canonical in phrases.items():
        index.setdefault(words[0], []).append((words, canonical))
    for options in index.values():
        options.sort(key=lambda item: -len(item[0]))
    return index


def _mentions(clause, catalog):
    folded = _fold(clause)
    tokens = list(_TOKEN.finditer(folded))
    result = set()
    i = 0
    while i < len(tokens):
        for words, key in catalog.get(tokens[i].group(), []):
            end = i + len(words)
            if end > len(tokens) or tuple(t.group() for t in tokens[i:end]) != words:
                continue
            if any(not _SEPARATOR.fullmatch(folded[a.end():b.start()])
                   for a, b in zip(tokens[i:end], tokens[i+1:end])):
                continue
            result.add(key)
            i = end
            break
        else:
            i += 1
    return result


def _clauses(text):
    if not isinstance(text, str) or len(text) > MAX_SOURCE_CHARS:
        raise ValueError("Invalid or oversized grounding source.")
    for line in re.finditer(r"[^\r\n]+", text):
        content = line.group()
        cuts = [0] + [m.end() for m in _CLAUSE_BOUNDARY.finditer(content)] + [len(content)]
        for start, end in zip(cuts, cuts[1:]):
            raw = content[start:end]
            trimmed = raw.strip(" \t;؛!?؟")
            if not trimmed or len(trimmed) > MAX_CLAUSE_CHARS:
                continue
            left = start + (len(raw) - len(raw.lstrip(" \t;؛!?؟")))
            absolute = line.start() + left
            yield {"start": absolute, "end": absolute + len(trimmed), "quote": trimmed}


def _blocked(quote):
    folded = normalize_surface(quote)
    return bool(_CONTROL.search(folded) or _NEGATION.search(folded))


def _summary(proposed, records):
    return {"policy": GROUNDING_POLICY, "proposed_count": len(proposed),
            "source_grounded_count": len(records), "excluded_count": len(proposed) - len(records)}


def ground_profile_skills(cv_text, proposed_skills):
    """Retain only positively mentioned proposals; replace model evidence with source quotes."""
    labels = _proposal_labels(proposed_skills)
    requested = {normalize_skill(skill): skill for skill in labels}
    catalog = _catalog(labels)
    records = {}
    for record in _clauses(cv_text):
        quote = record["quote"]
        if _blocked(quote) or _THIRD_PARTY.search(normalize_surface(quote)):
            continue
        status = "evidence_present" if _ACTION.search(normalize_surface(quote)) else "listed_only"
        for key in _mentions(quote, catalog) & requested.keys():
            # Prefer a skill-specific clause containing an explicit action
            # over a bare skill list. This is described evidence, not proof.
            if key not in records or (records[key]["status"] == "listed_only" and status == "evidence_present"):
                records[key] = {**record, "status": status}
    records = {key: records[key] for key in requested if key in records}
    accepted = [skill for skill in labels if normalize_skill(skill) in records]
    proof = {skill: records[normalize_skill(skill)]["quote"] for skill in accepted
             if records[normalize_skill(skill)]["status"] == "evidence_present"}
    return {"skills": accepted, "skill_evidence": proof, "skill_sources": records,
            "grounding_summary": _summary(labels, records)}


def ground_job_skills(description, proposed_required, proposed_preferred):
    """Require explicit local category cues; ambiguous/conflicting mentions abstain."""
    labels = _proposal_labels(_proposal_labels(proposed_required) + _proposal_labels(proposed_preferred))
    requested = {normalize_skill(skill): skill for skill in labels}
    catalog = _catalog(labels)
    candidates = {}
    section = None
    section_source = None
    previous_end = None
    for record in _clauses(description):
        quote = record["quote"]
        folded = normalize_surface(quote)
        if previous_end is not None:
            between = description[previous_end:record["start"]]
            if between.strip(" \t\r\n;؛!?؟") or between.count("\n") > 1:
                section = section_source = None
        previous_end = record["end"]
        if _blocked(quote):
            section = section_source = None
            continue
        required = bool(_REQUIRED.search(folded))
        preferred = bool(_PREFERRED.search(folded))
        keys = _mentions(quote, catalog)
        category = None if required == preferred else ("required" if required else "preferred")
        if quote.endswith(":") and not keys:
            section = category  # any new heading resets the previous category
            section_source = record if category is not None else None
            continue
        if _OTHER_HEADING.search(folded):
            section = section_source = None
        if required and preferred:
            section = section_source = None
            continue
        # Inherit only for marked list items, never for arbitrary prose.
        is_bullet = quote.startswith(("-", "•", "*", "–")) or bool(re.match(r"^\d+[.)]\s", quote))
        category_source = record if category is not None else None
        if category is None and is_bullet:
            category, category_source = section, section_source
        elif not is_bullet:
            section = section_source = None
        if category is None:
            continue
        if category == "required" and (_ALTERNATIVE.search(folded) or ("/" in quote and len(keys) > 1)):
            continue
        for key in keys & requested.keys():
            candidates.setdefault(key, {}).setdefault(category, {
                **record, "status": category, "category_source": category_source,
            })
    records = {key: next(iter(candidates[key].values())) for key in requested
               if key in candidates and len(candidates[key]) == 1}
    return {
        "required_skills": [skill for skill in labels if records.get(normalize_skill(skill), {}).get("status") == "required"],
        "preferred_skills": [skill for skill in labels if records.get(normalize_skill(skill), {}).get("status") == "preferred"],
        "requirement_sources": records,
        "grounding_summary": _summary(labels, records),
    }
