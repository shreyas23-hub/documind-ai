import io
import zipfile
from pathlib import PurePath
from fastapi import HTTPException

ALLOWED_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def validate_document(filename: str, content: bytes) -> tuple[str, str]:
    safe_name = PurePath(filename.replace("\\", "/")).name.strip()
    if not safe_name or len(safe_name) > 255 or safe_name in {".", ".."}:
        raise HTTPException(400, "Invalid filename")
    extension = PurePath(safe_name).suffix.lower()
    mime_type = ALLOWED_TYPES.get(extension)
    if not mime_type:
        raise HTTPException(415, "Only PDF and DOCX files are supported")
    if extension == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(415, "The uploaded file is not a valid PDF signature")
    else:
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = set(archive.namelist())
                if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                    raise ValueError("Not a Word document")
                if any(name.lower().endswith("vbaproject.bin") for name in names):
                    raise ValueError("Macro-enabled files are not accepted")
        except (zipfile.BadZipFile, ValueError):
            raise HTTPException(415, "The uploaded file is not a valid, macro-free DOCX")
    return safe_name, mime_type
