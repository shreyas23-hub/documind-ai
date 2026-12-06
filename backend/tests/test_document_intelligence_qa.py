import io

import pytest
from cryptography.fernet import Fernet

from app.services.document_intelligence import (
    analyze_text,
    answer_from_document,
    encrypt_extraction,
    decrypt_extraction,
    extract_pdf,
    extract_docx,
)


def test_analysis_extracts_dates_and_legal_references_without_claiming_verification():
    text = (
        "The agreement was signed on 12/09/2026. Article 21 applies to this example. "
        "The parties must review the notice before taking any further action."
    )
    result = analyze_text(text, [{"page": 1, "text": text}])
    assert "12/09/2026" in result["dates"]
    assert any("21" in ref for ref in result["legal_references"])
    assert "unverified" in result["note"].lower()


def test_document_question_matching_returns_page_evidence():
    pages = [
        {"page": 2, "text": "The payment deadline is 30 days after receipt of the notice."},
        {"page": 4, "text": "The agreement describes the governing law and jurisdiction."},
    ]
    result = answer_from_document("What is the payment deadline?", pages)
    assert result["method"] == "keyword_match"
    assert result["evidence"]
    assert result["evidence"][0]["page"] == 2
    assert "not an AI legal conclusion" in result["answer"]


def test_document_question_matching_returns_empty_when_no_terms_match():
    result = answer_from_document(
        "Who is the astronaut?",
        [{"page": 1, "text": "This contract concerns rent and payment."}],
    )
    assert result["evidence"] == []
    assert "could not find" in result["answer"].lower()


def test_encrypted_extraction_round_trip_and_wrong_key_rejected():
    key = Fernet.generate_key().decode("ascii")
    pages = [{"page": 1, "text": "Confidential sample text"}]
    token = encrypt_extraction("Confidential sample text", pages, key)
    assert decrypt_extraction(token, key) == ("Confidential sample text", pages)
    other_key = Fernet.generate_key().decode("ascii")
    with pytest.raises(RuntimeError):
        decrypt_extraction(token, other_key)


def test_encryption_requires_configured_key():
    with pytest.raises(RuntimeError):
        encrypt_extraction("text", [], None)


def test_pdf_extraction_preserves_physical_page_numbers_including_blank_pages():
    fitz = pytest.importorskip("fitz")
    document = fitz.open()
    first = document.new_page()
    first.insert_text((72, 72), "First page contains a sample agreement.")
    document.new_page()
    third = document.new_page()
    third.insert_text((72, 72), "Third page contains the payment deadline.")
    payload = document.tobytes()
    document.close()

    extracted = extract_pdf(payload)

    assert extracted.page_count == 3
    assert [item["page"] for item in extracted.pages] == [1, 2, 3]
    assert extracted.pages[1]["text"] == ""
    assert "Third page" in extracted.pages[2]["text"]


def test_docx_extraction_includes_table_text_and_stable_sequence():
    docx = pytest.importorskip("docx")
    document = docx.Document()
    document.add_paragraph("First paragraph of the sample agreement.")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Payment"
    table.cell(0, 1).text = "30 days"
    output = io.BytesIO()
    document.save(output)

    extracted = extract_docx(output.getvalue())

    assert extracted.source_type == "docx"
    assert extracted.page_count == 2
    assert extracted.pages[0]["page"] == 1
    assert extracted.pages[1]["page"] == 2
    assert "Payment | 30 days" in extracted.pages[1]["text"]
