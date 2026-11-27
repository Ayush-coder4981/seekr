# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Job seekers who need an understandable, evidence-backed review before applying, and recruiters reviewing the same evidence with appropriate human judgment.

## Product Purpose

Seekr turns a resume into a concise, deterministic audit, explaining strengths, risks, and practical improvements without inventing candidate experience.

## Positioning

Unlike a generic score generator, Seekr preserves the deterministic resume evaluation and keeps supporting evidence and AI narrative separate from the score.

## Operating Context

Users upload PDF, DOCX, TXT, or Markdown resumes, optionally paste a job description, review an audit, act on factual rewrite suggestions, and compare versions.

## Capabilities and Constraints

The existing Python intelligence modules remain the source of evaluation truth. The new Next.js client communicates through a FastAPI API. Deployment is prepared but never published without account/repository access.

## Evidence on Hand

The supplied archive contains the V2 Python evaluator, document processor, skill verifier, project auditor, recruiter simulator, JD matcher, improvement engine, and tests.

## Product Principles

- Lead with the few decisions that matter next.
- Let users expand into evidence only when needed.
- Keep all recommendations factual and traceable.
- Never represent an automated score as a hiring decision.
