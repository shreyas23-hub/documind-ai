import hashlib

def section_digest(official_text: str) -> str:
    """Return a stable SHA-256 digest for change detection, not authenticity."""
    return hashlib.sha256(official_text.encode("utf-8")).hexdigest()
