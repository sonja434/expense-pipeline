from datetime import date
from decimal import Decimal

import pytest

from models import Claim, Document, Extraction, LineItem
from policy import decide, find_duplicates


def item(amount, category="meal", **changes):
    values = dict(description="x", amount=amount, category=category, nights=None,
                  is_alcohol=False, is_personal=False, is_public_transport=False)
    return LineItem(**(values | changes))


def run(items, claimed=None, client=None, purpose="clear", currency="EUR"):
    total = round(sum(i.amount for i in items), 2)
    claim = Claim(1, "A", date(2026, 12, 1),
                  Decimal(str(total if claimed is None else claimed)), "d", "d.pdf")
    facts = Extraction(
        document_is_credit_note=False, document_currency=currency,
        document_total=total, document_line_items=items,
        claim_client_name=client, claim_purpose=purpose, claim_concern=None)
    return decide(claim, facts, []).decision


@pytest.mark.parametrize("decision, expected", [
    (lambda: run([item(30)]), "APPROVED"),
    (lambda: run([item(30.01)]), "REJECTED"),
    (lambda: run([item(80)], client="Beta"), "APPROVED"),
    (lambda: run([item(22, is_alcohol=True)]), "REJECTED"),
    (lambda: run([item(20), item(5, is_alcohol=True)]), "MANUAL_REVIEW"),
    (lambda: run([item(200, "equipment")]), "APPROVED"),
    (lambda: run([item(200.01, "equipment")]), "MANUAL_REVIEW"),
    (lambda: run([item(110, "accommodation", nights=1), item(20)]), "APPROVED"),
    (lambda: run([item(300, "accommodation", nights=2)]), "REJECTED"),
    (lambda: run([item(10, "transport")], claimed=30), "MANUAL_REVIEW"),
    (lambda: run([item(10)], currency="RSD"), "MANUAL_REVIEW"),
    (lambda: run([item(30, "transport", is_public_transport=True)],
                 purpose="unclear"), "APPROVED"),
])
def test_rules(decision, expected):
    assert decision() == expected


def test_duplicates_by_text():
    documents = {1: Document("a", "t", "f1", "same"),
                 2: Document("b", "t", "f2", "same")}
    assert find_duplicates(documents) == {1: [2], 2: [1]}