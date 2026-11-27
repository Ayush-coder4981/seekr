"""Real-time employer & job search module with skill-match scoring."""

from __future__ import annotations

from typing import Any
import requests


REMOTIVE_API_URL = "https://remotive.com/api/remote-jobs"
ARBEITNOW_API_URL = "https://www.arbeitnow.com/api/job-board-api"

SAMPLE_OFFLINE_JOBS = [
    {
        "title": "Junior Python & AI Developer",
        "company": "FinSight Labs",
        "location": "Remote (India)",
        "job_type": "Full-time",
        "tags": ["Python", "Streamlit", "Gemini", "RESTful APIs", "SQL"],
        "url": "https://remotive.com/",
        "source": "Offline Sample",
    },
    {
        "title": "Associate Full Stack Developer (MERN)",
        "company": "CloudCart Systems",
        "location": "Bengaluru / Hybrid",
        "job_type": "Full-time",
        "tags": ["React.js", "Node.js", "Express.js", "MongoDB", "JavaScript", "Tailwind CSS"],
        "url": "https://remotive.com/",
        "source": "Offline Sample",
    },
    {
        "title": "Software Engineer Trainee",
        "company": "NextWave Tech",
        "location": "Hyderabad / Remote",
        "job_type": "Internship / Trainee",
        "tags": ["Python", "Java", "SQL", "OOP", "DBMS", "HTML", "CSS"],
        "url": "https://www.arbeitnow.com/",
        "source": "Offline Sample",
    },
]


def compute_skill_match(job_text: str, candidate_skills: list[str]) -> tuple[int, list[str]]:
    """Compute percentage of candidate skills matched in a job listing."""
    if not candidate_skills:
        return 0, []
    lower_job = job_text.lower()
    matched = [s for s in candidate_skills if s.lower() in lower_job]
    score = round((len(matched) / min(len(candidate_skills), 10)) * 100)
    return min(score, 100), matched


def search_jobs(
    query: str = "Python",
    location_filter: str = "",
    candidate_skills: list[str] | None = None,
    limit: int = 12,
    timeout: int = 8,
) -> tuple[list[dict[str, Any]], str]:
    """
    Fetch real-time job listings from Remotive and Arbeitnow public APIs.
    Returns (jobs_list, status_message). Falls back to sample listings if offline.
    """
    skills = candidate_skills or []
    results: list[dict[str, Any]] = []

    try:
        resp = requests.get(
            REMOTIVE_API_URL,
            params={"search": query, "limit": limit},
            timeout=timeout,
        )
        resp.raise_for_status()
        for item in resp.json().get("jobs", []):
            title = item.get("title", "")
            loc = item.get("candidate_required_location", "Remote")
            if location_filter and location_filter.lower() not in loc.lower():
                continue
            tags = item.get("tags", []) or []
            blob = f"{title} {' '.join(tags)} {item.get('description', '')}"
            match_pct, matched_skills = compute_skill_match(blob, skills)
            results.append(
                {
                    "title": title,
                    "company": item.get("company_name", "Unknown"),
                    "location": loc,
                    "job_type": item.get("job_type", "Full-time"),
                    "tags": tags[:6],
                    "url": item.get("url", ""),
                    "source": "Remotive",
                    "match_pct": match_pct,
                    "matched_skills": matched_skills,
                }
            )
    except Exception:
        pass

    if len(results) < limit:
        try:
            resp = requests.get(ARBEITNOW_API_URL, timeout=timeout)
            resp.raise_for_status()
            q_lower = query.lower()
            for item in resp.json().get("data", []):
                title = item.get("title", "")
                tags = item.get("tags", []) or []
                loc = item.get("location", "Remote")
                blob = f"{title} {' '.join(tags)} {item.get('description', '')}"
                if q_lower and q_lower not in blob.lower():
                    continue
                if location_filter and location_filter.lower() not in loc.lower():
                    continue
                match_pct, matched_skills = compute_skill_match(blob, skills)
                results.append(
                    {
                        "title": title,
                        "company": item.get("company_name", "Unknown"),
                        "location": loc,
                        "job_type": "Remote" if item.get("remote") else "On-site / Hybrid",
                        "tags": tags[:6],
                        "url": item.get("url", ""),
                        "source": "Arbeitnow",
                        "match_pct": match_pct,
                        "matched_skills": matched_skills,
                    }
                )
                if len(results) >= limit:
                    break
        except Exception:
            pass

    if not results:
        for item in SAMPLE_OFFLINE_JOBS:
            blob = f"{item['title']} {' '.join(item['tags'])} {item['location']}"
            match_pct, matched_skills = compute_skill_match(blob, skills)
            results.append({**item, "match_pct": match_pct, "matched_skills": matched_skills})
        results.sort(key=lambda x: x["match_pct"], reverse=True)
        return results, "Offline / No live matches — showing sample listings."

    results.sort(key=lambda x: x["match_pct"], reverse=True)
    return results[:limit], f"Fetched {len(results[:limit])} live job listings."
