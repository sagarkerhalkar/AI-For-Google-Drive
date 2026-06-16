from app.services.multilingual import (
    attach_semantic_metadata,
    classify_drive_item,
    detect_language,
    expand_search_phrases,
)


def test_detects_supported_languages_and_mixed_input() -> None:
    assert detect_language("मुझे कबीर के दोहे चाहिए") == "hindi"
    assert detect_language("mujhe kabir ke dohe ki pdf chahiye") == "hinglish"
    assert detect_language("मला मराठी कविता दाखवा") == "marathi"
    assert detect_language("संस्कृत श्लोकाः दर्शय") == "sanskrit"
    assert detect_language("show physics videos") == "english"


def test_expands_cross_script_search_variants() -> None:
    phrases = expand_search_phrases("miya nasruddin")
    normalized = " | ".join(phrases).casefold()
    assert "nasruddin" in normalized
    assert "नसरुद्दीन" in normalized

    kabir = " | ".join(expand_search_phrases("kabir dohe")).casefold()
    assert "कबीर" in kabir
    assert "दोहे" in kabir


def test_classifies_subject_topic_grade_and_language() -> None:
    labels = classify_drive_item(
        {"name": "Class 8 Hindi Kabir ke Dohe Chapter 4.pdf", "mimeType": "application/pdf"},
        query="मुझे कबीर के दोहे चाहिए",
    )
    assert labels.category == "Education"
    assert labels.subject == "Hindi"
    assert labels.topic == "Kabir ke Dohe"
    assert labels.grade == "Class 8"
    assert labels.language in {"English", "Hindi", "Hinglish"}


def test_attaches_semantic_metadata_without_losing_drive_fields() -> None:
    files = [{"id": "1", "name": "संस्कृत श्लोक कक्षा 7.pdf", "mimeType": "application/pdf"}]
    enriched = attach_semantic_metadata(files, query="संस्कृत पाठ")
    assert enriched[0]["id"] == "1"
    assert enriched[0]["aiMetadata"]["category"] == "Education"
    assert enriched[0]["aiMetadata"]["subject"] == "Sanskrit"
    assert enriched[0]["aiMetadata"]["grade"] == "Class 7"
    assert "Sanskrit" in enriched[0]["aiMetadata"]["tags"]
