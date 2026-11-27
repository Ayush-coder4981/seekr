"""Structured Pydantic data models for Seekr V2 evaluation results."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class ExtractionQualityReport(BaseModel):
    extraction_score: int = Field(ge=0, le=100)
    extraction_confidence: str  # High, Medium, Low
    source_format: str
    page_count: int = 1
    word_count: int = 0
    ocr_used: bool = False
    is_scanned_or_empty: bool = False
    reading_order_risk: bool = False
    multi_column_risk: bool = False
    broken_char_count: int = 0
    fragmented_word_count: int = 0
    detected_hyperlinks: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SkillEvidenceItem(BaseModel):
    skill: str
    category: str
    classification: str  # Strongly Demonstrated | Demonstrated | Listed | Mentioned | Unverified
    listed_in_skills: bool
    demonstrated: bool
    evidence: str
    technical_depth: str


class ProjectCaseStudy(BaseModel):
    title: str
    score: int = Field(ge=0, le=100)
    verdict: str
    tech_stack: list[str] = Field(default_factory=list)
    bullet_count: int = 0
    dimensions_present: list[str] = Field(default_factory=list)
    dimensions_missing: list[str] = Field(default_factory=list)
    weak_statements: list[str] = Field(default_factory=list)
    is_duplicate: bool = False
    recommendations: list[str] = Field(default_factory=list)


class RecruiterPerspective(BaseModel):
    role: str  # Technical Recruiter | HR Recruiter | Hiring Manager
    verdict: str  # Strong Pass | Lean Pass | Hold / Needs Work | Reject
    score_100: int = Field(ge=0, le=100)
    focus_areas: list[str]
    reasoning: str
    key_concerns: list[str] = Field(default_factory=list)


class JDMatchReport(BaseModel):
    has_jd: bool = False
    resume_quality_score: int = 0
    jd_match_score: int = 0
    technical_skill_match_score: int = 0
    experience_relevance_score: int = 0
    required_skills: list[str] = Field(default_factory=list)
    demonstrated_matching_skills: list[str] = Field(default_factory=list)
    partially_demonstrated_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    relevant_projects: list[str] = Field(default_factory=list)
    seniority_mismatch: str = "None detected"
    responsibility_alignment: str = ""
    specific_improvements: list[str] = Field(default_factory=list)


class RewriteSuggestion(BaseModel):
    id: str
    section: str
    original: str
    problem: str
    improved: str
    reason: str
    missing_details_prompt: str


class ConfidenceIndicators(BaseModel):
    extraction_confidence: str  # High | Medium | Low
    evidence_confidence: str    # High | Medium | Low
    evaluation_confidence: str  # High | Medium | Low
    explanation: str


class EvaluationIssue(BaseModel):
    section: str
    excerpt: str
    why: str
    severity: str  # Critical | High | Medium | Low
    fix: str
    example: str = ""


class VersionDiffReport(BaseModel):
    before_label: str
    after_label: str
    overall_delta: int
    ats_delta: float
    project_quality_delta: int
    extraction_delta: int
    resolved_issues: list[str] = Field(default_factory=list)
    new_issues: list[str] = Field(default_factory=list)
    category_deltas: list[dict[str, Any]] = Field(default_factory=list)
    summary: str
