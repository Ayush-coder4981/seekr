"""Public API for Seekr's existing deterministic Python intelligence engine."""
from __future__ import annotations

import hashlib
import os
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from utils.document_processor import process_resume_document
from utils.evaluator import evaluate_resume_strict
from utils.version_compare import compare_resume_versions

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))
ALLOWED_TYPES = {"pdf", "docx", "txt", "md"}

app = FastAPI(title="Seekr API", version="3.0.0", description="Evidence-backed resume intelligence API")
origins = [value.strip() for value in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if value.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class TextAuditRequest(BaseModel):
    resume_text: str = Field(min_length=40, max_length=250_000)
    target_role: str = Field(default="", max_length=180)
    job_description: str = Field(default="", max_length=30_000)

class VersionCompareRequest(BaseModel):
    before: dict
    after: dict
    before_label: str = "Earlier version"
    after_label: str = "Current version"

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "engine": "seekr-deterministic-v2"}

@app.post("/api/audit/text")
def audit_text(payload: TextAuditRequest) -> dict:
    try:
        result = evaluate_resume_strict(payload.resume_text, payload.job_description, payload.target_role)
        result["document"] = {"name": "Pasted resume", "sha256": hashlib.sha256(payload.resume_text.encode()).hexdigest()}
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@app.post("/api/audit/file")
async def audit_file(
    file: UploadFile = File(...), target_role: str = Form(""), job_description: str = Form("")
) -> dict:
    suffix = (file.filename or "").rsplit(".", 1)[-1].lower()
    if suffix not in ALLOWED_TYPES:
        raise HTTPException(status_code=415, detail="Upload a PDF, DOCX, TXT, or Markdown resume.")
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=422, detail="The uploaded file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="The file is larger than the 5 MB limit.")
    try:
        # Use an in-memory upload object: resumes are not persisted by this API.
        from io import BytesIO
        stream = BytesIO(raw)
        text, extraction = process_resume_document(stream, file.filename or f"resume.{suffix}")
        result = evaluate_resume_strict(text, job_description, target_role, extraction_report=extraction)
        result["document"] = {"name": file.filename or "resume", "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="We couldn't read that resume. Try a text-based PDF or DOCX.") from exc

@app.post("/api/versions/compare")
def compare_versions(payload: VersionCompareRequest) -> dict:
    try:
        report = compare_resume_versions(payload.before, payload.after, payload.before_label, payload.after_label)
        return report.model_dump() if hasattr(report, "model_dump") else report.dict()
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Both complete audit results are required for comparison.") from exc
