"""Seekr V2 Orchestrator: Strict 100-Point Evaluation + Modules 1-9."""

from __future__ import annotations

import re
from typing import Any

from utils.document_processor import analyze_extraction_quality
from utils.improvement_studio import generate_improvement_suggestions
from utils.jd_matcher import match_job_description
from utils.models import ConfidenceIndicators, ExtractionQualityReport
from utils.project_intelligence import audit_projects
from utils.recruiter_sim import simulate_recruiters
from utils.skill_engine import SKILL_TAXONOMY, match_skills, verify_skills



def _dump(obj):
    return obj.model_dump() if hasattr(obj, 'model_dump') else obj.dict()

GENERIC_SUMMARY_WORDS = [
    "passionate", "hardworking", "hard-working", "dedicated", "self-motivated",
    "detail-oriented", "team player", "go-getter", "synergy", "dynamic", "results-driven", "fast learner",
]


def validate_is_resume(text: str) -> tuple[bool, str]:
    lower = text.lower()
    collapsed = re.sub(r"(?<=\b[a-z])\s+(?=[a-z]\b)", "", lower)
    non_resume = [
        "tax invoice", "invoice no", "invoice number", "bill to", "ship to",
        "subtotal", "grand total", "amount due", "balance due", "gstin",
        "cgst", "sgst", "igst", "receipt", "order id", "payment terms", "unit price",
    ]
    resume_terms = [
        "education", "experience", "skills", "projects", "summary", "objective",
        "work history", "employment", "university", "college", "b.tech", "bsc",
        "bachelor", "master", "degree", "internship", "certifications", "linkedin", "github",
    ]
    bad = [t for t in non_resume if t in lower]
    good = [t for t in resume_terms if t in lower or t in collapsed]
    if len(bad) >= 2 and len(good) < 3:
        return False, f"Document appears to be an invoice or bill (detected: {', '.join(bad[:4])}), not a resume."
    if len(good) < 2:
        return False, "No standard resume sections (Education, Experience, Projects, Skills) were detected."
    return True, "Valid resume document."


def parse_sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    sections: dict[str, list[str]] = {
        k: [] for k in ["header", "summary", "education", "experience", "projects", "skills", "achievements", "certifications"]
    }
    patterns = [
        ("summary", re.compile(r"^(?:professional\s+summary|summary|career\s+objective|objective|profile)\b", re.I)),
        ("education", re.compile(r"^(?:education|academic\s+background|qualifications)\b", re.I)),
        ("experience", re.compile(r"^(?:work\s+experience|professional\s+experience|experience|internships?|employment\s+history)\b", re.I)),
        ("projects", re.compile(r"^(?:projects?|key\s+projects|academic\s+projects|personal\s+projects)\b", re.I)),
        ("skills", re.compile(r"^(?:technical\s+skills|skills|core\s+competencies|technologies)\b", re.I)),
        ("achievements", re.compile(r"^(?:achievements?|awards?|honors?|accomplishments?)\b", re.I)),
        ("certifications", re.compile(r"^(?:certifications?|licenses?|courses?)\b", re.I)),
    ]
    current = "header"
    for ln in lines:
        clean = re.sub(r"[:\-–—_]+$", "", ln).strip()
        collapsed = re.sub(r"(?<=\b[A-Za-z])\s+(?=[A-Za-z]\b)", "", clean)
        found = None
        if len(collapsed) <= 42:
            for key, pat in patterns:
                if pat.search(clean) or pat.search(collapsed):
                    found = key
                    break
        if found:
            current = found
        else:
            sections[current].append(ln)
    return lines, sections


def compute_confidence(
    ext_report: ExtractionQualityReport,
    demonstrated_count: int,
    listed_count: int,
    project_count: int,
    has_experience: bool,
) -> ConfidenceIndicators:
    """Module 9: Three separate confidence indicators (Extraction, Evidence, Evaluation)."""
    ext_conf = ext_report.extraction_confidence

    if ext_report.is_scanned_or_empty:
        ev_conf = "Low"
    elif (project_count >= 1 or has_experience) and demonstrated_count >= 2:
        ev_conf = "High"
    elif listed_count >= 3 or project_count >= 1:
        ev_conf = "Medium"
    else:
        ev_conf = "Low"

    # Evaluation confidence: high if extraction is clean even when resume quality is poor!
    if ext_conf == "Low":
        eval_conf = "Low"
        expl = "Document extraction was incomplete or noisy, limiting evaluation certainty."
    elif ext_conf == "Medium":
        eval_conf = "Medium"
        expl = "Document extracted with minor layout risks; verify formatting manually."
    else:
        eval_conf = "High" if ev_conf in {"High", "Medium"} else "Medium"
        expl = "Text extracted cleanly, allowing reliable assessment of both strengths and gaps."

    return ConfidenceIndicators(
        extraction_confidence=ext_conf,
        evidence_confidence=ev_conf,
        evaluation_confidence=eval_conf,
        explanation=expl,
    )


def evaluate_resume_strict(
    text: str,
    job_description: str = "",
    target_role: str = "",
    page_count: int = 1,
    extraction_report: ExtractionQualityReport | None = None,
) -> dict[str, Any]:
    """Run full Seekr V2 structured extraction, 10-category scoring, and all intelligence modules."""
    ext = extraction_report or analyze_extraction_quality(text, "text", page_count)

    # Scanned / empty PDF check before rejecting as non-resume
    if ext.is_scanned_or_empty:
        raise ValueError("Scanned or empty PDF detected—no selectable text could be extracted. Enable OCR or upload a text-based PDF.")

    valid, reason = validate_is_resume(text)
    if not valid:
        raise ValueError(reason)

    lines, sections = parse_sections(text)
    lower = text.lower()
    word_count = ext.word_count

    # Contact & Hyperlinks
    email_m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_m = re.search(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4}", text)
    email = email_m.group(0) if email_m else ""
    phone = phone_m.group(0).strip() if phone_m else ""
    all_links = " ".join(ext.detected_hyperlinks) + " " + text
    has_gh_url = bool(re.search(r"https?://(?:www\.)?github\.com/[A-Za-z0-9_-]+", all_links, re.I))
    has_li_url = bool(re.search(r"https?://(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+", all_links, re.I))
    has_port_url = bool(re.search(r"https?://(?!(?:www\.)?(?:github|linkedin)\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}", all_links, re.I))

    candidate_name = "Candidate"
    for ln in lines[:4]:
        if "@" not in ln and not re.search(r"http|www\.|resume|curriculum", ln, re.I) and len(ln.split()) <= 5:
            candidate_name = re.sub(r"[|•·◇⋄].*$", "", ln).strip()
            break

    # Date & Exaggeration Anomalies
    invalid_dates = []
    for m in re.finditer(r"\b(20\d{2}|19\d{2})\s*(?:-|–|—|to)\s*(20\d{2}|19\d{2}|present|current)\b", text, re.I):
        sy = int(m.group(1))
        er = m.group(2).lower()
        ey = 2026 if er in {"present", "current"} else int(er)
        if ey < sy:
            invalid_dates.append(f"{m.group(1)}–{m.group(2)} (end year before start year)")
        if sy > 2027 or (ey > 2031 and er != "present"):
            invalid_dates.append(f"{m.group(1)}–{m.group(2)} (implausible future year)")

    exaggerated = [m.group(0) for m in re.finditer(r"\b(\d{3,5})\s*%", text) if int(m.group(1)) >= 300]
    exaggerated += re.findall(
        r"\b(?:\d+\s*(?:billion|trillion)|100%\s*(?:bug[- ]?free|error[- ]?free|uptime|accuracy|perfect)|guaranteed\s+100%|best\s+in\s+the\s+world)\b",
        text, re.I,
    )

    # Module 2: 5-Tier Skill Verification
    skill_evidence = verify_skills(text, sections)
    demonstrated = [s.skill for s in skill_evidence if s.demonstrated]
    strongly_demo = [s.skill for s in skill_evidence if s.classification == "Strongly Demonstrated"]
    unverified = [s.skill for s in skill_evidence if s.classification == "Unverified"]
    listed_all = [s.skill for s in skill_evidence]

    # Module 3: 14-Dimension Project Case Studies
    project_studies, project_quality_score = audit_projects(sections["projects"])

    issues: list[dict[str, str]] = []
    strengths: list[str] = []

    def add_issue(section: str, excerpt: str, why: str, severity: str, fix: str, example: str = "") -> None:
        if not any(i["section"] == section and i["why"] == why for i in issues):
            issues.append({"section": section, "excerpt": excerpt, "why": why, "severity": severity, "fix": fix, "example": example})

    # 1. Contact (5)
    s_contact = (1.5 if email else 0.0) + (1.0 if phone else 0.0)
    if has_li_url:
        s_contact += 1.0
    elif "linkedin" in lower:
        s_contact += 0.3
        add_issue("Contact Information", "LinkedIn (text only)", "LinkedIn has no clickable URL.", "Medium", "Add your full clickable LinkedIn URL.")
    if has_gh_url or has_port_url:
        s_contact += 1.5
    elif "github" in lower:
        s_contact += 0.4
        add_issue("Contact Information", "GitHub (text only)", "GitHub has no clickable repository URL.", "Medium", "Add your full https://github.com/... URL.")
    s_contact = round(min(5.0, s_contact), 1)
    if s_contact >= 4.5:
        strengths.append("Complete contact details with verifiable clickable links.")

    # 2. Summary (10)
    sum_text = " ".join(sections["summary"]).strip()
    s_summary = 0.0
    if not sum_text:
        add_issue("Professional Summary", "Missing section", "No Professional Summary found.", "High", "Add a 2–3 line summary naming your target role, core stack, and practical focus.")
    else:
        sw = len(sum_text.split())
        buzz = [w for w in GENERIC_SUMMARY_WORDS if w in sum_text.lower()]
        s_summary += 3.0 if 20 <= sw <= 75 else 1.5
        if re.search(r"\b(?:developer|engineer|analyst|designer|scientist|architect|intern|specialist|manager|graduate|student)\b", sum_text, re.I):
            s_summary += 2.0
        if len(match_skills(sum_text)) >= 2:
            s_summary += 2.5
        if not buzz:
            s_summary += 2.5
        else:
            s_summary += max(0.0, 2.5 - len(buzz) * 0.9)
            add_issue("Professional Summary", f"Buzzwords: {', '.join(buzz)}", "Generic adjectives weaken credibility.", "Medium", "Remove clichés and anchor concrete technologies.")
    s_summary = round(min(10.0, s_summary), 1)

    # 3. Education (10)
    edu_text = " ".join(sections["education"]).strip()
    s_edu = 0.0
    if not edu_text:
        add_issue("Education", "Missing section", "No Education section detected.", "High", "Add degree, institution, and graduation year.")
    else:
        if re.search(r"\b(?:b\.?tech|b\.?e\.?|b\.?sc|b\.?a\.?|m\.?tech|m\.?sc|mba|bachelor|master|diploma|12th|10th)\b", edu_text, re.I):
            s_edu += 3.5
        if re.search(r"\b(?:university|college|institute|school|iit|nit)\b", edu_text, re.I):
            s_edu += 3.0
        if re.search(r"\b(?:19|20)\d{2}\b", edu_text):
            s_edu += 2.0
        if re.search(r"\b(?:\d+(?:\.\d+)?\s*%|cgpa|gpa)\b", edu_text, re.I):
            s_edu += 1.5
    s_edu = round(min(10.0, s_edu), 1)

    # 4. Work Experience (15)
    exp_text = "\n".join(sections["experience"]).strip()
    has_experience = bool(exp_text)
    s_exp = 0.0
    if not has_experience:
        add_issue("Work Experience / Internship", "Missing section", "No work experience or internship section found.", "High", "Add internships, freelance engagements, or open-source roles with dates and outcomes.")
    else:
        exp_bullets = [ln for ln in sections["experience"] if ln.startswith(("-", "•", "*")) or len(ln) > 45]
        s_exp += 5.0
        if re.search(r"\b(?:19|20)\d{2}\b", exp_text):
            s_exp += 2.0
        strong_v = sum(1 for b in exp_bullets if re.match(r"^(?:[-•*]\s*)?(?:built|engineered|developed|architected|designed|implemented|automated|reduced|increased|led|migrated|optimized|deployed)\b", b, re.I))
        s_exp += min(4.0, strong_v * 1.5)
        if re.search(r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|sec|hours|days|users|clients|requests|k\+|M\+)\b", exp_text, re.I) and not exaggerated:
            s_exp += 4.0
        if invalid_dates:
            s_exp = max(2.0, s_exp - 4.0)
    s_exp = round(min(15.0, s_exp), 1)

    # 5. Projects (20) — derived from Module 3 ProjectCaseStudy
    s_projects = 0.0
    if not project_studies:
        add_issue("Projects", "Missing section", "No Projects section found.", "Critical", "Add 2–3 substantive projects with architecture, stack, and links.")
    else:
        count_factor = 1.0 if len(project_studies) >= 2 else 0.72
        s_projects = round(min(20.0, (project_quality_score / 100.0) * 20.0 * count_factor), 1)
        for p in project_studies:
            if p.is_duplicate:
                add_issue("Projects", p.title, "Duplicate or heavily overlapping project description detected.", "High", "Replace duplicate content with distinct technical work.")
            for w in p.weak_statements:
                add_issue("Projects", f"{p.title} — '{w}'", "Generic project phrasing obscures actual technical depth.", "High", "Explain concrete architecture, APIs, data modeling, and your ownership.")

    # 6. Technical Skills (10)
    s_skills = 0.0
    if not listed_all:
        add_issue("Technical Skills", "Missing", "No recognizable technical skills found.", "Critical", "Add a structured Technical Skills section.")
    else:
        ratio = len(demonstrated) / len(listed_all)
        cats_hit = sum(1 for grp in SKILL_TAXONOMY.values() if any(sk in listed_all for sk in grp))
        s_skills = min(3.0, cats_hit * 0.75) + min(4.0, len(demonstrated) * 0.55) + ratio * 3.0
        if len(unverified) >= 6 and ratio < 0.45:
            s_skills -= 1.5
            add_issue("Technical Skills", f"{len(unverified)} unverified skills: {', '.join(unverified[:6])}", "Many listed skills have zero supporting evidence in projects or experience.", "High", "Prove these skills in project bullets or remove items you cannot defend.")
    s_skills = round(max(0.0, min(10.0, s_skills)), 1)
    if len(strongly_demo) >= 3:
        strengths.append(f"{len(strongly_demo)} skills are strongly demonstrated with implementation details ({', '.join(strongly_demo[:5])}).")

    # 7. Achievements & Impact (10)
    impact_blob = " ".join(sections["experience"] + sections["projects"] + sections["achievements"])
    impacts = re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|sec|hours|days|users|clients|requests|orders|k\+|M\+|rank|winner|finalist)\b", impact_blob, re.I)
    if exaggerated:
        s_impact = 1.0
        add_issue("Achievements & Impact", ", ".join(exaggerated[:3]), "Implausible or exaggerated metrics damage credibility.", "Critical", "Replace inflated figures with accurate, verifiable evidence.")
    elif len(impacts) >= 3:
        s_impact = 9.0
        strengths.append(f"Backed by {len(impacts)} verifiable measurable outcomes.")
    elif len(impacts) >= 1:
        s_impact = 5.5
    else:
        s_impact = 2.5 if (project_quality_score >= 65 or sections["certifications"]) else 0.0
        add_issue("Achievements & Impact", "Projects & Experience", "No measurable outcomes found (if unavailable, demonstrate technical depth via edge cases, testing, or architecture).", "High", "Add verifiable metrics only where real—never invent numbers.")

    # 8. ATS Compatibility (10) — separated from Extraction Quality
    std_headings = sum(1 for k in ["summary", "education", "experience", "projects", "skills"] if sections[k])
    s_ats = std_headings * 1.1 + (ext.extraction_score / 100.0) * 3.5 + (1.0 if email and phone else 0.0)
    s_ats = round(max(0.0, min(10.0, s_ats)), 1)
    if ext.warnings:
        add_issue("ATS Compatibility", ext.warnings[0], "Layout or PDF extraction risks may affect ATS readability.", "High", "Use a clean single-column layout with selectable text and standard headings.")

    # 9. Language & Quality (5)
    s_lang = 5.0
    if invalid_dates:
        s_lang -= 1.5
        add_issue("Date Consistency", "; ".join(invalid_dates), "Inconsistent or reverse chronological dates detected.", "Critical", "Correct start/end years across Education and Experience.")
    s_lang = round(max(0.0, min(5.0, s_lang)), 1)

    # 10. Role Relevance (5)
    s_role = 4.0 if len(strongly_demo) >= 4 else (3.0 if len(demonstrated) >= 3 else 1.5)

    breakdown = [
        {"name": "Contact Information & Links", "score": s_contact, "max": 5},
        {"name": "Professional Summary", "score": s_summary, "max": 10},
        {"name": "Education & Academic Background", "score": s_edu, "max": 10},
        {"name": "Work Experience / Internship", "score": s_exp, "max": 15},
        {"name": "Projects & Practical Implementation", "score": s_projects, "max": 20},
        {"name": "Technical & Relevant Skills", "score": s_skills, "max": 10},
        {"name": "Achievements & Measurable Impact", "score": s_impact, "max": 10},
        {"name": "ATS Compatibility & Formatting", "score": s_ats, "max": 10},
        {"name": "Language, Clarity & Quality", "score": s_lang, "max": 5},
        {"name": "Role Relevance & Market Readiness", "score": s_role, "max": 5},
    ]

    raw_total = round(sum(c["score"] for c in breakdown), 1)
    final_score = round(raw_total)
    crit_issues = [i["why"] for i in issues if i["severity"] == "Critical"]
    if crit_issues and final_score >= 80:
        final_score = min(final_score, 74)

    band = "Exceptional" if final_score >= 90 else "Strong" if final_score >= 80 else "Good" if final_score >= 70 else "Average" if final_score >= 60 else "Weak" if final_score >= 40 else "Poor"
    verdict = "Highly Competitive" if (final_score >= 86 and not crit_issues and s_projects >= 14) else "Application Ready" if (final_score >= 73 and not crit_issues) else "Needs Improvement" if final_score >= 55 else "Not Ready"

    # Module 5: 3-Perspective Recruiter Simulation (cannot mutate final_score)
    cat_map = {c["name"]: c["score"] for c in breakdown}
    recruiter_sims = simulate_recruiters(final_score, cat_map, skill_evidence, project_studies, has_experience, crit_issues, target_role)

    # Module 6: Separate JD Match Report
    jd_match = match_job_description(text, job_description, final_score, skill_evidence, project_studies, has_experience)

    # Module 7: Improvement Studio Rewrites
    rewrites = generate_improvement_suggestions(sections)

    # Module 9: 3 Separate Confidence Indicators
    confidence_obj = compute_confidence(ext, len(demonstrated), len(listed_all), len(project_studies), has_experience)

    sev_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    issues.sort(key=lambda x: sev_order.get(x["severity"], 4))

    return {
        "candidate_name": candidate_name,
        "email": email,
        "ats_score": final_score,
        "raw_sum": raw_total,
        "band": band,
        "market_readiness": verdict,
        "confidence": confidence_obj.evaluation_confidence,
        "confidence_indicators": _dump(confidence_obj),
        "extraction_quality": _dump(ext),
        "project_quality_score": project_quality_score,
        "summary": f"Scored {final_score}/100 ({band}) for {candidate_name}. Verified {len(demonstrated)}/{len(listed_all)} skills ({len(strongly_demo)} strongly demonstrated) across {len(project_studies)} project(s).",
        "category_breakdown": breakdown,
        "strengths": strengths or ["Document parsed cleanly; focus on the prioritized fixes below."],
        "weaknesses": [f"[{i['severity']}] {i['section']}: {i['why']}" for i in issues],
        "issues": issues,
        "improvement_suggestions": [f"[{i['severity']}] {i['section']}: {i['fix']}" for i in issues[:5]],
        "skill_evidence": [_dump(s) for s in skill_evidence],
        "skills_analysis": {"listed": listed_all, "demonstrated": demonstrated, "strongly_demonstrated": strongly_demo, "unsupported": unverified},
        "project_case_studies": [_dump(p) for p in project_studies],
        "recruiter_simulations": [_dump(r) for r in recruiter_sims],
        "jd_match": _dump(jd_match),
        "improvement_studio": [_dump(rw) for rw in rewrites],
        "mode": "Seekr V2 Strict 100-Point Rubric",
    }
