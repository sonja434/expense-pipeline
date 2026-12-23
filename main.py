from config import CLAIMS_PATH, DOCUMENTS_DIR
from csv_io import load_claims
from pdf_reader import read_document


def main() -> None:
    claims = load_claims(CLAIMS_PATH)
    documents = {}

    for claim in claims:
        try:
            documents[claim.id] = read_document(DOCUMENTS_DIR / claim.document)
        except Exception as error:
            print(f"Claim {claim.id}: cannot read {claim.document}: {error}")

    empty = [claim_id for claim_id, doc in documents.items() if not doc.text]
    print(f"Claims: {len(claims)}, PDFs read: {len(documents)}, empty: {empty}")

    for attribute in ("file_hash", "text_hash"):
        groups = {}
        for claim_id, doc in documents.items():
            key = getattr(doc, attribute)
            if key:
                groups.setdefault(key, []).append(claim_id)
        print(attribute, "duplicates:", [ids for ids in groups.values() if len(ids) > 1])


if __name__ == "__main__":
    main()