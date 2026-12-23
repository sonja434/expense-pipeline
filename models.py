from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["meal", "transport", "accommodation", "equipment",
                   "software", "services", "other"]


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
    text_hash: str | None


class LineItem(BaseModel):
    description: str
    amount: float
    category: Category
    is_alcohol: bool
    is_personal: bool
    is_public_transport: bool = Field(description="Bus, train or city pass; not taxi")
    nights: int | None = Field(description="Nights, only for room charges")


class Extraction(BaseModel):
    """The form the AI fills in."""
    document_is_credit_note: bool
    document_currency: str = Field(description="ISO code, e.g. EUR")
    document_total: float | None = Field(description="Printed total")
    document_line_items: list[LineItem] = Field(min_length=1)
    claim_client_name: str | None = Field(
        description="Client named in the claim description, otherwise null")
    claim_purpose: Literal["clear", "unclear", "doubtful"]
    claim_concern: str | None = Field(
        description="Why the purpose is unclear or doubtful, otherwise null")

@dataclass(frozen=True)
class Result:
    id: int
    category: str
    amount_eur: Decimal
    decision: str
    reasoning: str