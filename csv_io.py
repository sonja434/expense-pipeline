import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from models import Claim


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