import hashlib
import unicodedata
from pathlib import Path

import pymupdf

from models import Document


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _normalize(text: str) -> str:
    """Ignore differences in case and whitespace."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def read_document(path: Path) -> Document:
    data = path.read_bytes()
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        text = "\n".join(page.get_text(sort=True) for page in pdf).strip()

    normalized = _normalize(text)
    return Document(
        filename=path.name,
        text=text,
        file_hash=_sha256(data),
        text_hash=_sha256(normalized.encode()) if normalized else None,
    )