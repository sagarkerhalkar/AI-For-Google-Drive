from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from difflib import SequenceMatcher
import re

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import DriveItemLedger, GoogleConnection
from app.services.google import fetch_all_drive_files, search_drive_files
from app.services.multilingual import attach_semantic_metadata, expand_search_phrases


FILE_TYPE_MARKERS: dict[str, tuple[str, ...]] = {
    "video": ("video", "videos", "vidio", "वीडियो"),
    "image": ("image", "images", "photo", "photos", "picture", "pic", "फोटो", "इमेज", "तस्वीर"),
    "pdf": ("pdf", "पीडीएफ"),
    "document": ("document", "doc", "docs", "word", "दस्तावेज"),
    "sheet": ("sheet", "sheets", "excel", "csv", "स्प्रेडशीट"),
    "presentation": ("presentation", "ppt", "slides", "स्लाइड"),
    "audio": ("audio", "mp3", "ऑडियो"),
    "folder": ("folder", "folders", "फोल्डर"),
}
COUNT_MARKERS = (
    "how many", "total", "count", "kitne", "kitni", "kitna", "कितने", "कितनी", "कितना", "कुल",
)
OWNER_MARKERS = (
    "owner", "owned by", "who owns", "iska owner", "kiska owner", "owner kon", "owner kaun",
    "मालिक", "किसका है", "किसके नाम",
)
EXAMPLE_MARKERS = (
    "example", "examples", "what can i search", "what can you search", "kya search", "kya dhund",
    "क्या खोज", "उदाहरण",
)
SUMMARY_MARKERS = (
    "summary", "summarise", "summarize", "what is written", "what does it say", "kya likha", "usme kya",
    "batao kya hai", "सारांश", "क्या लिखा", "उसमें क्या",
)
SEARCH_MARKERS = (
    "find", "search", "show", "locate", "dhundo", "dhoondo", "khojo", "dikhao", "batao",
    "ढूंढ", "खोज", "दिखाओ",
)
FILLER_WORDS = {
    "a", "an", "the", "me", "my", "in", "on", "of", "for", "please", "drive", "file", "files",
    "ka", "ki", "ke", "ko", "koi", "mujhe", "mughe", "mera", "meri", "ye", "yah", "hai", "he",
    "hi", "h", "karo", "karna", "do", "de", "chahiye", "chaiye", "mam", "sir", "wali", "wala",
    "मेरे", "मुझे", "का", "की", "के", "को", "है", "में", "से", "वाला", "वाली", "चाहिए",
}


@dataclass(frozen=True)
class DriveAIIntent:
    kind: str
    query: str = ""
    file_type: str = "all"
    asks_for_content: bool = False


def normalize_message(message: str) -> str:
    return " ".join(message.casefold().strip().split())


def detect_file_type(normalized: str) -> str:
    matched = [
        file_type
        for file_type, markers in FILE_TYPE_MARKERS.items()
        if any(re.search(rf"(?<!\w){re.escape(marker)}(?!\w)", normalized) for marker in markers)
    ]
    if len(matched) == 1:
        return matched[0]
    # A request such as “video ya PDF” should search both rather than silently
    # selecting the first type. `all` keeps the metadata query inclusive.
    return "all"


def _contains_any(normalized: str, markers: tuple[str, ...]) -> bool:
    return any(marker in normalized for marker in markers)


def has_file_type_marker(normalized: str) -> bool:
    return any(
        re.search(rf"(?<!\w){re.escape(marker)}(?!\w)", normalized)
        for markers in FILE_TYPE_MARKERS.values()
        for marker in markers
    )


def _strip_owner_suffix(message: str) -> str:
    normalized = message.casefold()
    indexes = [normalized.find(marker) for marker in OWNER_MARKERS if normalized.find(marker) >= 0]
    if indexes:
        message = message[: min(indexes)]
    return message.strip(" \t\r\n?.,;-'\"")


def extract_subject(message: str, file_type: str) -> str:
    text = _strip_owner_suffix(message)
    # Remove common multi-word instructions before token cleanup.
    patterns = [
        r"\bhow many\b", r"\bwhat can (?:i|you) search\b", r"\bsearch karo\b", r"\bsearch karna\b",
        r"\bkhojo\b", r"\bdhoondo\b", r"\bdhundo\b", r"\bdikhao\b", r"\bfind\b", r"\bshow\b",
        r"\btotal\b", r"\bcount\b", r"\bkitn[aei]\b", r"\bis ka\b", r"\biska\b",
    ]
    for pattern in patterns:
        text = re.sub(pattern, " ", text, flags=re.IGNORECASE)
    for markers in FILE_TYPE_MARKERS.values():
        for marker in markers:
            text = re.sub(rf"(?<!\w){re.escape(marker)}(?!\w)", " ", text, flags=re.IGNORECASE)
    words = re.findall(r"[^\W_]+(?:[.:-][^\W_]+)*", text, flags=re.UNICODE)
    useful: list[str] = []
    for word in words:
        if word.casefold() in FILLER_WORDS:
            continue
        useful.append(word)
    return " ".join(useful).strip()


def parse_drive_intent(message: str) -> DriveAIIntent:
    normalized = normalize_message(message)
    file_type = detect_file_type(normalized)
    if _contains_any(normalized, EXAMPLE_MARKERS):
        return DriveAIIntent(kind="examples")
    asks_for_content = _contains_any(normalized, SUMMARY_MARKERS)
    if _contains_any(normalized, OWNER_MARKERS):
        return DriveAIIntent(kind="owner", query=extract_subject(message, file_type), file_type=file_type)
    if _contains_any(normalized, COUNT_MARKERS) and file_type != "all":
        return DriveAIIntent(kind="count", file_type=file_type)
    query = extract_subject(message, file_type)
    if has_file_type_marker(normalized) or _contains_any(normalized, SEARCH_MARKERS) or asks_for_content:
        return DriveAIIntent(kind="search", query=query, file_type=file_type, asks_for_content=asks_for_content)
    return DriveAIIntent(kind="none")


def owner_label(item: dict) -> str:
    owners = item.get("owners") or []
    if not owners:
        return "Owner information is not available"
    owner = owners[0] or {}
    return owner.get("displayName") or owner.get("emailAddress") or "Unknown owner"


def format_drive_datetime(value: str | None) -> str:
    if not value:
        return "unknown time"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone().strftime("%d-%m-%Y %I:%M %p")
    except ValueError:
        return value


def choose_closest(items: list[dict], requested_name: str) -> list[dict]:
    needle = requested_name.casefold().strip()
    if not needle:
        return items[:5]
    ranked = sorted(
        items,
        key=lambda item: SequenceMatcher(None, needle, (item.get("name") or "").casefold()).ratio(),
        reverse=True,
    )
    return ranked[:5]


def count_from_ledger(db: Session, connection: GoogleConnection, file_type: str) -> tuple[int | None, str | None]:
    if not connection.tracking_started_at:
        return None, None
    query = db.query(func.count(DriveItemLedger.id)).filter(
        DriveItemLedger.google_connection_id == connection.id,
        DriveItemLedger.status == "active",
    )
    if file_type in {"video", "image", "audio"}:
        query = query.filter(DriveItemLedger.mime_type.like(f"{file_type}/%"))
    elif file_type == "pdf":
        query = query.filter(DriveItemLedger.mime_type == "application/pdf")
    elif file_type == "folder":
        query = query.filter(DriveItemLedger.mime_type == "application/vnd.google-apps.folder")
    elif file_type == "document":
        query = query.filter(DriveItemLedger.mime_type.in_([
            "application/vnd.google-apps.document",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "text/plain",
        ]))
    elif file_type == "sheet":
        query = query.filter(DriveItemLedger.mime_type.in_([
            "application/vnd.google-apps.spreadsheet",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "text/csv",
        ]))
    elif file_type == "presentation":
        query = query.filter(DriveItemLedger.mime_type.in_([
            "application/vnd.google-apps.presentation",
            "application/vnd.ms-powerpoint",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ]))
    count = int(query.scalar() or 0)
    freshness_time = connection.last_synced_at or connection.tracking_started_at
    freshness = freshness_time.astimezone().strftime("%d-%m-%Y %I:%M %p") if freshness_time else None
    return count, freshness


def count_drive_type(db: Session, connection: GoogleConnection, file_type: str) -> tuple[int, str]:
    ledger_count, freshness = count_from_ledger(db, connection, file_type)
    if ledger_count is not None:
        return ledger_count, f"Drive footprint last synchronized at {freshness}" if freshness else "Drive footprint"
    files = fetch_all_drive_files(
        db,
        connection,
        maximum=10_000,
        file_type=file_type,
        search_mode="name",
        sort_by="modified_desc",
        record_results=True,
    )
    return len(files), "Live Google Drive metadata"


def search_drive_for_ai(
    db: Session,
    connection: GoogleConnection,
    *,
    query: str,
    file_type: str,
    page_size: int = 8,
) -> list[dict]:
    """Search Drive across supported scripts and transliterations.

    Google Drive does not translate or stem search terms. We therefore issue a
    small bounded set of controlled multilingual variants and merge unique
    results. This lets Hinglish requests find Devanagari titles and vice versa
    without sending any Drive data to the public internet.
    """
    variants = expand_search_phrases(query, maximum=8) or [query]
    merged: dict[str, dict] = {}
    for variant in variants:
        result = search_drive_files(
            db,
            connection,
            query=variant,
            search_mode="name_or_text",
            file_type=file_type,
            page_size=max(page_size, 8),
            sort_by="created_desc",
            record_results=True,
        )
        for item in result["files"]:
            file_id = str(item.get("id") or "")
            if file_id and file_id not in merged:
                merged[file_id] = item
        if len(merged) >= page_size:
            break
    files = list(merged.values())
    return attach_semantic_metadata(files[:page_size], query=query)
