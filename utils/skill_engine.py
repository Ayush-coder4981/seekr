"""Module 2: Advanced 5-Tier Skill Verification & Evidence Engine."""

from __future__ import annotations

import re
from utils.models import SkillEvidenceItem


SKILL_TAXONOMY: dict[str, list[str]] = {
    "Programming Languages": ["Python", "JavaScript", "TypeScript", "Java", "C++", "C", "C#", "Go", "Rust", "PHP", "Kotlin", "Swift", "VB.NET", "MATLAB"],
    "Frontend Technologies": ["HTML", "CSS", "React", "React.js", "Next.js", "Angular", "Vue", "Tailwind CSS", "Bootstrap", "Redux"],
    "Backend Technologies": ["Node.js", "Express.js", "Django", "Flask", "FastAPI", "Spring Boot", "GraphQL", "REST", "RESTful APIs", "Microservices"],
    "Databases": ["MongoDB", "SQL", "MySQL", "PostgreSQL", "SQLite", "Redis", "Firebase", "DynamoDB"],
    "Frameworks & Libraries": ["Streamlit", "TensorFlow", "PyTorch", "Scikit-learn", "Pandas", "NumPy", "LangChain", "Prisma", "Mongoose"],
    "Development Tools": ["Git", "GitHub", "GitLab", "Docker", "Kubernetes", "Jenkins", "CI/CD", "Postman", "Jest", "PyTest", "Linux", "Vite"],
    "Cloud & Deployment": ["AWS", "GCP", "Azure", "Vercel", "Netlify", "Render", "Nginx", "Terraform"],
    "Relevant Domain Knowledge": ["OOP", "DBMS", "Data Structures", "Algorithms", "System Design", "Machine Learning", "Deep Learning", "NLP", "Gemini", "LLM", "Agile", "Data Analysis", "UI/UX", "Figma", "Power BI", "Tableau"],
}

ALL_SKILLS: list[str] = list(dict.fromkeys(s for group in SKILL_TAXONOMY.values() for s in group))

DEPTH_SIGNALS = re.compile(
    r"\b(?:architect|pipeline|index|jwt|auth|async|webhook|cache|schema|middleware|deploy|docker|ci/cd|pytest|jest|optimiz|latenc|throughput|pagination|rate[- ]?limit|rbac|oauth)\w*",
    re.I,
)


def _skill_category(skill: str) -> str:
    for cat, items in SKILL_TAXONOMY.items():
        if skill in items:
            return cat
    return "Relevant Domain Knowledge"


def _skill_regex(skill: str) -> re.Pattern[str]:
    return re.compile(r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])", re.I)


def match_skills(text: str) -> list[str]:
    lower = text.lower()
    return [sk for sk in ALL_SKILLS if _skill_regex(sk).search(lower)]


def verify_skills(full_text: str, sections: dict[str, list[str]]) -> list[SkillEvidenceItem]:
    """
    Classify every detected skill into one of 5 evidence tiers:
    1. Strongly Demonstrated
    2. Demonstrated
    3. Listed (skills section only)
    4. Mentioned (summary/education/certifications only)
    5. Unverified (no implementation evidence)
    """
    detected = match_skills(full_text)
    skills_blob = " ".join(sections.get("skills", [])).lower()
    evidence_lines = sections.get("projects", []) + sections.get("experience", [])
    other_lines = sections.get("summary", []) + sections.get("education", []) + sections.get("certifications", [])

    results: list[SkillEvidenceItem] = []
    for sk in detected:
        pat = _skill_regex(sk)
        in_skills = bool(pat.search(skills_blob))
        matching_ev = [ln.lstrip("-•*▪◦ ").strip() for ln in evidence_lines if pat.search(ln.lower())]
        matching_other = [ln.strip() for ln in other_lines if pat.search(ln.lower())]

        if matching_ev:
            strong_ev = [ln for ln in matching_ev if DEPTH_SIGNALS.search(ln) or len(ln) >= 75]
            if len(matching_ev) >= 2 or strong_ev:
                classification = "Strongly Demonstrated"
                depth = "Backed by concrete implementation details in projects/experience."
            else:
                classification = "Demonstrated"
                depth = "Used in project/experience, but needs deeper technical implementation details."
            evidence_text = matching_ev[0][:150]
            demonstrated = True
        elif in_skills:
            classification = "Unverified"
            evidence_text = "Appears only in the Technical Skills list."
            depth = "Listed without project or work evidence—cannot verify proficiency."
            demonstrated = False
        elif matching_other:
            classification = "Mentioned"
            evidence_text = matching_other[0][:140]
            depth = "Mentioned in summary/education/certifications without implementation proof."
            demonstrated = False
        else:
            classification = "Listed"
            evidence_text = "Present in resume text without project/work context."
            depth = "Insufficient evidence to assess proficiency."
            demonstrated = False

        results.append(
            SkillEvidenceItem(
                skill=sk,
                category=_skill_category(sk),
                classification=classification,
                listed_in_skills=in_skills,
                demonstrated=demonstrated,
                evidence=evidence_text,
                technical_depth=depth,
            )
        )
    return results
