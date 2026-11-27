"""Module 3: Advanced Project Intelligence (14-dimension case study audit)."""

from __future__ import annotations

import re
from utils.models import ProjectCaseStudy
from utils.skill_engine import match_skills


PROJECT_DIMENSIONS: list[tuple[str, re.Pattern[str]]] = [
    ("Problem Identification", re.compile(r"\b(?:solv|enabl|allow|prevent|automat|address|eliminat|help\w+\s+users|discover|evaluat)\w*", re.I)),
    ("Solution Architecture", re.compile(r"\b(?:architect|pipeline|microservice|modular|mvc|event[- ]?driven|workflow|multi[- ]?role|centralized|distributed)\b", re.I)),
    ("Technology Selection", re.compile(r"\b(?:python|react|node|express|mongodb|postgres|mysql|fastapi|django|streamlit|docker|redis|aws|next\.js|java|typescript)\b", re.I)),
    ("Frontend Implementation", re.compile(r"\b(?:react|next\.js|html|css|tailwind|ui|interface|dashboard|frontend|responsive|portal|streamlit)\b", re.I)),
    ("Backend Implementation", re.compile(r"\b(?:node\.js|express|fastapi|django|flask|backend|server|service|worker|webhook|middleware)\b", re.I)),
    ("Database Design", re.compile(r"\b(?:mongodb|sql|mysql|postgresql|redis|schema|database|index|collection|table|query|model)\b", re.I)),
    ("API Development", re.compile(r"\b(?:api|rest|restful|graphql|endpoint|webhook|http|integration|sdk)\b", re.I)),
    ("Authentication & Authorization", re.compile(r"\b(?:auth|jwt|oauth|rbac|role[- ]?based|login|session|permission|admin\s+panel)\b", re.I)),
    ("Error Handling", re.compile(r"\b(?:error\s+handl|fallback|validation|exception|retry|timeout|graceful|edge\s+case)\b", re.I)),
    ("Deployment", re.compile(r"\b(?:deploy|docker|aws|gcp|azure|vercel|netlify|render|nginx|ci/cd|github\s+actions|live|production|hosted)\b", re.I)),
    ("Testing", re.compile(r"\b(?:test|pytest|jest|unit\s+test|integration\s+test|coverage|benchmark|qa)\b", re.I)),
    ("Performance", re.compile(r"\b(?:latency|p95|throughput|requests/sec|cache|caching|optimiz|async|fast|concurrent|scale|pagination)\b", re.I)),
    ("Candidate Contribution", re.compile(r"\b(?:built|engineered|architected|designed|developed|implemented|automated|led|owned)\b", re.I)),
    ("Project Completeness", re.compile(r"(?:https?://|github\.com|\b(?:end[- ]?to[- ]?end|payment|workflow|export|download|report)\b)", re.I)),
]

WEAK_PATTERNS = [
    (re.compile(r"\bdeveloped a full[- ]?stack (?:web )?application\b", re.I), "Developed a full-stack application"),
    (re.compile(r"\bbuilt a responsive website\b", re.I), "Built a responsive website"),
    (re.compile(r"\bworked on apis?\b", re.I), "Worked on APIs"),
    (re.compile(r"\bused react and node\.?js\b", re.I), "Used React and Node.js"),
    (re.compile(r"\bcreated a database management system\b", re.I), "Created a database management system"),
]


def _normalize_for_dup(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{4,}", text.lower()))


def audit_projects(project_lines: list[str]) -> tuple[list[ProjectCaseStudy], int]:
    """Audit each project as an independent technical case study; return (case_studies, project_quality_score_100)."""
    if not project_lines:
        return [], 0

    raw_projects: list[dict] = []
    cur = None
    for ln in project_lines:
        is_bullet = ln.startswith(("-", "•", "*", "▪", "◦"))
        if not is_bullet and len(ln) <= 130:
            if cur:
                raw_projects.append(cur)
            cur = {"title": ln, "bullets": []}
        else:
            if not cur:
                cur = {"title": "Unnamed Project", "bullets": []}
            cur["bullets"].append(re.sub(r"^[-•*▪◦]\s*", "", ln).strip())
    if cur:
        raw_projects.append(cur)

    studies: list[ProjectCaseStudy] = []
    seen_token_sets: list[set[str]] = []

    for proj in raw_projects:
        blob = f"{proj['title']} {' '.join(proj['bullets'])}"
        tokens = _normalize_for_dup(blob)
        is_dup = False
        for prev in seen_token_sets:
            if tokens and prev:
                overlap = len(tokens & prev) / max(1, min(len(tokens), len(prev)))
                if overlap >= 0.72:
                    is_dup = True
                    break
        seen_token_sets.append(tokens)

        present = [name for name, pat in PROJECT_DIMENSIONS if pat.search(blob)]
        missing = [name for name, pat in PROJECT_DIMENSIONS if not pat.search(blob)]
        weak = [lbl for pat, lbl in WEAK_PATTERNS if pat.search(blob)]
        stack = match_skills(blob)

        # Score 0..100 based on technical coverage & clarity (never inflated)
        raw_score = (len(present) / len(PROJECT_DIMENSIONS)) * 82.0
        if len(proj["bullets"]) >= 2:
            raw_score += 10.0
        elif len(proj["bullets"]) == 1:
            raw_score += 4.0
        if re.search(r"https?://|github\.com", blob, re.I):
            raw_score += 8.0
        raw_score -= len(weak) * 12.0
        if is_dup:
            raw_score = min(raw_score, 30.0)

        score = max(5, min(100, round(raw_score)))
        verdict = "Strong Case Study" if score >= 75 else "Moderate Depth" if score >= 50 else "Weak / Surface-Level"

        recs: list[str] = []
        if is_dup:
            recs.append("Duplicate or heavily overlapping project description detected—replace with a distinct project or merge bullets.")
        if weak:
            recs.append(f"Replace generic phrasing ({', '.join(weak)}) with concrete architectural decisions and modules you owned.")
        priority_missing = [m for m in ["Error Handling", "Testing", "Deployment", "Authentication & Authorization", "Database Design", "Performance"] if m in missing]
        if priority_missing:
            recs.append(f"Document missing engineering depth where applicable: {', '.join(priority_missing[:3])} (only include what you actually built).")
        if not re.search(r"https?://|github\.com", blob, re.I):
            recs.append("Add a clickable GitHub repository or live demo link for recruiter verification.")

        studies.append(
            ProjectCaseStudy(
                title=proj["title"],
                score=score,
                verdict=verdict,
                tech_stack=stack,
                bullet_count=len(proj["bullets"]),
                dimensions_present=present,
                dimensions_missing=missing,
                weak_statements=weak,
                is_duplicate=is_dup,
                recommendations=recs or ["Well-documented technical implementation across core engineering dimensions."],
            )
        )

    avg_proj_score = round(sum(s.score for s in studies) / len(studies))
    return studies, avg_proj_score
