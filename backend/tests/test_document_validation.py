import io
import zipfile
import pytest
from fastapi import HTTPException
from app.core.document_validation import validate_document


def test_accepts_pdf_signature():
    name, mime = validate_document("notice.pdf", b"%PDF-1.7\nexample")
    assert name == "notice.pdf"
    assert mime == "application/pdf"


def test_rejects_pdf_with_wrong_signature():
    with pytest.raises(HTTPException) as exc:
        validate_document("notice.pdf", b"not a pdf")
    assert exc.value.status_code == 415


def test_rejects_unsupported_extension():
    with pytest.raises(HTTPException) as exc:
        validate_document("payload.exe", b"MZ")
    assert exc.value.status_code == 415


def test_accepts_docx_container():
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")
    name, mime = validate_document("case.docx", output.getvalue())
    assert name == "case.docx"
    assert mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def test_rejects_macro_enabled_docx():
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<document/>")
        archive.writestr("word/vbaProject.bin", b"macro")
    with pytest.raises(HTTPException) as exc:
        validate_document("case.docx", output.getvalue())
    assert exc.value.status_code == 415


def test_filename_path_is_reduced_to_basename():
    name, _ = validate_document("../../private/notice.pdf", b"%PDF-1.7\nexample")
    assert name == "notice.pdf"
