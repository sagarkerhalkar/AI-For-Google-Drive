from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import unicodedata


SUPPORTED_LANGUAGES = ("english", "hindi", "hinglish", "marathi", "sanskrit")

# Language markers are deliberately conservative. Hindi is the fallback for
# Devanagari text unless Marathi or Sanskrit vocabulary is clearly present.
MARATHI_MARKERS = {
    "आहे", "आहेत", "मला", "माझे", "माझी", "माझ्या", "दाखवा", "शोधा", "कोणाचा",
    "किती", "मराठी", "मध्ये", "सांगा", "पाहिजे", "व्हिडिओ", "चित्रे", "फाईल",
}
SANSKRIT_MARKERS = {
    "संस्कृत", "श्लोक", "श्लोकाः", "सुभाषित", "सुभाषितानि", "काव्यम्", "पाठम्",
    "अस्ति", "सन्ति", "भवति", "किम्", "कस्य", "अन्वेषय", "दर्शय", "वद", "मम",
    "भवान्", "भवतः", "विद्यालयः", "अध्यायः", "व्याकरणम्",
}
HINGLISH_MARKERS = {
    "mujhe", "mughe", "mera", "meri", "naam", "kya", "hai", "batao", "chahiye",
    "dhundo", "dhoondo", "khojo", "dohe", "video", "pdf", "kisne", "kiska", "kaun",
    "main", "hoon", "kitne", "kitni", "owner", "search", "karo", "dikhao", "wala",
}

# Canonical concepts and multilingual spellings. These are not internet
# translations; they are controlled query aliases used to find files whose
# titles are written in another supported language or transliteration.
CONCEPT_ALIASES: dict[str, tuple[str, ...]] = {
    "hindi": ("hindi", "हिंदी", "हिन्दी", "hindee"),
    "sanskrit": ("sanskrit", "sanskrut", "संस्कृत", "संस्कृतम्"),
    "marathi": ("marathi", "मराठी"),
    "english": ("english", "अंग्रेजी", "अंग्रेज़ी", "इंग्रजी"),
    "mathematics": ("mathematics", "math", "maths", "गणित", "गणितम्"),
    "science": ("science", "विज्ञान", "विज्ञानम्"),
    "physics": ("physics", "भौतिक विज्ञान", "भौतिकशास्त्र", "भौतिकशास्त्रम्"),
    "chemistry": ("chemistry", "रसायन विज्ञान", "रसायनशास्त्र", "रसायनशास्त्रम्"),
    "biology": ("biology", "जीव विज्ञान", "जीवविज्ञान", "जीवशास्त्र"),
    "social science": ("social science", "social studies", "सामाजिक विज्ञान", "समाजशास्त्र"),
    "history": ("history", "इतिहास"),
    "geography": ("geography", "भूगोल"),
    "civics": ("civics", "नागरिक शास्त्र", "नागरिकशास्त्र"),
    "economics": ("economics", "अर्थशास्त्र", "अर्थशास्त्रम्"),
    "accountancy": ("accountancy", "accounts", "accounting", "लेखाशास्त्र", "अकाउंट्स"),
    "business studies": ("business studies", "business study", "व्यवसाय अध्ययन", "व्यापार अध्ययन"),
    "computer science": ("computer science", "computer", "कंप्यूटर", "संगणक", "संगणकशास्त्र"),
    "kabir": ("kabir", "कबीर", "कबीरदास", "kabirdas"),
    "doha": ("doha", "dohe", "दोहे", "दोहा", "दोहावली"),
    "miya nasruddin": (
        "miya nasruddin", "miyan nasruddin", "mulla nasruddin", "nasruddin",
        "मियाँ नसरुद्दीन", "मियां नसरुद्दीन", "मिया नसरुद्दीन", "मुल्ला नसरुद्दीन",
    ),
    "poem": ("poem", "poetry", "कविता", "काव्य", "काव्यम्"),
    "story": ("story", "कहानी", "कथा", "गोष्ट", "कथा:"),
    "grammar": ("grammar", "व्याकरण", "व्याकरणम्"),
    "chapter": ("chapter", "lesson", "अध्याय", "पाठ", "धडा", "अध्यायः", "पाठम्"),
    "electricity": ("electricity", "current electricity", "विद्युत", "बिजली", "वीज"),
}

# Category/subject recognition uses the same controlled aliases.
SUBJECT_CONCEPTS = {
    "Hindi": ("hindi",),
    "Sanskrit": ("sanskrit",),
    "Marathi": ("marathi",),
    "English": ("english",),
    "Mathematics": ("mathematics",),
    "Science": ("science",),
    "Physics": ("physics",),
    "Chemistry": ("chemistry",),
    "Biology": ("biology",),
    "Social Science": ("social science",),
    "History": ("history",),
    "Geography": ("geography",),
    "Civics": ("civics",),
    "Economics": ("economics",),
    "Accountancy": ("accountancy",),
    "Business Studies": ("business studies",),
    "Computer Science": ("computer science",),
}

TOPIC_CONCEPTS = {
    "Kabir": ("kabir",),
    "Dohe": ("doha",),
    "Miya Nasruddin": ("miya nasruddin",),
    "Poetry": ("poem",),
    "Story": ("story",),
    "Grammar": ("grammar",),
    "Electricity": ("electricity",),
}

GENERIC_WORDS = {
    "class", "chapter", "lesson", "part", "volume", "book", "notes", "note", "worksheet",
    "video", "audio", "image", "photo", "pdf", "doc", "document", "sheet", "slides",
    "file", "files", "folder", "drive", "new", "final", "copy", "updated", "revision",
    "कक्षा", "अध्याय", "पाठ", "भाग", "पुस्तक", "नोट्स", "वीडियो", "पीडीएफ", "फाइल",
    "वर्ग", "धडा", "टिपा", "चित्र", "श्लोक", "संस्कृत", "हिंदी", "हिन्दी", "मराठी",
}


@dataclass(frozen=True)
class SemanticLabels:
    category: str
    subject: str | None
    topic: str | None
    subtopic: str | None
    language: str
    grade: str | None
    tags: tuple[str, ...]

    def as_dict(self) -> dict:
        return {
            "category": self.category,
            "subject": self.subject,
            "topic": self.topic,
            "subtopic": self.subtopic,
            "language": self.language,
            "grade": self.grade,
            "tags": list(self.tags),
        }


def normalize_unicode(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().strip().split())


def detect_language(message: str) -> str:
    normalized = normalize_unicode(message)
    if normalized in {"hindi", "हिंदी", "हिन्दी"} or "hindi me" in normalized:
        return "hindi"
    if normalized in {"marathi", "मराठी"} or "marathi madhe" in normalized:
        return "marathi"
    if normalized in {"sanskrit", "संस्कृत", "संस्कृतम्"} or "sanskrit me" in normalized:
        return "sanskrit"
    devanagari_words = set(re.findall(r"[\u0900-\u097F]+", normalized))
    if devanagari_words:
        sanskrit_score = len(devanagari_words & SANSKRIT_MARKERS)
        marathi_score = len(devanagari_words & MARATHI_MARKERS)
        if sanskrit_score > marathi_score and sanskrit_score > 0:
            return "sanskrit"
        if marathi_score > sanskrit_score and marathi_score > 0:
            return "marathi"
        return "hindi"
    latin_words = set(re.findall(r"[a-z]+", normalized))
    if len(latin_words & HINGLISH_MARKERS) >= 2:
        return "hinglish"
    return "english"


def _contains_alias(text: str, canonical: str) -> bool:
    normalized = normalize_unicode(text)
    return any(normalize_unicode(alias) in normalized for alias in CONCEPT_ALIASES.get(canonical, (canonical,)))


def canonical_concepts(text: str) -> list[str]:
    return [canonical for canonical in CONCEPT_ALIASES if _contains_alias(text, canonical)]


def _dedupe(values: list[str], maximum: int) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for value in values:
        normalized = normalize_unicode(value)
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        output.append(value.strip())
        if len(output) >= maximum:
            break
    return output


def expand_search_phrases(query: str, *, maximum: int = 8) -> list[str]:
    """Return safe multilingual Drive search variants.

    Each phrase is used as a separate Drive query. This is important because
    Google Drive's query grammar does not provide linguistic stemming or
    translation. The controlled expansion lets a Hinglish request find Hindi,
    Marathi, Sanskrit, and English file titles without broad internet search.
    """
    normalized = normalize_unicode(query)
    if not normalized:
        return []

    concepts = canonical_concepts(normalized)
    phrases: list[str] = [query.strip()]

    # Add complete aliases for explicit named concepts such as Kabir/dohe and
    # Miya Nasruddin. Combining concept aliases gives high-value cross-script
    # phrases while keeping request count bounded.
    if len(concepts) >= 2:
        first_aliases = CONCEPT_ALIASES[concepts[0]][:4]
        second_aliases = CONCEPT_ALIASES[concepts[1]][:4]
        for first, second in zip(first_aliases, second_aliases):
            phrases.append(f"{first} {second}")
    for concept in concepts:
        phrases.extend(CONCEPT_ALIASES[concept])

    # Common proper-name transliterations that are often stored differently.
    collapsed = re.sub(r"[^\w\u0900-\u097F]+", " ", normalized).strip()
    if collapsed:
        phrases.append(collapsed)

    return _dedupe(phrases, maximum)


def _grade_from_text(text: str) -> str | None:
    normalized = normalize_unicode(text)
    patterns = (
        r"\bclass\s*[-:]?\s*(1[0-2]|[1-9])\b",
        r"\bgrade\s*[-:]?\s*(1[0-2]|[1-9])\b",
        r"\bstd\s*[-:]?\s*(1[0-2]|[1-9])\b",
        r"कक्षा\s*[-:]?\s*(1[0-2]|[1-9])",
        r"वर्ग\s*[-:]?\s*(1[0-2]|[1-9])",
    )
    for pattern in patterns:
        match = re.search(pattern, normalized, flags=re.IGNORECASE)
        if match:
            return f"Class {match.group(1)}"
    return None


def _display_language(text: str) -> str:
    language = detect_language(text)
    return {
        "english": "English",
        "hindi": "Hindi",
        "hinglish": "Hinglish",
        "marathi": "Marathi",
        "sanskrit": "Sanskrit",
    }[language]


def _subject_from_text(text: str) -> str | None:
    # Specific subjects should win over broad Science/Social Science.
    priority = [
        "Physics", "Chemistry", "Biology", "History", "Geography", "Civics",
        "Accountancy", "Business Studies", "Economics", "Computer Science",
        "Hindi", "Sanskrit", "Marathi", "English", "Mathematics", "Social Science", "Science",
    ]
    for display in priority:
        if any(_contains_alias(text, canonical) for canonical in SUBJECT_CONCEPTS[display]):
            return display
    return None


def _topic_from_text(text: str) -> str | None:
    matches = [
        display
        for display, concepts in TOPIC_CONCEPTS.items()
        if any(_contains_alias(text, canonical) for canonical in concepts)
    ]
    if not matches:
        return None
    # Kabir + Dohe should appear as one useful topic.
    if "Kabir" in matches and "Dohe" in matches:
        return "Kabir ke Dohe"
    return " · ".join(matches[:2])


def _subtopic_from_name(name: str, subject: str | None, topic: str | None) -> str | None:
    stem = Path(name).stem
    normalized = re.sub(r"[_|]+", " ", stem)
    normalized = re.sub(r"[-–—]+", " ", normalized)
    tokens = re.findall(r"[^\W_]+", normalized, flags=re.UNICODE)
    filtered: list[str] = []
    ignored = {word.casefold() for word in GENERIC_WORDS}
    for token in tokens:
        if token.casefold() in ignored or token.isdigit():
            continue
        if subject and token.casefold() in subject.casefold().split():
            continue
        if topic and token.casefold() in topic.casefold().split():
            continue
        filtered.append(token)
    value = " ".join(filtered[:8]).strip()
    return value or None


def classify_drive_item(item: dict, *, query: str = "") -> SemanticLabels:
    name = str(item.get("name") or "")
    combined = f"{name} {query}".strip()
    subject = _subject_from_text(combined)
    topic = _topic_from_text(combined)
    grade = _grade_from_text(combined)
    mime_type = str(item.get("mimeType") or "")

    if subject or grade or topic:
        category = "Education"
    elif mime_type.startswith(("video/", "audio/", "image/")):
        category = "Media"
    elif "folder" in mime_type:
        category = "Folder"
    else:
        category = "Documents"

    language = _display_language(name or query)
    subtopic = _subtopic_from_name(name, subject, topic)
    tags = _dedupe(
        [value for value in (category, subject, topic, grade, language, subtopic) if value],
        maximum=8,
    )
    return SemanticLabels(
        category=category,
        subject=subject,
        topic=topic,
        subtopic=subtopic,
        language=language,
        grade=grade,
        tags=tuple(tags),
    )


def attach_semantic_metadata(files: list[dict], *, query: str = "") -> list[dict]:
    enriched: list[dict] = []
    for item in files:
        labels = classify_drive_item(item, query=query)
        enriched.append({**item, "aiMetadata": labels.as_dict()})
    return enriched
