from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Claim:
    """What the employee says (claims.csv)."""
    id: int
    employee: str
    submitted_date: date
    amount_eur: Decimal
    description: str
    document: str


@dataclass(frozen=True)
class Document:
    """What the PDF actually contains."""
    filename: str
    text: str
    file_hash: str
    text_hash: str | None  # None when there is no text