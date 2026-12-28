# Lease Red-Flag Analyzer

Upload a lease or freelance contract (text-based PDF) or paste the text. The app flags risky clauses
(auto-renewal, lock-in, tenant-paid structural repairs, non-refundable deposits, early-exit fees, and
more), gives a side-by-side summary of deposit, notice period and fees, and builds a negotiation
checklist from the flagged items.

## Stack

- **Backend:** FastAPI, PyMuPDF for PDF text, SQLite for accounts and history
- **Front end:** Streamlit MVP. The JSON API also works with a React front end.
- **Optional AI pass:** Claude reviews clauses the rules miss, when `ANTHROPIC_API_KEY` is set

## Architecture

```text
       Contract users
             |
       +-----+------+
       |            |
   Streamlit UI  REST clients
       |            |
       |        FastAPI endpoints
       |            |
       +-----+------+
             |
       review_document
             |
    +--------+---------+
    |                  |
 Rule analyzer   PDF text extraction
    |
 Optional Claude API (when configured)

 Accounts and review history -> SQLite
```

The Streamlit app calls the review flow directly in Python. REST clients call the
FastAPI endpoints, which authenticate users and store accounts and review history
in SQLite. The review flow uses the rule analyzer and PDF text extraction, with
Claude as an optional AI reviewer.
## Run it

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# API (http://localhost:8000/docs)
uvicorn app.main:app --reload

# Front end, in a second terminal
cd ../frontend
streamlit run streamlit_app.py
```

Optional environment variables:

| Variable | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | Enable the AI review pass |
| `LLM_MODEL` | Model for the AI pass (default `claude-opus-5-6`) |
| `CORS_ORIGINS` | Comma-separated origins for a React front end |

## API

| Method | Path | Body | Returns |
|---|---|---|---|
| POST | `/api/analyses` | multipart PDF | stored analysis (201) |
| POST | `/api/analyses/text` | `{"text": "..."}` | stored analysis (201) |
| GET | `/api/analyses/{id}` | | stored analysis |
| GET | `/api/health` | | status and storage mode |

## Tests

```bash
cd backend && python -m pytest
```

## Limits and next steps

- Scanned PDFs are rejected. Add OCR (pytesseract on rasterized pages) to handle them.
- Rules are regex-based and tuned to common English lease wording. Expand the rule list per market.
- Caps on deposits and notice periods vary by jurisdiction. The app flags these but does not check local law.
- This is not legal advice.

## Sample contracts

`samples/` has three PDFs: a risky lease (expect high risk), a fair lease (expect no flags) and a
freelance agreement. Regenerate them with `python samples/make_samples.py` (needs `reportlab`).

## Version 2

With `ANTHROPIC_API_KEY` set, Claude is the main reviewer and reads PDFs directly, including scans. Quotes are checked against the text layer. Measure accuracy with `python evaluate.py`. No model is 100% accurate.
## Version 3: sign-in and admin

Run from the project folder:

```bash
pip install -r backend/requirements.txt
python create_admin.py                      # once: makes you the admin
streamlit run frontend/streamlit_app.py
```

Users and their reviews are stored in `data/app.db`. The API uses the same email and password (HTTP Basic),
so put it behind HTTPS before exposing it. Sign-in ends when the browser page is refreshed.
