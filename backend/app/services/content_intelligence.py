from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
import hashlib
import re
import unicodedata
from typing import Iterable

import httpx
from docx import Document
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.models import DriveContentIndex, DriveItemLedger, GoogleConnection
from app.services.google import active_access_token
from app.services.multilingual import classify_drive_item, detect_language, expand_search_phrases

DRIVE_FILE_URL = "https://www.googleapis.com/drive/v3/files/{file_id}"
MAX_DOWNLOAD_BYTES = 30 * 1024 * 1024
MAX_EXTRACTED_CHARS = 750_000

GOOGLE_EXPORTS = {
    "application/vnd.google-apps.document": "text/plain",
    "application/vnd.google-apps.spreadsheet": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.google-apps.presentation": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}

SUPPORTED_BINARY = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
    "text/csv",
    "application/json",
}

MONTHS = {
    "january": 1, "jan": 1, "जनवरी": 1, "जानेवारी": 1,
    "february": 2, "feb": 2, "फरवरी": 2, "फेब्रुवारी": 2,
    "march": 3, "mar": 3, "मार्च": 3,
    "april": 4, "apr": 4, "अप्रैल": 4, "एप्रिल": 4,
    "may": 5, "मई": 5, "मे": 5,
    "june": 6, "jun": 6, "जून": 6,
    "july": 7, "jul": 7, "जुलाई": 7, "जुलै": 7,
    "august": 8, "aug": 8, "अगस्त": 8, "ऑगस्ट": 8,
    "september": 9, "sep": 9, "सितंबर": 9, "सप्टेंबर": 9,
    "october": 10, "oct": 10, "अक्टूबर": 10, "ऑक्टोबर": 10,
    "november": 11, "nov": 11, "नवंबर": 11, "नोव्हेंबर": 11,
    "december": 12, "dec": 12, "दिसंबर": 12, "डिसेंबर": 12,
}

EXPORT_MARKERS = {
    "xlsx": ("excel", "xlsx", "एक्सेल"),
    "pdf": ("download pdf", "pdf report", "पीडीएफ डाउनलोड"),
    "csv": ("csv",),
}


@dataclass(frozen=True)
class SmartQueryPlan:
    action: str
    language: str
    query: str
    file_type: str
    created_after: datetime | None = None
    created_before: datetime | None = None
    export_format: str | None = None
    asks_for_content: bool = False
    subject: str | None = None
    topic: str | None = None
    chapter: str | None = None

    def as_dict(self) -> dict:
        return {
            "action": self.action,
            "language": self.language,
            "query": self.query,
            "file_type": self.file_type,
            "created_after": self.created_after.isoformat() if self.created_after else None,
            "created_before": self.created_before.isoformat() if self.created_before else None,
            "export_format": self.export_format,
            "asks_for_content": self.asks_for_content,
            "subject": self.subject,
            "topic": self.topic,
            "chapter": self.chapter,
        }


def _next_month(year: int, month: int) -> datetime:
    return datetime(year + (month == 12), 1 if month == 12 else month + 1, 1, tzinfo=timezone.utc)


def _date_range(text: str) -> tuple[datetime | None, datetime | None]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    year_matches = re.findall(r"\b(20\d{2})\b", normalized)
    if not year_matches:
        return None, None
    year = int(year_matches[0])
    for name, month in MONTHS.items():
        if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", normalized):
            return datetime(year, month, 1, tzinfo=timezone.utc), _next_month(year, month)
    if any(word in normalized for word in ("year", "साल", "वर्ष", "वर्षाचा")):
        return datetime(year, 1, 1, tzinfo=timezone.utc), datetime(year + 1, 1, 1, tzinfo=timezone.utc)
    return None, None


def _file_type(text: str) -> str:
    normalized = text.casefold()
    mapping = {
        "video": ("video", "vidio", "वीडियो", "व्हिडिओ"),
        "image": ("image", "photo", "picture", "इमेज", "फोटो", "चित्र"),
        "pdf": ("pdf", "पीडीएफ"),
        "sheet": ("sheet", "excel", "xlsx", "स्प्रेडशीट", "शीट"),
        "document": ("document", "doc", "word", "दस्तावेज"),
        "presentation": ("presentation", "ppt", "slide", "स्लाइड"),
        "audio": ("audio", "mp3", "ऑडियो"),
    }
    matches = [kind for kind, words in mapping.items() if any(word in normalized for word in words)]
    return matches[0] if len(matches) == 1 else "all"


def _export_format(text: str) -> str | None:
    normalized = text.casefold()
    if not any(word in normalized for word in ("download", "export", "डाउनलोड", "निकालो", "द्या")):
        return None
    for fmt, markers in EXPORT_MARKERS.items():
        if any(marker in normalized for marker in markers):
            return fmt
    return "xlsx"


def _chapter(text: str) -> str | None:
    patterns = (
        r"(?:chapter|chap|ch|lesson|पाठ|अध्याय|धडा)\s*[-:]?\s*([\w\u0900-\u097f]+)",
    )
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def parse_smart_query(message: str) -> SmartQueryPlan:
    normalized = unicodedata.normalize("NFKC", message).casefold().strip()
    language = detect_language(message)
    created_after, created_before = _date_range(message)
    export_format = _export_format(message)
    asks_for_content = any(marker in normalized for marker in (
        "summary", "summarize", "summarise", "what is written", "what does it say",
        "kya likha", "usme kya", "samjhao", "सारांश", "क्या लिखा", "समझाओ", "माहिती सांगा",
    ))
    owner = any(marker in normalized for marker in (
        " owner", "owner ", "owned by", "who owns", "iska owner", "kiska owner",
        "owner kon", "owner kaun", "मालिक", "किसका है", "किसके नाम",
    ))
    count = bool(re.search(r"(?<!\w)(?:how many|total|count|kitne|kitni|kitna|कितने|कितनी|कितना|कुल)(?!\w)", normalized))
    action = "export" if export_format else "answer" if asks_for_content else "owner" if owner else "count" if count else "search"
    semantic = classify_drive_item({"name": message, "mimeType": "text/plain"}, query=message)

    # Remove command/date/file-type filler while retaining useful topic words.
    cleaned = normalized
    for marker in (
        "download", "export", "excel", "xlsx", "csv", "pdf report", "search", "find", "show",
        "mujhe", "mughe", "chahiye", "chaiye", "khojo", "dhundo", "dikhao", "batao",
        "how many", "total", "count", "kitne", "kitni", "kitna", "कितने", "कितनी", "कितना", "कुल",
        "owner", "owned by", "who owns", "iska", "kiska", "kon", "kaun", "मालिक",
        "video", "videos", "vidio", "वीडियो", "व्हिडिओ", "image", "images", "photo", "picture", "फोटो", "इमेज", "pdf", "पीडीएफ", "sheet", "sheets", "स्प्रेडशीट", "document", "documents", "दस्तावेज",
        "please", "drive", "data", "all", "the", "me", "hi", "hai", "he", "ka", "ki", "ke", "ko", "sara", "saara", "sari", "saari", "karo",
        "का", "की", "के", "मुझे", "दिखाओ", "खोजो", "डाउनलोड", "सारा", "सभी", "माहिती", "द्या",
    ):
        cleaned = re.sub(rf"(?<!\w){re.escape(marker)}(?!\w)", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b20\d{2}\b", " ", cleaned)
    for month_name in MONTHS:
        cleaned = cleaned.replace(month_name, " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    return SmartQueryPlan(
        action=action,
        language=language,
        query=cleaned,
        file_type=_file_type(message),
        created_after=created_after,
        created_before=created_before,
        export_format=export_format,
        asks_for_content=asks_for_content,
        subject=semantic.subject,
        topic=semantic.topic,
        chapter=_chapter(message),
    )


def _latin_phonetic(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    try:
        if re.search(r"[\u0900-\u097f]", normalized):
            normalized = transliterate(normalized, sanscript.DEVANAGARI, sanscript.ITRANS)
    except Exception:
        pass
    normalized = normalized.replace(".n", "n").replace("aa", "a").replace("ii", "i").replace("uu", "u")
    normalized = re.sub(r"[^a-z0-9]+", " ", normalized)
    normalized = re.sub(r"([a-z])\1+", r"\1", normalized)
    return " ".join(normalized.split())


def _tokens(text: str) -> set[str]:
    return {token for token in _latin_phonetic(text).split() if len(token) > 1}


def ledger_semantic_search(
    db: Session,
    connection: GoogleConnection,
    *,
    query: str,
    file_type: str = "all",
    created_after: datetime | None = None,
    created_before: datetime | None = None,
    limit: int = 25,
) -> list[dict]:
    variants = expand_search_phrases(query, maximum=12) or [query]
    query_tokens = set().union(*(_tokens(value) for value in variants))
    rows = db.query(DriveItemLedger).filter(
        DriveItemLedger.google_connection_id == connection.id,
        DriveItemLedger.status == "active",
    )
    if created_after:
        rows = rows.filter(DriveItemLedger.created_time >= created_after)
    if created_before:
        rows = rows.filter(DriveItemLedger.created_time < created_before)
    if file_type == "video":
        rows = rows.filter(DriveItemLedger.mime_type.like("video/%"))
    elif file_type == "image":
        rows = rows.filter(DriveItemLedger.mime_type.like("image/%"))
    elif file_type == "audio":
        rows = rows.filter(DriveItemLedger.mime_type.like("audio/%"))
    elif file_type == "pdf":
        rows = rows.filter(DriveItemLedger.mime_type == "application/pdf")
    elif file_type == "sheet":
        rows = rows.filter(
            DriveItemLedger.mime_type.in_(
                (
                    "application/vnd.google-apps.spreadsheet",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    "text/csv",
                )
            )
        )

    candidates = rows.order_by(DriveItemLedger.created_time.desc()).limit(10_000).all()
    scored: list[tuple[float, DriveItemLedger]] = []
    for row in candidates:
        name = row.name or ""
        labels = classify_drive_item({"name": name, "mimeType": row.mime_type or ""}, query=query)
        haystack = " ".join([name, labels.subject or "", labels.topic or "", labels.subtopic or "", labels.grade or ""])
        hay_tokens = _tokens(haystack)
        if not query_tokens:
            score = 1.0
        else:
            intersection = len(query_tokens & hay_tokens)
            coverage = intersection / max(len(query_tokens), 1)
            contains = 1.0 if _latin_phonetic(query) in _latin_phonetic(haystack) else 0.0
            score = coverage * 0.8 + contains * 0.2
        if score >= 0.45:
            scored.append((score, row))
    scored.sort(key=lambda pair: (pair[0], pair[1].created_time or datetime.min.replace(tzinfo=timezone.utc)), reverse=True)
    output: list[dict] = []
    for _, row in scored[:limit]:
        labels = classify_drive_item({"name": row.name or "", "mimeType": row.mime_type or ""}, query=query)
        owner = (row.owner_snapshot or [{}])[0] if row.owner_snapshot else {}
        output.append({
            "id": row.file_id,
            "name": row.name or "Unnamed",
            "mimeType": row.mime_type or "application/octet-stream",
            "createdTime": row.created_time.isoformat() if row.created_time else None,
            "modifiedTime": row.modified_time.isoformat() if row.modified_time else None,
            "webViewLink": f"https://drive.google.com/open?id={row.file_id}",
            "owners": [owner] if owner else [],
            "parents": row.last_known_path or [],
            "ownedByMe": None,
            "shared": None,
            "trashed": False,
            "aiMetadata": labels.as_dict(),
        })
    return output


def _download_bytes(db: Session, connection: GoogleConnection, file_id: str, mime_type: str) -> bytes:
    token = active_access_token(db, connection)
    headers = {"Authorization": f"Bearer {token}"}
    if mime_type in GOOGLE_EXPORTS:
        url = DRIVE_FILE_URL.format(file_id=file_id) + "/export"
        params = {"mimeType": GOOGLE_EXPORTS[mime_type]}
    else:
        url = DRIVE_FILE_URL.format(file_id=file_id)
        params = {"alt": "media"}
    with httpx.stream("GET", url, params=params, headers=headers, timeout=90) as response:
        response.raise_for_status()
        chunks: list[bytes] = []
        size = 0
        for chunk in response.iter_bytes():
            size += len(chunk)
            if size > MAX_DOWNLOAD_BYTES:
                raise ValueError("File exceeds the 30 MB content-indexing limit")
            chunks.append(chunk)
    return b"".join(chunks)


def _extract_pdf(data: bytes) -> tuple[str, dict]:
    reader = PdfReader(BytesIO(data))
    pages: list[dict] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append({"page": index, "text": text})
    return "\n\n".join(item["text"] for item in pages), {"pages": pages}


def _extract_docx(data: bytes) -> tuple[str, dict]:
    document = Document(BytesIO(data))
    blocks: list[str] = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            blocks.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(blocks), {"paragraphs": blocks[:2000]}


def _extract_xlsx(data: bytes) -> tuple[str, dict]:
    workbook = load_workbook(BytesIO(data), read_only=True, data_only=True)
    sheets: list[dict] = []
    text_parts: list[str] = []
    total_cells = 0
    for sheet in workbook.worksheets:
        rows: list[list[str]] = []
        for row in sheet.iter_rows(values_only=True):
            values = ["" if value is None else str(value) for value in row]
            if any(values):
                rows.append(values)
                text_parts.append(f"[{sheet.title}] " + " | ".join(values))
                total_cells += len(values)
            if total_cells >= 50_000:
                break
        sheets.append({"name": sheet.title, "rows": rows[:5000]})
        if total_cells >= 50_000:
            break
    return "\n".join(text_parts), {"sheets": sheets}


def _extract_pptx(data: bytes) -> tuple[str, dict]:
    presentation = Presentation(BytesIO(data))
    slides: list[dict] = []
    for index, slide in enumerate(presentation.slides, start=1):
        texts = [shape.text.strip() for shape in slide.shapes if hasattr(shape, "text") and shape.text.strip()]
        slides.append({"slide": index, "text": "\n".join(texts)})
    return "\n\n".join(item["text"] for item in slides if item["text"]), {"slides": slides}


def extract_content(data: bytes, mime_type: str) -> tuple[str, dict]:
    if mime_type == "application/pdf":
        return _extract_pdf(data)
    if mime_type in {"application/vnd.google-apps.document", "text/plain", "text/csv", "application/json"}:
        text = data.decode("utf-8", errors="replace")
        return text, {"text": text}
    if mime_type in {"application/vnd.google-apps.spreadsheet", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}:
        return _extract_xlsx(data)
    if mime_type in {"application/vnd.google-apps.presentation", "application/vnd.openxmlformats-officedocument.presentationml.presentation"}:
        return _extract_pptx(data)
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return _extract_docx(data)
    raise ValueError(f"Content extraction is not supported for {mime_type}")


def _derive_content_labels(name: str, mime_type: str, text: str) -> dict:
    sample = f"{name}\n{text[:30_000]}"
    labels = classify_drive_item({"name": sample, "mimeType": mime_type}, query=sample).as_dict()
    chapter_match = re.search(r"(?:chapter|lesson|अध्याय|पाठ|धडा)\s*[-:]?\s*([^\n|]{1,80})", sample, flags=re.IGNORECASE)
    labels["chapter"] = chapter_match.group(1).strip() if chapter_match else None
    return labels


def index_drive_file(db: Session, connection: GoogleConnection, item: dict) -> DriveContentIndex:
    file_id = str(item["id"])
    mime_type = str(item.get("mimeType") or "")
    name = str(item.get("name") or "Unnamed")
    index = db.query(DriveContentIndex).filter(
        DriveContentIndex.google_connection_id == connection.id,
        DriveContentIndex.file_id == file_id,
    ).one_or_none()
    if index is None:
        index = DriveContentIndex(
            organization_id=connection.organization_id,
            google_connection_id=connection.id,
            file_id=file_id,
            name=name,
            mime_type=mime_type,
            status="pending",
        )
        db.add(index)
    modified = item.get("modifiedTime")
    if modified:
        try:
            index.source_modified_time = datetime.fromisoformat(
                modified.replace("Z", "+00:00")
            )
        except ValueError:
            pass
    index.name = name
    index.mime_type = mime_type
    try:
        if mime_type not in GOOGLE_EXPORTS and mime_type not in SUPPORTED_BINARY:
            raise ValueError(f"Content extraction is not supported for {mime_type}")
        data = _download_bytes(db, connection, file_id, mime_type)
        text, structure = extract_content(data, mime_type)
        text = text[:MAX_EXTRACTED_CHARS]
        labels = _derive_content_labels(name, mime_type, text)
        index.extracted_text = text
        index.structured_content = structure
        index.language = labels.get("language")
        index.category = labels.get("category")
        index.subject = labels.get("subject")
        index.topic = labels.get("topic")
        index.subtopic = labels.get("subtopic")
        index.chapter = labels.get("chapter")
        index.grade = labels.get("grade")
        index.content_hash = hashlib.sha256(data).hexdigest()
        index.status = "indexed"
        index.error_message = None
        index.indexed_at = datetime.now(timezone.utc)
    except Exception as exc:
        index.status = "failed"
        index.error_message = str(exc)[:500]
        index.indexed_at = datetime.now(timezone.utc)
    db.flush()
    return index


def extractive_answer(indexes: Iterable[DriveContentIndex], question: str, *, maximum: int = 6) -> tuple[str, list[dict]]:
    query_tokens = _tokens(question)
    candidates: list[tuple[float, str, dict]] = []
    for index in indexes:
        structure = index.structured_content or {}
        if structure.get("pages"):
            units = [(f"page {p['page']}", p.get("text", "")) for p in structure["pages"]]
        elif structure.get("slides"):
            units = [(f"slide {p['slide']}", p.get("text", "")) for p in structure["slides"]]
        elif structure.get("sheets"):
            units = []
            for sheet in structure["sheets"]:
                for row_no, row in enumerate(sheet.get("rows", [])[:500], start=1):
                    units.append((f"sheet {sheet['name']} row {row_no}", " | ".join(row)))
        else:
            text = index.extracted_text or ""
            units = [("text", part.strip()) for part in re.split(r"(?<=[.!?।])\s+|\n+", text) if part.strip()]
        for location, text in units:
            unit_tokens = _tokens(text)
            overlap = len(query_tokens & unit_tokens) / max(len(query_tokens), 1) if query_tokens else 0.2
            if overlap > 0 or not query_tokens:
                candidates.append((overlap, text[:1200], {"file_id": index.file_id, "file_name": index.name, "location": location}))
    candidates.sort(key=lambda value: value[0], reverse=True)
    selected = candidates[:maximum]
    if not selected:
        return "I indexed the matching files but could not find a reliable passage for this question.", []
    answer = "\n\n".join(text for _, text, _ in selected[:3])
    citations = [meta for _, _, meta in selected]
    return answer, citations
