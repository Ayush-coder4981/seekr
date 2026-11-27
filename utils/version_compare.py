"""Module 8: Resume Version Comparison Engine (Before vs. After)."""

from __future__ import annotations

from typing import Any
from utils.models import VersionDiffReport


def compare_resume_versions(
    before_eval: dict[str, Any],
    after_eval: dict[str, Any],
    before_label: str = "Version 1",
    after_label: str = "Version 2",
) -> VersionDiffReport:
    """Compare two evaluated resume versions and surface score deltas, resolved issues, and regressions."""
    overall_delta = int(after_eval["ats_score"]) - int(before_eval["ats_score"])

    b_cats = {c["name"]: c["score"] for c in before_eval.get("category_breakdown", [])}
    a_cats = {c["name"]: c["score"] for c in after_eval.get("category_breakdown", [])}

    cat_deltas = []
    for name, a_val in a_cats.items():
        b_val = b_cats.get(name, 0)
        cat_deltas.append({"category": name, "before": b_val, "after": a_val, "delta": round(a_val - b_val, 1)})

    ats_delta = round(a_cats.get("ATS Compatibility & Formatting", 0) - b_cats.get("ATS Compatibility & Formatting", 0), 1)
    proj_delta = int(after_eval.get("project_quality_score", 0)) - int(before_eval.get("project_quality_score", 0))
    ext_delta = int(after_eval.get("extraction_quality", {}).get("extraction_score", 100)) - int(before_eval.get("extraction_quality", {}).get("extraction_score", 100))

    b_issues = {f"{i['section']}: {i['why']}" for i in before_eval.get("issues", [])}
    a_issues = {f"{i['section']}: {i['why']}" for i in after_eval.get("issues", [])}

    resolved = sorted(b_issues - a_issues)
    newly_introduced = sorted(a_issues - b_issues)

    direction = "improved" if overall_delta > 0 else "declined" if overall_delta < 0 else "remained unchanged"
    summary = (
        f"Score {direction} by {overall_delta:+d} pts ({before_eval['ats_score']} → {after_eval['ats_score']}). "
        f"Resolved {len(resolved)} issue(s); introduced {len(newly_introduced)} new issue(s)."
    )

    return VersionDiffReport(
        before_label=before_label,
        after_label=after_label,
        overall_delta=overall_delta,
        ats_delta=ats_delta,
        project_quality_delta=proj_delta,
        extraction_delta=ext_delta,
        resolved_issues=resolved,
        new_issues=newly_introduced,
        category_deltas=cat_deltas,
        summary=summary,
    )
