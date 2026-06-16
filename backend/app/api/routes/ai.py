from __future__ import annotations

import re

import httpx
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.db import get_db
from app.models import GoogleConnection, Organization, User
from app.schemas import AIChatRequest, AIChatResponse
from app.services.ai_drive import (
    count_drive_type,
    format_drive_datetime,
    owner_label,
    parse_drive_intent,
    choose_closest,
    search_drive_for_ai,
)
from app.services.audit import write_audit
from app.services.google import GoogleDriveAPIError

router = APIRouter(prefix="/ai", tags=["ai-assistant"])

HINGLISH_MARKERS = {
    "mujhe", "mughe", "mera", "meri", "naam", "kya", "hai", "batao", "chahiye",
    "dhundo", "dhoondo", "khojo", "dohe", "video", "pdf", "kisne", "kiska", "kaun",
    "main", "hoon", "kitne", "kitni", "owner", "search", "karo",
}


def detect_language(message: str) -> str:
    if re.search(r"[\u0900-\u097F]", message):
        return "hindi"
    words = set(re.findall(r"[a-zA-Z]+", message.lower()))
    if len(words & HINGLISH_MARKERS) >= 2:
        return "hinglish"
    return "english"


def _branding(org: Organization | None) -> dict:
    return ((org.settings if org else {}) or {}).get("branding") or {}


def _answer(language: str, english: str, hindi: str, hinglish: str) -> str:
    if language == "hindi":
        return hindi
    if language == "hinglish":
        return hinglish
    return english


def _connection(db: Session, user: User) -> GoogleConnection | None:
    return db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).one_or_none()


def _file_type_label(file_type: str, language: str) -> str:
    labels = {
        "video": ("videos", "वीडियो", "videos"),
        "image": ("images", "इमेज", "images"),
        "pdf": ("PDF files", "PDF फ़ाइलें", "PDF files"),
        "document": ("documents", "दस्तावेज़", "documents"),
        "sheet": ("sheets", "शीट", "sheets"),
        "presentation": ("presentations", "प्रेज़ेंटेशन", "presentations"),
        "audio": ("audio files", "ऑडियो फ़ाइलें", "audio files"),
        "folder": ("folders", "फ़ोल्डर", "folders"),
        "all": ("items", "आइटम", "items"),
    }
    english, hindi, hinglish = labels.get(file_type, labels["all"])
    return _answer(language, english, hindi, hinglish)


def _drive_examples(language: str) -> tuple[str, list[str]]:
    suggestions = [
        "Miya Nasruddin ka video khojo",
        "Drive me total kitne videos hain?",
        "TAPU mam ki images dikhao",
        "Accounts Dissolution of Partnership Firm.mp4 ka owner kaun hai?",
        "Show PDFs created this week",
        "Mujhe Kabir ke dohe ki PDF chahiye",
    ]
    answer = _answer(
        language,
        "You can ask me to find files by name and type, count videos/images/PDFs, identify an owner, show created/uploaded dates, or open matching Drive items. Try one of the examples below.",
        "आप मुझसे नाम और प्रकार के आधार पर फ़ाइल खोजने, वीडियो/इमेज/PDF की संख्या बताने, मालिक पहचानने, बनाई/अपलोड तारीख दिखाने या मिलती हुई Drive फ़ाइल खोलने के लिए कह सकते हैं। नीचे दिए उदाहरण आज़माएँ।",
        "Aap mujhe file name/type se search, total video-image-PDF count, owner, created/uploaded date aur matching Drive item open karne ke liye bol sakte hain. Neeche examples try kijiye.",
    )
    return answer, suggestions


def _format_search_answer(language: str, query: str, file_type: str, files: list[dict], asks_for_content: bool) -> str:
    type_label = _file_type_label(file_type, language)
    if not files:
        return _answer(
            language,
            f"I could not find matching {type_label} for “{query or 'your request'}” in your permitted Drive. Try fewer words, a different spelling, or Name only search.",
            f"आपके अनुमति प्राप्त Drive में “{query or 'आपके अनुरोध'}” से मिलती हुई {type_label} नहीं मिली। कम शब्द, दूसरी वर्तनी या केवल नाम वाली खोज आज़माएँ।",
            f"Aapke permitted Drive mein “{query or 'aapki request'}” ke matching {type_label} nahi mile. Kam words, alag spelling ya Name only search try kijiye.",
        )

    names = ", ".join(item.get("name") or "Unnamed" for item in files[:3])
    base = _answer(
        language,
        f"I found {len(files)} matching {type_label}. Top matches: {names}.",
        f"मुझे {len(files)} मिलती हुई {type_label} मिलीं। प्रमुख परिणाम: {names}।",
        f"Mujhe {len(files)} matching {type_label} mile. Top results: {names}.",
    )
    if asks_for_content:
        base += " " + _answer(
            language,
            "I can identify and open the files now, but reading their contents and giving page/timestamp summaries requires the next content-access release.",
            "मैं अभी फ़ाइल पहचानकर खोल सकता हूँ, लेकिन उसका पूरा कंटेंट पढ़कर पेज/टाइमस्टैम्प सहित सारांश अगले कंटेंट-एक्सेस रिलीज़ में उपलब्ध होगा।",
            "Main abhi file identify aur open kar sakta hoon, lekin content padhkar page/timestamp summary next content-access release mein milega.",
        )
    return base


@router.post("/chat", response_model=AIChatResponse)
def chat(
    payload: AIChatRequest,
    request: Request,
    user: User = Depends(require_permission("ai.chat")),
    db: Session = Depends(get_db),
) -> AIChatResponse:
    message = payload.message.strip()
    normalized = message.lower()
    language = detect_language(message)
    org = db.get(Organization, user.organization_id)
    branding = _branding(org)
    creator = branding.get("product_creator") or "Sagar Kerhalkar"
    app_name = branding.get("app_name") or "Next Toppers AI Workspace"
    profile = user.personal_ai_profile or {}

    greeting_patterns = ("hi", "hello", "hey", "namaste", "नमस्ते", "नमस्कार")
    name_patterns = ("what is my name", "who am i", "mera naam", "मेरा नाम", "main kaun", "मैं कौन")
    idea_patterns = ("whose idea", "who created this idea", "kiska idea", "idea kiska", "idea kiski", "किसका विचार", "किसका आइडिया")
    about_patterns = ("tell me about myself", "about me", "mere bare", "मेरे बारे", "meri information", "मेरी जानकारी")
    capability_patterns = ("what can you do", "help", "kya kar sakte", "क्या कर सकते", "madad", "मदद")

    source = "universal"
    next_capability = None
    results: list[dict] = []
    total_matches: int | None = None
    suggestions: list[str] = []
    data_freshness: str | None = None

    intent = parse_drive_intent(message)
    connection = _connection(db, user)

    try:
        if intent.kind == "examples":
            answer, suggestions = _drive_examples(language)
        elif intent.kind in {"search", "count", "owner"}:
            source = "drive_metadata"
            if connection is None:
                answer = _answer(
                    language,
                    "Connect Google Drive once from Overview, then ask again.",
                    "Overview से Google Drive को एक बार कनेक्ट करें, फिर दोबारा पूछें।",
                    "Overview se Google Drive ek baar connect kijiye, phir dobara poochhiye.",
                )
            elif intent.kind == "count":
                total_matches, data_freshness = count_drive_type(db, connection, intent.file_type)
                label = _file_type_label(intent.file_type, language)
                answer = _answer(
                    language,
                    f"Your permitted Drive currently contains {total_matches} active {label}. {data_freshness}.",
                    f"आपके अनुमति प्राप्त Drive में अभी {total_matches} सक्रिय {label} हैं। डेटा स्थिति: {data_freshness}।",
                    f"Aapke permitted Drive mein abhi {total_matches} active {label} hain. Data status: {data_freshness}.",
                )
            elif intent.kind == "owner":
                found = search_drive_for_ai(db, connection, query=intent.query, file_type=intent.file_type, page_size=10)
                results = choose_closest(found, intent.query)
                if results:
                    first = results[0]
                    owner = owner_label(first)
                    answer = _answer(
                        language,
                        f"The closest match is “{first.get('name')}”. Owner: {owner}. Created/uploaded: {format_drive_datetime(first.get('createdTime'))}.",
                        f"सबसे नज़दीकी परिणाम “{first.get('name')}” है। मालिक: {owner}। बनाई/अपलोड तारीख: {format_drive_datetime(first.get('createdTime'))}।",
                        f"Closest match “{first.get('name')}” hai. Owner: {owner}. Created/uploaded: {format_drive_datetime(first.get('createdTime'))}.",
                    )
                else:
                    answer = _format_search_answer(language, intent.query, intent.file_type, [], False)
            else:
                results = search_drive_for_ai(
                    db,
                    connection,
                    query=intent.query,
                    file_type=intent.file_type,
                    page_size=8,
                )
                answer = _format_search_answer(language, intent.query, intent.file_type, results, intent.asks_for_content)
                if intent.asks_for_content:
                    source = "drive_content_pending"
                    next_capability = "v0.4.0 permission-aware content extraction and page/timestamp summaries"
        elif normalized in greeting_patterns or any(normalized.startswith(f"{term} ") for term in greeting_patterns):
            answer = _answer(
                language,
                f"Hello {user.full_name}. I am your permission-aware workspace assistant. How can I help with your Drive today?",
                f"नमस्ते {user.full_name}। मैं आपका अनुमति-आधारित वर्कस्पेस सहायक हूँ। आज आपके Drive में क्या ढूँढना है?",
                f"Namaste {user.full_name}. Main aapka permission-aware workspace assistant hoon. Aaj Drive mein kya dhoondhna hai?",
            )
        elif any(term in normalized for term in name_patterns):
            source = "user_profile"
            answer = _answer(language, f"Your name is {user.full_name}.", f"आपका नाम {user.full_name} है।", f"Aapka naam {user.full_name} hai.")
        elif any(term in normalized for term in idea_patterns):
            source = "product_attribution"
            answer = _answer(
                language,
                f"The product idea and vision for {app_name} are attributed to {creator}.",
                f"{app_name} के उत्पाद विचार और विज़न का श्रेय {creator} को दिया गया है।",
                f"{app_name} ka product idea aur vision {creator} ko attributed hai.",
            )
        elif any(term in normalized for term in about_patterns):
            source = "user_profile"
            facts = profile.get("approved_facts") or []
            role = profile.get("role_title") or user.role.replace("_", " ")
            about = profile.get("about_me")
            fact_text = "; ".join(facts[:8]) if facts else "No additional approved personal facts are saved yet."
            if about:
                fact_text = f"{about} {fact_text}".strip()
            answer = _answer(
                language,
                f"You are {user.full_name}, signed in as {user.email}, with the role {role}. {fact_text}",
                f"आप {user.full_name} हैं। आपका साइन-इन ईमेल {user.email} है और आपकी भूमिका {role} है। {fact_text}",
                f"Aap {user.full_name} hain. Aapka sign-in email {user.email} hai aur role {role} hai. {fact_text}",
            )
        elif any(term in normalized for term in capability_patterns):
            answer, suggestions = _drive_examples(language)
        else:
            answer = _answer(
                language,
                "I can answer universal questions and perform real permission-aware Drive metadata searches. Ask me to find a video, count PDFs, identify a file owner, or show created/uploaded dates.",
                "मैं सामान्य प्रश्नों का उत्तर दे सकता हूँ और वास्तविक अनुमति-आधारित Drive मेटाडेटा खोज कर सकता हूँ। मुझसे वीडियो खोजने, PDF गिनने, फ़ाइल का मालिक बताने या बनाई/अपलोड तारीख दिखाने के लिए कहें।",
                "Main universal questions ka answer aur real permission-aware Drive metadata search kar sakta hoon. Video khojne, PDF count, file owner ya created/uploaded date ke liye poochhiye.",
            )
            suggestions = _drive_examples(language)[1]
    except (GoogleDriveAPIError, RuntimeError, httpx.HTTPError) as exc:
        db.rollback()
        source = "drive_metadata"
        answer = str(exc)

    write_audit(
        db,
        organization_id=user.organization_id,
        actor=user,
        action="ai.chat.responded",
        target_type="ai_assistant",
        target_id=source,
        details={
            "language": language,
            "source": source,
            "message_length": len(message),
            "content_stored": False,
            "result_count": len(results),
            "intent": intent.kind,
        },
        request=request,
    )
    db.commit()
    return AIChatResponse(
        answer=answer,
        language=language,
        source=source,
        next_capability=next_capability,
        results=results,
        total_matches=total_matches,
        suggestions=suggestions,
        data_freshness=data_freshness,
    )
