"""Module 7: Resume Improvement Studio (zero fabricated numbers or technologies)."""

from __future__ import annotations

import re
from utils.models import RewriteSuggestion


def generate_improvement_suggestions(sections: dict[str, list[str]]) -> list[RewriteSuggestion]:
    """Generate factual, evidence-preserving section rewrites without inventing numbers or tech."""
    suggestions: list[RewriteSuggestion] = []
    idx = 1

    # 1. Summary check
    summary_text = " ".join(sections.get("summary", [])).strip()
    if summary_text and re.search(r"\b(?:passionate|hardworking|dedicated|team player|synergy|dynamic|fast learner)\b", summary_text, re.I):
        cleaned = re.sub(r"\b(?:passionate|hardworking|dedicated|dynamic|fast learner|team player|synergy)[,\s]*", "", summary_text, flags=re.I).strip()
        suggestions.append(
            RewriteSuggestion(
                id=f"rw-{idx}",
                section="Professional Summary",
                original=summary_text,
                problem="Contains subjective self-praise buzzwords that recruiters ignore.",
                improved=cleaned or "Software developer focused on [your core stack], with practical project experience in [your main domain].",
                reason="Removes generic adjectives so your actual role identity and technical stack stand out immediately.",
                missing_details_prompt="Confirm your exact target role and top 3 demonstrated technologies.",
            )
        )
        idx += 1

    # 2. Projects & Experience bullets
    for sec_name, key in [("Projects", "projects"), ("Work Experience", "experience")]:
        for ln in sections.get(key, []):
            if not (ln.startswith(("-", "•", "*", "▪", "◦")) or len(ln) > 45):
                continue
            orig = re.sub(r"^[-•*▪◦]\s*", "", ln).strip()
            weak_hit = re.search(r"\b(?:developed a full[- ]?stack|built a responsive website|worked on apis?|used react and node|created a database management system|responsible for|helped with)\b", orig, re.I)
            no_metric_or_depth = not re.search(r"\b(?:\d|jwt|auth|index|cache|docker|test|schema|pipeline|validation|error)\b", orig, re.I)

            if weak_hit or no_metric_or_depth:
                problem = (
                    f"Uses generic phrasing ('{weak_hit.group(0)}') without explaining architecture or concrete contribution."
                    if weak_hit else "Describes a high-level task without showing technical depth, edge cases, or verifiable scope."
                )
                base_clean = orig.rstrip(".")
                improved = f"Implemented {base_clean[0].lower() + base_clean[1:]}, incorporating [specify architecture/validation/error-handling you actually built] to support [state verifiable scope or outcome]."
                suggestions.append(
                    RewriteSuggestion(
                        id=f"rw-{idx}",
                        section=sec_name,
                        original=orig,
                        problem=problem,
                        improved=improved,
                        reason="Shifts from passive/generic wording to active ownership and prompts for real technical depth without fabricating metrics.",
                        missing_details_prompt="What specific component did you design (e.g., auth flow, schema, error handling), and do you have a real, verifiable metric?",
                    )
                )
                idx += 1
                if idx > 8:
                    return suggestions

    return suggestions
