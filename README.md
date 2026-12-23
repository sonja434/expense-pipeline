# Expense processing pipeline

Reads expense claims and their PDF receipts, and decides for each one:
APPROVED, REJECTED or MANUAL_REVIEW. The output is `results.csv`.

## Setup and run

Requires Python 3.10+. Commands are for Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root (it is ignored by Git):

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-flash-lite-latest
```

A free key is available at https://aistudio.google.com/api-keys.

```powershell
python main.py          # writes results.csv, takes about 3 minutes
python -m pytest -q     # rule tests, no API calls
```

## AI model

Google Gemini Flash-Lite through the `google-genai` SDK (Interactions API).
It has a free tier with enough daily requests for this task, and supports
JSON output that follows a schema.

## How results are produced

The AI reports what a document says. The code decides what happens.

1. `csv_io.py` loads the claims and `pdf_reader.py` extracts the PDF text.
2. Duplicates are found by SHA-256 of the file and of the normalized text.
3. `ai_service.py` sends the text and claim description to Gemini. The claimed
   amount is not sent, so the document amount is read independently.
4. `validation.py` checks the response against the schema.
5. `policy.py` applies the rules, and `main.py` writes the results.

The expense policy is implemented as code in `policy.py`, with the limits as
constants at the top. A client meal is one where the claim names the client.

Rules are applied in this order:

1. Manual review if the data cannot be trusted: duplicate, credit note,
   non-EUR currency, missing total, line items not matching the total, or
   claimed amount not matching the document.
2. Rejected if a rule is clearly broken: only alcohol, only personal items,
   meal over the limit, or accommodation over the nightly limit.
3. Manual review if a person must judge: some alcohol or personal items,
   unclear or doubtful purpose, or goods and services over 200 EUR.
4. Otherwise approved.

## Interpretations of the policy

- All copies of a duplicated document go to manual review.
- Limits apply to the relevant line items, so a hotel bill with dinner and
  parking is not compared as one total against the room limit.
- There is no partial reimbursement. A meal or room over the limit rejects the
  claim, and mixed alcohol or personal items go to a reviewer.
- Equipment, software and services on one document are added together for the
  200 EUR threshold.
- Public transport is not questioned on business purpose.
- No exchange rates are assumed.

## Reliability

- At least 4.5 seconds between requests (under 15 per minute).
- Timeouts, connection errors, 429 and 5xx are retried with exponential
  backoff, at most 5 attempts. The SDK may also retry some errors itself.
- A claim that cannot be processed becomes MANUAL_REVIEW and the run continues.
  Its category and amount are then placeholders.
- HTTP 401, 403 and 404 errors stop the run. Other permanent errors mark each
  claim MANUAL_REVIEW, so check the log after a run.

## Limitations and improvements

- Alcohol, personal items, client name and business purpose depend on the
  model's judgement, which can vary between runs.
- Scanned PDFs without text are not read; OCR or PDF input would fix that.
- Duplicate detection covers one run only and misses re-scanned copies.
  Comparing vendor and receipt number against stored history would help.
- Cache AI responses so rule changes do not need new API calls.
- Add tests for retries and invalid AI responses using a mocked API.

## Regression testing (not implemented)

- Keep a human-verified `expected.csv` with category, amount and decision for
  all 40 claims.
- After any prompt or model change, run the pipeline and compare those three
  columns. Ignore reasoning, since wording varies.
- Treat any change from REJECTED or MANUAL_REVIEW to APPROVED as blocking.
- Repeat the run a few times to find unstable answers.
- Record the exact model version, because the `latest` alias can change.
- The unit tests cover the rules separately from the AI.