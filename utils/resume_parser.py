"""Resume parsing and basic profile/skill extraction utilities."""

from __future__ import annotations

import io
import re
from typing import BinaryIO

from docx import Document
from pypdf import PdfReader
import pdfplumber


COMMON_SKILLS = [
    "Python", "JavaScript", "TypeScript", "Java", "C++", "C", "C#", "Go", "Rust",
    "HTML", "CSS", "React", "React.js", "Next.js", "Tailwind CSS", "Angular", "Vue",
    "Node.js", "Express.js", "FastAPI", "Django", "Flask", "Streamlit",
    "MongoDB", "SQL", "MySQL", "PostgreSQL", "SQLite", "Redis",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Git", "GitHub",
    "REST", "RESTful APIs", "GraphQL", "Machine Learning", "Deep Learning",
    "NLP", "Gemini", "LLM", "OOP", "DBMS", "Data Structures", "Algorithms",
]


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes using pypdf with pdfplumber fallback."""
    text_parts: list[str] = []
    try:
        reader = PdfReader(io.BytesIO(file_bytes))
        for page in reader.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_parts.append(page_text.strip())
    except Exception:
        text_parts = []

    combined = "\n\n".join(text_parts).strip()
    if len(combined) >= 50:
        return combined

    # Fallback to pdfplumber for complex layouts
    plumber_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text.strip():
                plumber_parts.append(page_text.strip())
    return "\n\n".join(plumber_parts).strip()


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from DOCX bytes."""
    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
            if cells:
                paragraphs.append(" | ".join(cells))
    return "\n".join(paragraphs).strip()


def parse_resume_file(uploaded_file: BinaryIO, filename: str) -> str:
    """Parse an uploaded resume file (.pdf, .docx, .txt) into plain text."""
    raw_bytes = uploaded_file.read()
    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)

    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "pdf":
        return extract_text_from_pdf(raw_bytes)
    if ext == "docx":
        return extract_text_from_docx(raw_bytes)
    if ext in {"txt", "md"}:
        return raw_bytes.decode("utf-8", errors="replace").strip()
    raise ValueError(f"Unsupported file format: .{ext}. Please upload PDF, DOCX, or TXT.")


def extract_profile_hints(resume_text: str) -> dict:
    """Extract basic contact details and matched skills from resume text."""
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", resume_text)
    phone_match = re.search(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}", resume_text)

    lower_text = resume_text.lower()
    detected_skills = []
    for skill in COMMON_SKILLS:
        pattern = r"(?<![A-Za-z0-9])" + re.escape(skill.lower()) + r"(?![A-Za-z0-9])"
        if re.search(pattern, lower_text):
            detected_skills.append(skill)

    lines = [ln.strip() for ln in resume_text.splitlines() if ln.strip()]
    candidate_name = lines[0] if lines and len(lines[0].split()) <= 5 else "Candidate"

    return {
        "name": candidate_name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "skills": detected_skills,
    }
