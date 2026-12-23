from collections import defaultdict
from decimal import Decimal

from models import Claim, Document, Extraction, Result

MEAL_LIMIT = Decimal("30")
CLIENT_MEAL_LIMIT = Decimal("80")
NIGHT_LIMIT = Decimal("120")
REVIEW_THRESHOLD = Decimal("200")


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def find_duplicates(documents: dict[int, Document]) -> dict[int, list[int]]:
    duplicates = {}
    for claim_id, doc in documents.items():
        others = [
            other_id for other_id, other in documents.items()
            if other_id != claim_id and (
                other.file_hash == doc.file_hash
                or (doc.text_hash and other.text_hash == doc.text_hash))
        ]
        if others:
            duplicates[claim_id] = sorted(others)
    return duplicates


def decide(claim: Claim, facts: Extraction, duplicate_ids: list[int]) -> Result:
    items = facts.document_line_items
    totals = defaultdict(Decimal)
    for item in items:
        totals[item.category] += money(item.amount)
    category = max(totals, key=lambda name: abs(totals[name]))
    line_sum = sum(totals.values())
    total = None if facts.document_total is None else money(facts.document_total)
    amount = line_sum if total is None else total

    def result(decision: str, reasons: list[str]) -> Result:
        return Result(claim.id, category, amount, decision, " ".join(reasons))

    # 1. Can the data be trusted?
    problems = []
    if duplicate_ids:
        ids = ", ".join(map(str, duplicate_ids))
        problems.append(f"Same document as claim(s) {ids}; check which is valid.")
    if facts.document_is_credit_note or amount < 0:
        problems.append("Credit note; check which earlier expense it offsets.")
    if facts.document_currency.upper() != "EUR":
        amount = claim.amount_eur
        problems.append(
            f"Document is in {facts.document_currency}; verify the conversion "
            "(amount shown is the claimed one).")
    else:
        if total is None:
            problems.append("No printed total found; check the document amount.")
        elif abs(total - line_sum) > Decimal("0.01"):
            problems.append(
                f"Line items add up to {line_sum}, total says {total}; check the document.")
        if money(claim.amount_eur) != amount:
            problems.append(
                f"Claimed {money(claim.amount_eur)} EUR but document shows {amount} EUR; "
                "check the correct amount.")
    if problems:
        return result("MANUAL_REVIEW", problems)

    # 2. Is a rule clearly broken?
    rejections = []
    alcohol = [item for item in items if item.is_alcohol]
    personal = [item for item in items if item.is_personal]
    if len(alcohol) == len(items):
        rejections.append("Alcohol is not reimbursed.")
    if len(personal) == len(items):
        rejections.append("Personal expenses are not reimbursed.")

    meal = sum((money(i.amount) for i in items
                if i.category == "meal" and not i.is_alcohol), Decimal("0"))
    limit = CLIENT_MEAL_LIMIT if facts.claim_client_name else MEAL_LIMIT
    if meal > limit:
        rejections.append(f"Meal of {meal} EUR exceeds the {limit} EUR limit.")

    reviews = []
    for item in items:
        if item.category != "accommodation":
            continue
        if not item.nights or item.nights < 1:
            reviews.append("Number of nights is missing; check the price per night.")
        elif money(item.amount) / item.nights > NIGHT_LIMIT:
            rejections.append(f"Accommodation exceeds {NIGHT_LIMIT} EUR per night.")
    if rejections:
        return result("REJECTED", list(dict.fromkeys(rejections)))

    # 3. Does a person need to judge it?
    if alcohol:
        reviews.append("Contains alcohol; deduct it before paying.")
    if personal:
        reviews.append("Contains personal items; check what is business related.")
    public_transport = all(item.is_public_transport for item in items)
    if facts.claim_purpose != "clear" and not public_transport:
        concern = facts.claim_concern or "Business purpose is not clear."
        reviews.append(f"Check the business purpose: {concern}")
    goods = sum(totals.get(name, Decimal("0"))
                for name in ("equipment", "software", "services"))
    if goods > REVIEW_THRESHOLD:
        reviews.append(
            f"{goods} EUR is over the {REVIEW_THRESHOLD} EUR threshold; "
            "check that the purchase was authorised.")
    if reviews:
        return result("MANUAL_REVIEW", reviews)

    return result("APPROVED", [f"{category.capitalize()} expense of {amount} EUR "
                               "matches the claim and is within policy."])