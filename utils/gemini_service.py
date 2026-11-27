"""Gemini API integration for strict resume analysis and grounded cover letter generation."""

from __future__ import annotations

import json
import os
from typing import Any

from pydantic import BaseModel, Field

from utils.evaluator import evaluate_resume_strict
from utils.resume_parser import extract_profile_hints


DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


class ResumeAnalysisOverlay(BaseModel):
    summary: str = Field(description="Honest, evidence-based executive evaluation of the resume")
    strengths: list[str] = Field(description="Only genuinely verified strengths from the resume")
    improvement_suggestions: list[str] = Field(description="Top 5 specific, non-generic fixes without fabricated metrics")


def _get_genai_client(api_key: str | None = None):
    key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    if not key:
        return None
    from google import genai
    return genai.Client(api_key=key)


def analyze_resume(
    resume_text: str,
    job_description: str = "",
    target_role: str = "",
    api_key: str | None = None,
    model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """Run strict 100-point evaluation, optionally enriched with live Gemini AI critique."""
    if not resume_text or len(resume_text.strip()) < 40:
        raise ValueError("Resume text is too short to analyze.")

    # Always run deterministic strict 100-point rubric first (prevents score inflation & validates resume)
    base = evaluate_resume_strict(
        text=resume_text,
        job_description=job_description,
        target_role=target_role,
    )

    client = _get_genai_client(api_key)
    if client is None:
        return base

    from google.genai import types

    prompt = f"""You are a strict technical recruiter and ATS specialist.
Evaluate this resume honestly without inflating scores or inventing fake metrics.
Target Role: "{target_role or 'Not specified'}"
Local 100-Point Rubric Score: {base['ats_score']}/100 ({base['band']}) — Market Readiness: {base['market_readiness']}

Target Job Description:
{job_description.strip() or "Not provided"}

Candidate Resume:
{resume_text}

Provide a concise, evidence-grounded summary, genuinely verified strengths, and the top 5 highest-impact fixes."""

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ResumeAnalysisOverlay,
            temperature=0.2,
        ),
    )
    overlay = json.loads(response.text)
    base["summary"] = overlay.get("summary", base["summary"])
    if overlay.get("strengths"):
        base["strengths"] = overlay["strengths"]
    if overlay.get("improvement_suggestions"):
        base["improvement_suggestions"] = overlay["improvement_suggestions"][:5]
    base["mode"] = f"Live Gemini ({model}) + Strict 100-Pt Rubric"
    return base


def generate_cover_letter(
    resume_text: str,
    company_name: str,
    target_role: str,
    job_description: str = "",
    candidate_name: str = "",
    tone: str = "Professional",
    api_key: str | None = None,
    model: str = DEFAULT_MODEL,
) -> dict[str, str]:
    """Generate a tailored cover letter grounded strictly in the uploaded resume."""
    if not resume_text or len(resume_text.strip()) < 40:
        raise ValueError("Resume text is required to generate a cover letter.")

    hints = extract_profile_hints(resume_text)
    name = candidate_name.strip() or hints["name"]

    client = _get_genai_client(api_key)
    if client is None:
        top_skills = ", ".join(hints["skills"][:6]) if hints["skills"] else "my technical and problem-solving background"
        letter = f"""Dear Hiring Team at {company_name},

I am writing to express my interest in the {target_role} position at {company_name}. With hands-on experience in {top_skills}, I focus on building reliable, maintainable software tailored to real user needs.

My background combines practical project implementation with strong foundational engineering skills. I would welcome the opportunity to discuss how my experience can support {company_name}'s upcoming goals.

Thank you for your time and consideration.

Sincerely,
{name}"""
        return {"cover_letter": letter, "mode": f"Offline Grounded Draft ({tone})"}

    prompt = f"""Write a tailored cover letter for {name} applying for "{target_role}" at "{company_name}".
Tone: {tone}. Length: 3 concise paragraphs (under 300 words).
Rules: Ground every claim strictly in the resume below. NEVER invent user counts, revenue, percentages, or unmentioned experience.

Target Job Description:
{job_description.strip() or "Not provided"}

Candidate Resume:
{resume_text}
"""
    response = client.models.generate_content(model=model, contents=prompt)
    return {"cover_letter": response.text.strip(), "mode": f"Live Gemini ({model})"}
