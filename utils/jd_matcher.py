"""Module 6: Real Job Description Matching Engine (4 separate scores)."""

from __future__ import annotations

import re
from utils.models import JDMatchReport, ProjectCaseStudy, SkillEvidenceItem
from utils.skill_engine import match_skills


def match_job_description(
    resume_text: str,
    jd_text: str,
    resume_quality_score: int,
    skills: list[SkillEvidenceItem],
    projects: list[ProjectCaseStudy],
    has_experience: bool,
) -> JDMatchReport:
    """Compare resume against a specific JD without conflating general resume quality with vacancy fit."""
    if not jd_text or not jd_text.strip():
        return JDMatchReport(
            has_jd=False,
            resume_quality_score=resume_quality_score,
            responsibility_alignment="No job description provided. Paste a JD to evaluate role-specific match.",
        )

    req_skills = match_skills(jd_text)
    skill_by_name = {s.skill: s for s in skills}

    demonstrated_match = [s for s in req_skills if s in skill_by_name and skill_by_name[s].demonstrated]
    partial_match = [s for s in req_skills if s in skill_by_name and not skill_by_name[s].demonstrated]
    missing = [s for s in req_skills if s not in skill_by_name]

    # Technical Skill Match Score (demonstrated counts full, listed-only counts 45%)
    if req_skills:
        tech_match = round(((len(demonstrated_match) + 0.45 * len(partial_match)) / len(req_skills)) * 100)
    else:
        tech_match = 50

    # Relevant projects
    req_set = {s.lower() for s in req_skills}
    rel_projects = [
        p.title for p in projects
        if any(ts.lower() in req_set for ts in p.tech_stack)
    ]

    # Seniority & Experience Relevance
    jd_lower = jd_text.lower()
    years_req = re.findall(r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?experience", jd_lower)
    req_yrs = max((int(y) for y in years_req), default=0)
    is_senior_jd = bool(re.search(r"\b(?:senior|staff|principal|lead|architect|manager)\b", jd_lower)) or req_yrs >= 4

    seniority_mismatch = "None detected"
    exp_rel = 75 if has_experience else 40
    if is_senior_jd and not has_experience:
        seniority_mismatch = f"High mismatch: JD targets Senior/{req_yrs or '4+'}+ yrs experience, while resume shows no formal work experience."
        exp_rel = 20
    elif req_yrs >= 2 and not has_experience:
        seniority_mismatch = f"Moderate mismatch: JD requests {req_yrs}+ years experience, while resume is entry-level/fresher."
        exp_rel = 35
    elif rel_projects:
        exp_rel = min(95, exp_rel + 15)

    # Responsibility keyword alignment
    resp_keywords = [w for w in ["api", "database", "frontend", "backend", "deploy", "testing", "cloud", "ml", "ai", "analytics", "security", "auth"] if w in jd_lower]
    res_lower = resume_text.lower()
    resp_hits = [w for w in resp_keywords if w in res_lower]
    resp_ratio = (len(resp_hits) / len(resp_keywords)) if resp_keywords else 0.5
    resp_text = (
        f"Aligned on {len(resp_hits)}/{len(resp_keywords)} core JD responsibility areas ({', '.join(resp_hits) or 'none'})."
        if resp_keywords else "General alignment evaluated from skills and project overlap."
    )

    jd_match_score = round(tech_match * 0.55 + exp_rel * 0.25 + (resp_ratio * 100) * 0.20)
    jd_match_score = max(0, min(100, jd_match_score))

    improvements: list[str] = []
    if missing:
        improvements.append(f"Missing required JD skills: {', '.join(missing[:6])}. Only add if you have genuine hands-on experience.")
    if partial_match:
        improvements.append(f"Skills listed but not proven in projects/work: {', '.join(partial_match[:5])}. Add concrete project evidence for these.")
    if seniority_mismatch != "None detected":
        improvements.append(seniority_mismatch)
    if not rel_projects and req_skills:
        improvements.append("None of your current projects clearly showcase the JD's required stack—highlight relevant coursework or build a targeted project.")

    return JDMatchReport(
        has_jd=True,
        resume_quality_score=resume_quality_score,
        jd_match_score=jd_match_score,
        technical_skill_match_score=tech_match,
        experience_relevance_score=exp_rel,
        required_skills=req_skills,
        demonstrated_matching_skills=demonstrated_match,
        partially_demonstrated_skills=partial_match,
        missing_skills=missing,
        relevant_projects=rel_projects,
        seniority_mismatch=seniority_mismatch,
        responsibility_alignment=resp_text,
        specific_improvements=improvements or ["Strong alignment with the target job description."],
    )
