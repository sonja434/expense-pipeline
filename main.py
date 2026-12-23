import logging

import config
from ai_service import request_extraction
from csv_io import load_claims, write_results
from models import Result
from pdf_reader import read_document
from policy import decide, find_duplicates, money
from validation import parse_extraction

FATAL_STATUSES = {401, 403, 404}  # bad key or model: every claim would fail


def failed(claim, reason: str, duplicate_ids: list[int]) -> Result:
    if duplicate_ids:
        reason += f" Also the same document as claim(s) {duplicate_ids}."
    return Result(claim.id, "other", money(claim.amount_eur), "MANUAL_REVIEW",
                  f"Could not process automatically: {reason} Check the document "
                  "manually; category and amount are placeholders.")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if not config.API_KEY:
        raise SystemExit("GEMINI_API_KEY is not set in .env")

    claims = load_claims(config.CLAIMS_PATH)
    documents = {}
    for claim in claims:
        try:
            documents[claim.id] = read_document(config.DOCUMENTS_DIR / claim.document)
        except Exception as error:
            logging.error("Claim %s: cannot read PDF: %s", claim.id, error)
    duplicates = find_duplicates(documents)

    results = []
    for claim in claims:
        duplicate_ids = duplicates.get(claim.id, [])
        document = documents.get(claim.id)
        if document is None or not document.text:
            results.append(failed(claim, "PDF is unreadable or empty.", duplicate_ids))
            continue
        try:
            raw = request_extraction(document.text, claim.description)
            result = decide(claim, parse_extraction(raw), duplicate_ids)
        except Exception as error:
            if getattr(error, "status_code", None) in FATAL_STATUSES:
                raise SystemExit(f"API configuration error: {error}")
            logging.error("Claim %s failed: %s", claim.id, error)
            result = failed(claim, f"{type(error).__name__}.", duplicate_ids)
        results.append(result)
        logging.info("Claim %s: %s", claim.id, result.decision)

    write_results(config.RESULTS_PATH, results)
    logging.info("Saved %s results to %s", len(results), config.RESULTS_PATH.name)


if __name__ == "__main__":
    main()