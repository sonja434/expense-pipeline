import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from models import Claim, Result


def load_claims(path: Path) -> list[Claim]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return [
            Claim(
                id=int(row["id"]),
                employee=row["employee"],
                submitted_date=date.fromisoformat(row["submitted_date"]),
                amount_eur=Decimal(row["amount_eur"]),
                description=row["description"].strip(),
                document=row["document"].strip(),
            )
            for row in csv.DictReader(file)
        ]

def write_results(path: Path, results: list[Result]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "category", "amount_eur", "decision", "reasoning"])
        for r in results:
            writer.writerow([r.id, r.category, f"{r.amount_eur:.2f}",
                             r.decision, r.reasoning])