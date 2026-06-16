from __future__ import annotations

from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.db import get_db
from app.models import DriveContentIndex, GoogleConnection, Organization, User
from app.schemas import AIAction, AICitation, AIChatRequest, AIChatResponse
from app.services.ai_drive import count_drive_type, format_drive_datetime, owner_label, search_drive_for_ai
from app.services.audit import write_audit
from app.services.content_intelligence import (
    extractive_answer,
    index_drive_file,
    ledger_semantic_search,
    parse_smart_query,
)
from app.services.google import GoogleDriveAPIError, search_drive_files
from app.services.multilingual import detect_language

router = APIRouter(prefix="/ai", tags=["ai-assistant"])
CONTENT_SCOPE = "https://www.googleapis.com/auth/drive.readonly"


def _branding(org: Organization | None) -> dict:
    return ((org.settings if org else {}) or {}).get("branding") or {}


def _answer(
    language: str,
    english: str,
    hindi: str,
    hinglish: str,
    marathi: str | None = None,
    sanskrit: str | None = None,
) -> str:
    if language == "hindi":
        return hindi
    if language == "hinglish":
        return hinglish
    if language == "marathi":
        return marathi or hindi
    if language == "sanskrit":
        return sanskrit or hindi
    return english


def _connection(db: Session, user: User) -> GoogleConnection | None:
    return db.query(GoogleConnection).filter(GoogleConnection.user_id == user.id).one_or_none()


def _examples(language: str) -> tuple[str, list[str]]:
    suggestions = [
        "Miya Nasruddin ka video khojo",
        "Kabir ke dohe ki PDF me kya likha hai?",
        "July 2025 ka sara data dikhao",
        "July 2025 ka data Excel me download karo",
        "Class 8 Hindi chapter ke files dikhao",
        "Drive me subject-wise analytics batao",
    ]
    return _answer(
        language,
        "Ask naturally. I understand English, Hindi, Hinglish, Marathi and Sanskrit, including Roman-script Hindi. I can interpret dates, file types, subjects, topics, chapters, ownership and download requests.",
        "स्वाभाविक भाषा में पूछें। मैं अंग्रेज़ी, हिंदी, हिंग्लिश, मराठी और संस्कृत के साथ रोमन लिपि में लिखी हिंदी भी समझता हूँ। मैं तारीख, फ़ाइल प्रकार, विषय, टॉपिक, अध्याय, मालिक और डाउनलोड अनुरोध समझ सकता हूँ।",
        "Naturally poochhiye. Main English, Hindi, Hinglish, Marathi aur Sanskrit ke saath Roman Hindi bhi samajhta hoon. Date, file type, subject, topic, chapter, owner aur download request samajh sakta hoon.",
    ), suggestions


def _search_with_plan(db: Session, connection: GoogleConnection, plan, limit: int = 12) -> list[dict]:
    query = plan.query
    # Keep the proven multilingual Drive search path for ordinary requests.
    # This also preserves compatibility for integrations that patch this helper.
    if not plan.created_after and not plan.created_before:
        files = search_drive_for_ai(db, connection, query=query, file_type=plan.file_type, page_size=limit)
        if files:
            return files
    try:
        result = search_drive_files(
            db,
            connection,
            query=query,
            search_mode="name_or_text",
            file_type=plan.file_type,
            created_after=plan.created_after,
            created_before=plan.created_before,
            page_size=limit,
            sort_by="created_desc",
            record_results=True,
        )
        files = result["files"]
    except GoogleDriveAPIError:
        files = []
    if files:
        return files
    return ledger_semantic_search(
        db,
        connection,
        query=query,
        file_type=plan.file_type,
        created_after=plan.created_after,
        created_before=plan.created_before,
        limit=limit,
    )


def _result_summary(language: str, files: list[dict], plan) -> str:
    if not files:
        return _answer(
            language,
            "I could not find a reliable match in your permitted Drive. I searched Roman text, Devanagari/transliteration variants, metadata, subject/topic labels and the requested date range.",
            "आपके अनुमति प्राप्त Drive में विश्वसनीय परिणाम नहीं मिला। मैंने रोमन टेक्स्ट, देवनागरी/लिप्यंतरण रूप, मेटाडेटा, विषय/टॉपिक और माँगी गई तारीख सीमा में खोज की।",
            "Aapke permitted Drive mein reliable match nahi mila. Maine Roman text, Devanagari/transliteration variants, metadata, subject/topic aur requested date range mein search kiya.",
        )
    names = ", ".join(str(item.get("name") or "Unnamed") for item in files[:4])
    date_note = ""
    if plan.created_after and plan.created_before:
        date_note = f" ({plan.created_after.strftime('%B %Y')})"
    return _answer(
        language,
        f"I found {len(files)} matching items{date_note}. Top results: {names}.",
        f"मुझे {len(files)} मिलते हुए आइटम मिले{date_note}। प्रमुख परिणाम: {names}।",
        f"Mujhe {len(files)} matching items mile{date_note}. Top results: {names}.",
    )


def _export_url(plan) -> str:
    params: dict[str, str] = {
        "format": plan.export_format or "xlsx",
        "search_mode": "name_or_text",
        "file_type": plan.file_type,
        "sort_by": "created_desc",
        "shared_with_me": "false",
        "owned_by_me": "false",
        "include_trashed": "false",
    }
    if plan.query:
        params["query"] = plan.query
    if plan.created_after:
        params["created_after"] = plan.created_after.isoformat().replace("+00:00", "Z")
    if plan.created_before:
        params["created_before"] = plan.created_before.isoformat().replace("+00:00", "Z")
    return f"/api/v1/google/export?{urlencode(params)}"


@router.post("/chat", response_model=AIChatResponse)
def chat(
    payload: AIChatRequest,
    request: Request,
    user: User = Depends(require_permission("ai.chat")),
    db: Session = Depends(get_db),
) -> AIChatResponse:
    message = payload.message.strip()
    normalized = message.casefold()
    language = detect_language(message)
    plan = parse_smart_query(message)
    org = db.get(Organization, user.organization_id)
    branding = _branding(org)
    creator = branding.get("product_creator") or "Sagar Kerhalkar"
    app_name = branding.get("app_name") or "Next Toppers AI Workspace"
    profile = user.personal_ai_profile or {}
    connection = _connection(db, user)

    source = "universal"
    results: list[dict] = []
    citations: list[dict] = []
    action = AIAction()
    suggestions: list[str] = []
    total_matches: int | None = None
    data_freshness: str | None = None

    greeting_patterns = ("hi", "hello", "hey", "namaste", "नमस्ते", "नमस्कार")
    name_patterns = ("what is my name", "who am i", "mera naam", "मेरा नाम", "main kaun", "मैं कौन")
    idea_patterns = ("whose idea", "who created this idea", "kiska idea", "idea kiska", "किसका आइडिया")
    about_patterns = ("tell me about myself", "about me", "mere bare", "मेरे बारे", "meri information")
    example_patterns = ("example", "examples", "kya search", "क्या खोज", "help", "madad", "मदद")

    try:
        if normalized in greeting_patterns or any(normalized.startswith(f"{term} ") for term in greeting_patterns):
            answer = _answer(language, f"Hello {user.full_name}. What would you like to find or understand in Drive?", f"नमस्ते {user.full_name}। Drive में क्या खोजना या समझना है?", f"Namaste {user.full_name}. Drive mein kya khojna ya samajhna hai?")
        elif any(term in normalized for term in name_patterns):
            source = "user_profile"
            answer = _answer(language, f"Your name is {user.full_name}.", f"आपका नाम {user.full_name} है।", f"Aapka naam {user.full_name} hai.")
        elif any(term in normalized for term in idea_patterns):
            source = "product_attribution"
            answer = _answer(language, f"The idea and product vision for {app_name} are attributed to {creator}.", f"{app_name} के विचार और उत्पाद विज़न का श्रेय {creator} को है।", f"{app_name} ka idea aur product vision {creator} ko attributed hai.")
        elif any(term in normalized for term in about_patterns):
            source = "user_profile"
            facts = "; ".join((profile.get("approved_facts") or [])[:8])
            answer = _answer(language, f"You are {user.full_name}, signed in as {user.email}. {facts}", f"आप {user.full_name} हैं और {user.email} से साइन इन हैं। {facts}", f"Aap {user.full_name} hain aur {user.email} se sign in hain. {facts}")
        elif any(term in normalized for term in example_patterns):
            answer, suggestions = _examples(language)
        elif connection is None:
            answer = _answer(language, "Connect Google Drive once from Overview, then ask again.", "Overview से Google Drive एक बार कनेक्ट करें, फिर पूछें।", "Overview se Google Drive ek baar connect kijiye, phir poochhiye.")
        else:
            source = "drive_metadata"
            if plan.action == "export":
                results = ledger_semantic_search(
                    db, connection, query=plan.query, file_type=plan.file_type,
                    created_after=plan.created_after, created_before=plan.created_before, limit=25,
                )
            elif not (plan.action == "count" and plan.file_type != "all" and not plan.query and not plan.created_after):
                results = _search_with_plan(db, connection, plan, limit=12)

            if plan.action == "export":
                answer = _result_summary(language, results, plan) + " " + _answer(language, "Your filtered report is ready to download.", "आपकी फ़िल्टर की गई रिपोर्ट डाउनलोड के लिए तैयार है।", "Aapki filtered report download ke liye ready hai.")
                action = AIAction(type="download", label=f"Download {(plan.export_format or 'xlsx').upper()}", url=_export_url(plan), format=plan.export_format or "xlsx")
            elif plan.action == "owner":
                if results:
                    first = results[0]
                    answer = _answer(language, f"The closest match is “{first.get('name')}”. Owner: {owner_label(first)}. Created/uploaded: {format_drive_datetime(first.get('createdTime'))}.", f"सबसे नज़दीकी परिणाम “{first.get('name')}” है। मालिक: {owner_label(first)}। बनाई/अपलोड तारीख: {format_drive_datetime(first.get('createdTime'))}।", f"Closest match “{first.get('name')}” hai. Owner: {owner_label(first)}. Created/uploaded: {format_drive_datetime(first.get('createdTime'))}.")
                else:
                    answer = _result_summary(language, results, plan)
            elif plan.action == "count":
                if plan.file_type != "all" and not plan.created_after:
                    total_matches, data_freshness = count_drive_type(db, connection, plan.file_type)
                else:
                    total_matches = len(results)
                answer = _answer(language, f"I found {total_matches} matching items in the current result set.", f"वर्तमान परिणामों में {total_matches} मिलते हुए आइटम हैं।", f"Current result set mein {total_matches} matching items hain.")
            elif plan.asks_for_content:
                if CONTENT_SCOPE not in (connection.scopes or []):
                    source = "drive_content_pending"
                    answer = _answer(
                        language,
                        "I found the files, but the saved Google permission is metadata-only. Reconnect once to add read-only content access; after that the app will reuse the permission and will not ask repeatedly.",
                        "फ़ाइलें मिल गईं, लेकिन वर्तमान Google अनुमति केवल मेटाडेटा के लिए है। कंटेंट पढ़ने की read-only अनुमति जोड़ने के लिए एक बार Reconnect करें; उसके बाद बार-बार अनुमति नहीं माँगी जाएगी।",
                        "Files mil gaye, lekin current Google permission metadata-only hai. Content read-only permission add karne ke liye ek baar Reconnect kijiye; uske baad baar-baar permission nahi poochhi jayegi.",
                    )
                    action = AIAction(type="scope_upgrade", label="Reconnect once for content access", url="/api/v1/google/authorization-url?force_consent=true")
                else:
                    indexes: list[DriveContentIndex] = []
                    for item in results[:3]:
                        index = index_drive_file(db, connection, item)
                        if index.status == "indexed":
                            indexes.append(index)
                    if indexes:
                        extracted, citation_rows = extractive_answer(indexes, message)
                        source = "drive_metadata"
                        citations = citation_rows
                        answer = _answer(language, f"Based on the indexed Drive content:\n\n{extracted}", f"इंडेक्स किए गए Drive कंटेंट के आधार पर:\n\n{extracted}", f"Indexed Drive content ke basis par:\n\n{extracted}")
                    else:
                        answer = _answer(language, "The matching files could not be indexed. Scanned PDFs need OCR and audio/video need a transcript or transcription engine.", "मिलती हुई फ़ाइलें इंडेक्स नहीं हो सकीं। स्कैन PDF के लिए OCR और ऑडियो/वीडियो के लिए ट्रांसक्रिप्ट या ट्रांसक्रिप्शन इंजन चाहिए।", "Matching files index nahi ho sake. Scanned PDF ke liye OCR aur audio/video ke liye transcript ya transcription engine chahiye.")
                        action = AIAction(type="index_content", label="Open content indexing", url="/api/v1/intelligence/status")
            else:
                answer = _result_summary(language, results, plan)

    except (GoogleDriveAPIError, RuntimeError, httpx.HTTPError, ValueError) as exc:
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
        details={"language": language, "source": source, "message_length": len(message), "content_stored": False, "result_count": len(results), "query_plan": plan.as_dict()},
        request=request,
    )
    db.commit()
    return AIChatResponse(
        answer=answer,
        language=language,
        source=source,
        results=results,
        total_matches=total_matches,
        suggestions=suggestions,
        data_freshness=data_freshness,
        query_plan=plan.as_dict(),
        citations=[AICitation(**row) for row in citations],
        action=action,
    )
