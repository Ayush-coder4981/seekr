"""Module 5: Independent 3-Perspective Recruiter Simulation Engine."""

from __future__ import annotations

from utils.models import ProjectCaseStudy, RecruiterPerspective, SkillEvidenceItem


def simulate_recruiters(
    overall_score: int,
    category_map: dict[str, float],
    skills: list[SkillEvidenceItem],
    projects: list[ProjectCaseStudy],
    has_experience: bool,
    critical_issues: list[str],
    target_role: str = "",
) -> list[RecruiterPerspective]:
    """
    Simulate Technical Recruiter, HR Recruiter, and Hiring Manager independently.
    These perspectives explain hiring readiness and NEVER mutate the main deterministic score.
    """
    demonstrated = [s for s in skills if s.demonstrated]
    strongly_demo = [s for s in skills if s.classification == "Strongly Demonstrated"]
    unverified = [s for s in skills if s.classification == "Unverified"]
    avg_proj = round(sum(p.score for p in projects) / len(projects)) if projects else 0

    def to_verdict(sc: int) -> str:
        if critical_issues and sc >= 70:
            return "Hold / Needs Work"
        if sc >= 82:
            return "Strong Pass"
        if sc >= 68:
            return "Lean Pass"
        if sc >= 50:
            return "Hold / Needs Work"
        return "Reject"

    # A. Technical Recruiter
    tech_score = round(
        min(100, (category_map.get("Projects & Practical Implementation", 0) / 20) * 35
            + (category_map.get("Technical & Relevant Skills", 0) / 10) * 25
            + (category_map.get("Work Experience / Internship", 0) / 15) * 25
            + (category_map.get("Achievements & Measurable Impact", 0) / 10) * 15)
    )
    tech_concerns = []
    if len(unverified) >= 5:
        tech_concerns.append(f"{len(unverified)} listed skills lack project or work evidence.")
    if not has_experience:
        tech_concerns.append("No formal work or internship experience listed.")
    if avg_proj < 60:
        tech_concerns.append("Project descriptions lack architecture, testing, or deployment depth.")
    tech_reason = (
        f"Verified {len(demonstrated)} demonstrated skills ({len(strongly_demo)} strongly demonstrated) "
        f"with an average project depth of {avg_proj}/100."
    )

    # B. HR Recruiter
    hr_score = round(
        min(100, (category_map.get("Contact Information & Links", 0) / 5) * 20
            + (category_map.get("Professional Summary", 0) / 10) * 25
            + (category_map.get("Education & Academic Background", 0) / 10) * 20
            + (category_map.get("ATS Compatibility & Formatting", 0) / 10) * 20
            + (category_map.get("Language, Clarity & Quality", 0) / 5) * 15)
    )
    hr_concerns = []
    if category_map.get("Professional Summary", 0) < 6:
        hr_concerns.append("Summary is missing, vague, or relies on cliché buzzwords.")
    if category_map.get("ATS Compatibility & Formatting", 0) < 7:
        hr_concerns.append("ATS readability or link accessibility needs cleanup.")
    if critical_issues:
        hr_concerns.append(f"Critical red flag(s): {critical_issues[0]}")
    hr_reason = (
        f"Evaluated presentation, clarity, education, and alignment"
        f"{f' for {target_role}' if target_role else ''}."
    )

    # C. Hiring Manager
    hm_score = round(
        min(100, (avg_proj * 0.45)
            + (category_map.get("Work Experience / Internship", 0) / 15) * 30
            + (category_map.get("Achievements & Measurable Impact", 0) / 10) * 25)
    )
    hm_concerns = []
    if category_map.get("Achievements & Measurable Impact", 0) < 5:
        hm_concerns.append("Limited verifiable outcomes or concrete engineering benchmarks.")
    if any(p.is_duplicate for p in projects):
        hm_concerns.append("Duplicate project content reduces perceived engineering originality.")
    if len(projects) < 2 and not has_experience:
        hm_concerns.append("Insufficient evidence of independent end-to-end ownership.")
    hm_reason = (
        f"Focused on independent ownership, technical decision-making, and real-world readiness "
        f"(overall rubric baseline: {overall_score}/100)."
    )

    return [
        RecruiterPerspective(
            role="Technical Recruiter",
            verdict=to_verdict(tech_score),
            score_100=tech_score,
            focus_areas=["Technical skills", "Project depth", "Engineering fundamentals", "Practical implementation"],
            reasoning=tech_reason,
            key_concerns=tech_concerns or ["Technical stack and practical evidence look coherent."],
        ),
        RecruiterPerspective(
            role="HR Recruiter",
            verdict=to_verdict(hr_score),
            score_100=hr_score,
            focus_areas=["Professional presentation", "Communication", "Career progression", "Education", "Role alignment"],
            reasoning=hr_reason,
            key_concerns=hr_concerns or ["Clean structure, clear education, and recruiter-friendly layout."],
        ),
        RecruiterPerspective(
            role="Hiring Manager",
            verdict=to_verdict(hm_score),
            score_100=hm_score,
            focus_areas=["Problem-solving", "Ownership", "Technical decisions", "Project complexity"],
            reasoning=hm_reason,
            key_concerns=hm_concerns or ["Demonstrates practical engineering ownership and project depth."],
        ),
    ]
