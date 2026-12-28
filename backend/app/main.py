"""FastAPI service: upload a lease PDF (or paste text) and get red flags, a summary and a checklist."""
import os

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from app import users
from app.ai import review_document

MAX_BYTES = 10 * 1024 * 1024

app = FastAPI(title="Lease Red-Flag Analyzer", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:8501").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBasic()


def current_user(credentials: HTTPBasicCredentials = Depends(security)) -> dict:
    try:
        return users.authenticate(credentials.username, credentials.password)
    except ValueError as exc:
        raise HTTPException(401, str(exc), headers={"WWW-Authenticate": "Basic"}) from exc


def _review_and_save(user, filename, **source):
    try:
        result = review_document(**source)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"id": users.save_review(user["id"], filename, result), "filename": filename, "result": result}


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/analyses", status_code=201)
def analyze_upload(file: UploadFile = File(...), user: dict = Depends(current_user)):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Upload a PDF file.")
    data = file.file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 10 MB.")
    return _review_and_save(user, file.filename, pdf=data)


class TextIn(BaseModel):
    text: str
    filename: str = "pasted-text"


@app.post("/api/analyses/text", status_code=201)
def analyze_pasted(body: TextIn, user: dict = Depends(current_user)):
    return _review_and_save(user, body.filename, text=body.text)


@app.get("/api/analyses/{analysis_id}")
def get_analysis(analysis_id: int, user: dict = Depends(current_user)):
    for review in users.list_reviews(user["id"]):
        if review["id"] == analysis_id:
            return review
    raise HTTPException(404, "Analysis not found.")
