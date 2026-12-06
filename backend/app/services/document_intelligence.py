from __future__ import annotations

import io
import re
from dataclasses import dataclass

MAX_EXTRACTED_CHARS = 2_000_000
MAX_PDF_PAGES = 500


@dataclass
class ExtractedDocument:
    text: str
    pages: list[dict]
    page_count: int
    source_type: str


def extract_pdf(content: bytes) -> ExtractedDocument:
    try:
        import fitz
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise ValueError("The PDF could not be opened or is damaged") from exc

    try:
        actual_page_count = doc.page_count
        if actual_page_count > MAX_PDF_PAGES:
            raise ValueError(f"PDF exceeds the {MAX_PDF_PAGES}-page processing limit")

        pages, parts, total = [], [], 0
        for index, page in enumerate(doc, start=1):
            text = (page.get_text("text") or "").strip()
            # Keep a record for every physical page, including blank/scanned
            # pages, so page references never shift.
            pages.append({"page": index, "text": text})
            if text:
                parts.append(f"[Page {index}]\\n{text}")
                total += len(text)
            if total > MAX_EXTRACTED_CHARS:
                raise ValueError("Extracted document text exceeds the processing limit")

        return ExtractedDocument(
            "\\n\\n".join(parts),
            pages,
            actual_page_count,
            "pdf",
        )
    finally:
        doc.close()


def extract_docx(content: bytes) -> ExtractedDocument:
    try:
        from docx import Document
        document = Document(io.BytesIO(content))
    except Exception as exc:
        raise ValueError("The DOCX document could not be opened") from exc

    parts, items, total = [], [], 0
    sequence = 0

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            sequence += 1
            parts.append(text)
            items.append({"page": sequence, "text": text})
            total += len(text)
        if total > MAX_EXTRACTED_CHARS:
            raise ValueError("Extracted document text exceeds the processing limit")

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                text = " | ".join(cells)
                sequence += 1
                parts.append(text)
                items.append({"page": sequence, "text": text})
                total += len(text)
                if total > MAX_EXTRACTED_CHARS:
                    raise ValueError("Extracted document text exceeds the processing limit")

    return ExtractedDocument(
        "\\n\\n".join(parts),
        items,
        sequence,
        "docx",
    )


def analyze_text(text: str, pages: list[dict]) -> dict:
    normalized = re.sub(r"\\s+", " ", text).strip()
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\\s+", normalized)
        if len(sentence.strip()) > 35
    ]
    summary = sentences[:8]
    dates = sorted(set(re.findall(
        r"\\b(?:\\d{1,2}[/-]\\d{1,2}[/-]\\d{2,4}|\\d{4}-\\d{2}-\\d{2}|\\d{1,2}\\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\\s+\\d{4})\\b",
        normalized,
        re.I,
    )))
    legal_refs = sorted(set(re.findall(
        r"\\b(?:Section|Sec\\.?|Article|Art\\.?)\\s*\\d+[A-Za-z]?(?:\\s*\\([^)]*\\))?",
        normalized,
        re.I,
    )))
    return {
        "summary": summary,
        "dates": dates[:100],
        "legal_references": legal_refs[:100],
        "character_count": len(text),
        "page_count": len(pages),
        "note": "Automated text-based extraction only. Dates and legal references are unverified and may be incomplete. This is not legal advice.",
    }


def answer_from_document(question: str, pages: list[dict]) -> dict:
    terms = {term.lower() for term in re.findall(r"[A-Za-z0-9]{3,}", question)}
    stop = {
        "what", "when", "where", "which", "does", "this", "that", "with",
        "from", "have", "about", "were", "there", "their", "into", "your",
        "please", "document",
    }
    terms -= stop
    matches = []
    for item in pages:
        for paragraph in re.split(r"(?<=[.!?])\\s+|\\n+", item["text"]):
            words = {term.lower() for term in re.findall(r"[A-Za-z0-9]{3,}", paragraph)}
            score = len(terms & words)
            if score:
                matches.append((score, item["page"], paragraph.strip()))
    matches.sort(key=lambda item: (-item[0], item[1]))
    selected = matches[:5]
    return {
        "answer": (
            "The following passages match terms in your question. "
            "This is a document search result, not an AI legal conclusion."
            if selected
            else "I could not find a relevant passage using keyword matching. "
                 "The document may use different wording, or the text may not have been extracted."
        ),
        "evidence": [
            {"page": page, "text": passage[:1200]}
            for _, page, passage in selected
        ],
        "method": "keyword_match",
        "disclaimer": (
            "Verify the cited passages in the original document and consult "
            "a qualified advocate for legal interpretation."
        ),
    }


def encrypt_extraction(text: str, pages: list[dict], key: str | None) -> str:
    if not key:
        raise RuntimeError("DOCUMENT_TEXT_ENCRYPTION_KEY is not configured")
    import json
    from cryptography.fernet import Fernet
    try:
        cipher = Fernet(key.encode("ascii"))
    except Exception as exc:
        raise RuntimeError("DOCUMENT_TEXT_ENCRYPTION_KEY must be a valid Fernet key") from exc
    payload = json.dumps(
        {"text": text, "pages": pages},
        ensure_ascii=False,
    ).encode("utf-8")
    return cipher.encrypt(payload).decode("ascii")


def decrypt_extraction(token: str, key: str | None) -> tuple[str, list[dict]]:
    if not key:
        raise RuntimeError("DOCUMENT_TEXT_ENCRYPTION_KEY is not configured")
    import json
    from cryptography.fernet import Fernet
    try:
        payload = Fernet(key.encode("ascii")).decrypt(token.encode("ascii"))
        data = json.loads(payload.decode("utf-8"))
        return data["text"], data["pages"]
    except Exception as exc:
        raise RuntimeError(
            "Stored document extraction cannot be decrypted; verify the encryption key"
        ) from exc
