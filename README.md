# Lease Red-Flag Analyzer

Upload a lease or freelance contract (text-based PDF) or paste the text. The app flags risky clauses
(auto-renewal, lock-in, tenant-paid structural repairs, non-refundable deposits, early-exit fees, and
more), gives a side-by-side summary of deposit, notice period and fees, and builds a negotiation
checklist from the flagged items.

## Stack

- **Backend:** FastAPI, PyMuPDF for PDF text, pymongo for storage (in-memory fallback)
- **Front end:** Streamlit MVP. The JSON API also works with a React front end.
- **Optional AI pass:** Claude reviews clauses the rules miss, when `ANTHROPIC_API_KEY` is set

## Architecture

```text
                         +---------------------------+
                        /       Contract users      /|
                       +---------------------------+ |
                       | Browser                   | |
                       +-------------+-------------+/
                                     |
                    +----------------+----------------+
                   /                                  /|
                  +----------------------------------+ |
                  |         User interfaces          | |
                  |                                  | |
                  | Streamlit UI       REST clients  |/
                  +--------+-----------------+-------+
                           |                 |
                 direct Python call     HTTP /api/*
                           |                 |
              +------------v----+   +--------v---------+
             /  review_document /|  |   FastAPI app   /|
            +------------------+ |  +----------------+ |
            | AI review flow   |/   | API + storage   |/
            +--------+---------+    +-------+--------+
                     |                      |
          +----------+-----------+          +------------------+
         /                      /|                            |
        +----------------------+ |                  +---------v---------+
        | Analysis components  | |                 / MongoDB (optional)/|
        |                      |/                 +-------------------+ |
        | Rule analyzer        |                   | In-memory fallback|/
        | PDF text extraction  |                   +------------------+
        +----------+-----------+
                   |
        +----------+-----------+
       /                      /|
      +----------------------+ |
      | Optional Claude API   |/
      | when API key is set   |
      +----------------------+
```

The Streamlit app calls the review flow directly in Python. REST clients call the
FastAPI endpoints; the API stores its results in MongoDB when configured, or in
process memory otherwise. The review flow uses the rule analyzer and PDF text
extraction, with Claude as an optional AI reviewer.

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
| `MONGODB_URI` | Store analyses in MongoDB. Without it, results live in memory. |
| `MONGODB_DB` | Database name (default `lease_analyzer`) |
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
