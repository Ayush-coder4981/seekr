"""Module 11: Comprehensive 12-Scenario & Regression Test Suite for Seekr V2."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from utils.document_processor import analyze_extraction_quality
from utils.evaluator import evaluate_resume_strict, validate_is_resume
from utils.gemini_service import analyze_resume, generate_cover_letter
from utils.version_compare import compare_resume_versions


EXCELLENT_EXPERIENCED = """PRIYA SHARMA
priya.sharma@email.com | +91-9876543210 | https://github.com/priyasharma | https://linkedin.com/in/priyasharma
PROFESSIONAL SUMMARY
Backend Software Engineer with 2 years of experience building Python, FastAPI, PostgreSQL, and Docker microservices for payment and analytics platforms.
EDUCATION
B.Tech in Computer Science — NIT Trichy (2020 - 2024) | 8.9 CGPA
WORK EXPERIENCE
Software Engineer — PayGrid Systems (2024 - Present)
- Engineered async webhook processing pipelines in Python, FastAPI, and Redis, reducing checkout timeout errors by 38% across 120k+ daily requests.
- Automated CI/CD deployment using Docker, GitHub Actions, and AWS ECS, cutting release cycle time from 45 minutes to 8 minutes.
- Implemented PostgreSQL query indexing and pagination, lowering p95 API latency from 420ms to 95ms.
PROJECTS
Distributed Rate Limiter (Python, Redis, FastAPI, Docker) https://github.com/priyasharma/rate-limiter
- Architected a sliding-window token bucket middleware with error handling and fallback supporting 5,000 requests/sec with automated PyTest unit coverage.
- Deployed containerized benchmarks on AWS with Nginx load balancing and JWT authentication.
Real-Time Invoice OCR Pipeline (Python, PostgreSQL, React.js) https://github.com/priyasharma/ocr-pipeline
- Built document validation and extraction REST APIs achieving 94% field parsing accuracy across 1,200 test documents.
- Implemented role-based JWT auth, schema indexing, and React.js review UI for manual exception handling.
TECHNICAL SKILLS
Python, FastAPI, PostgreSQL, Redis, Docker, AWS, Git, CI/CD, PyTest, React.js, RESTful APIs, Nginx
ACHIEVEMENTS
- Finalist at Smart India Hackathon 2023 (Top 5 out of 400 teams).
"""

AVERAGE_FRESHER = """AYUSH SAHU
kumarayush498100@gmail.com | GitHub | LinkedIn
PROFESSIONAL SUMMARY
Aspiring Software Developer with hands-on experience in building full-stack web applications and AI-driven solutions. Skilled in JavaScript, Python, React.js, Node.js, Express.js, and MongoDB.
EDUCATION
BSc IT - St. Xavier's College, Ranchi (2024 - 2027) | 7.5 CGPA
TECHNICAL SKILLS
C, C++, Java, Python, JavaScript, VB.NET, MATLAB, HTML, CSS, React.js, Next.js, Tailwind CSS, Node.js, Express.js, MongoDB, SQL, MySQL, OOP, DBMS
PROJECTS
Seekr: AI Resume Analyzer (Python, Streamlit, Gemini)
- Developed an AI-powered resume analyzer using Python and Streamlit to evaluate resumes and generate improvement suggestions.
- Integrated Gemini API for resume analysis and cover letter generation.
Doctor Appointment Booking Platform (MongoDB, Express.js, React.js, Node.js)
- Developed a location-based doctor appointment platform enabling users to discover nearby doctors and book appointments.
- Built backend services using Node.js and Express.js with MongoDB for managing doctor profiles and appointments.
"""

WEAK_RESUME = """ROHAN VERMA
rohan@example.com
EDUCATION
BCA College (2023)
TECHNICAL SKILLS
Python, Java, C++, React, Angular, Vue, Rust, Go, Kubernetes, AWS, GCP, Azure, TensorFlow, PyTorch, Docker, SQL, MongoDB
PROJECTS
My Website
- Built a responsive website.
- Used React and Node.js.
College DBMS
- Created a database management system.
- Worked on APIs.
"""

TWO_COLUMN_GARBLED = """K A R A N   M E H T A
karan@mail.com
S K I L L S
Python | | | React | | | SQL | | |
P R O J E C T S
□ ■ ◆ App
□ ■ ◆ Web
E D U C A T I O N
BSc
2024
"""

WRONG_READING_ORDER = """- Built a dashboard in React.js and Node.js.
- Integrated MongoDB schemas.
REFERENCES
Available on request.
PROJECTS
Task Manager (React.js, Node.js, MongoDB)
- Implemented JWT authentication and REST APIs.
EDUCATION
B.Tech Computer Science (2024)
TECHNICAL SKILLS
React.js, Node.js, MongoDB
"""

DUPLICATE_PROJECTS = """ANANYA ROY
ananya@example.com | +91-9811122233
PROFESSIONAL SUMMARY
Software developer skilled in Python, Django, and PostgreSQL.
EDUCATION
B.Tech CS — Pune University (2024)
PROJECTS
E-Commerce Storefront (Python, Django, PostgreSQL)
- Built REST APIs with JWT authentication, shopping cart database schema, and order workflow in Django and PostgreSQL.
- Implemented unit tests and Docker deployment for the storefront backend.
Online Shopping Platform (Python, Django, PostgreSQL)
- Built REST APIs with JWT authentication, shopping cart database schema, and order workflow in Django and PostgreSQL.
- Implemented unit tests and Docker deployment for the storefront backend.
TECHNICAL SKILLS
Python, Django, PostgreSQL, Docker
"""

FAKE_ACHIEVEMENTS = """VIKRAM SINGH
vikram@example.com | +91-9999988888
PROFESSIONAL SUMMARY
Passionate, hardworking, dedicated, dynamic team player and fast learner looking for synergy in software engineering.
EDUCATION
B.Tech Computer Science — ABC University (2025 - 2022)
WORK EXPERIENCE
Senior Architect — MyCollegeClub (2026 - 2023)
- Developed a full-stack application with 10000% performance boost and 100% bug-free uptime serving 5 billion users.
PROJECTS
Chat App (JavaScript)
- Worked on APIs with guaranteed 100% perfection.
TECHNICAL SKILLS
JavaScript, Python, Java
"""

STRONG_NO_METRICS = """NEHA GUPTA
neha.gupta@email.com | +91-9822334455 | https://github.com/nehagupta | https://linkedin.com/in/nehagupta
PROFESSIONAL SUMMARY
Full-Stack Software Engineer building Python, FastAPI, React.js, and PostgreSQL web applications with clean architecture and automated testing.
EDUCATION
B.Tech Computer Science — IIIT Hyderabad (2020 - 2024) | 8.6 CGPA
PROJECTS
Clinic Scheduling Platform (React.js, FastAPI, PostgreSQL, Docker) https://github.com/nehagupta/clinic
- Architected role-based JWT authentication, PostgreSQL booking constraints, and graceful API error handling.
- Implemented PyTest integration tests and Docker Compose deployment with Nginx reverse proxy.
Code Review Assistant (Python, FastAPI, Redis, React.js) https://github.com/nehagupta/reviewer
- Built asynchronous webhook pipelines with Redis queues, structured validation, and modular frontend components.
- Deployed containerized services on AWS with GitHub Actions CI/CD workflows.
TECHNICAL SKILLS
Python, FastAPI, React.js, PostgreSQL, Redis, Docker, PyTest, AWS, Nginx, Git, CI/CD
"""

SENIOR_CLOUD_JD = """Senior Staff Cloud Architect (6+ years of experience required).
Must have deep expertise in Kubernetes, Terraform, Go, Rust, AWS, Microservices, and Distributed Systems.
"""

INVOICE_DOC = """TAX INVOICE
Invoice No: INV-2026-0091
Bill To: Acme Corp
GSTIN: 29ABCDE1234F1Z5
Subtotal: 2400 | CGST 9%: 216 | Grand Total: 2832
"""


class TestSeekrV2Suite(unittest.TestCase):
    def test_01_invoice_rejected(self) -> None:
        valid, reason = validate_is_resume(INVOICE_DOC)
        self.assertFalse(valid)
        self.assertIn("invoice", reason.lower())

    def test_02_scanned_empty_pdf_detected(self) -> None:
        ext = analyze_extraction_quality("", source_format="pdf", page_count=1, empty_pages=1)
        self.assertTrue(ext.is_scanned_or_empty)
        self.assertEqual(ext.extraction_confidence, "Low")
        with self.assertRaises(ValueError):
            evaluate_resume_strict("   ", extraction_report=ext)

    def test_03_core_score_differentiation_and_repeatability(self) -> None:
        r_exc = evaluate_resume_strict(EXCELLENT_EXPERIENCED, target_role="Backend Engineer")
        r_avg = evaluate_resume_strict(AVERAGE_FRESHER, target_role="Junior Developer")
        r_weak = evaluate_resume_strict(WEAK_RESUME, target_role="Software Developer")
        r_exc_repeat = evaluate_resume_strict(EXCELLENT_EXPERIENCED, target_role="Backend Engineer")

        self.assertEqual(r_exc["ats_score"], r_exc_repeat["ats_score"])
        self.assertGreaterEqual(r_exc["ats_score"], 88)
        self.assertLess(r_avg["ats_score"], 75)
        self.assertLess(r_weak["ats_score"], 50)
        self.assertGreater(r_exc["ats_score"], r_avg["ats_score"])
        self.assertGreater(r_avg["ats_score"], r_weak["ats_score"])

    def test_04_two_column_and_reading_order_risks(self) -> None:
        r_col = evaluate_resume_strict(TWO_COLUMN_GARBLED)
        self.assertEqual(r_col["confidence_indicators"]["extraction_confidence"], "Low")
        self.assertLess(r_col["extraction_quality"]["extraction_score"], 55)

        r_ord = evaluate_resume_strict(WRONG_READING_ORDER)
        self.assertTrue(r_ord["extraction_quality"]["reading_order_risk"])

    def test_05_duplicate_projects_detected(self) -> None:
        r_dup = evaluate_resume_strict(DUPLICATE_PROJECTS)
        self.assertTrue(any(p["is_duplicate"] for p in r_dup["project_case_studies"]))

    def test_06_fake_achievements_and_bad_dates_flagged(self) -> None:
        r_fake = evaluate_resume_strict(FAKE_ACHIEVEMENTS)
        self.assertLess(r_fake["ats_score"], 60)
        crit = [i for i in r_fake["issues"] if i["severity"] == "Critical"]
        self.assertGreaterEqual(len(crit), 2)

    def test_07_listed_vs_demonstrated_skills_and_strong_no_metrics(self) -> None:
        r_weak = evaluate_resume_strict(WEAK_RESUME)
        self.assertGreaterEqual(len(r_weak["skills_analysis"]["unsupported"]), 10)

        r_nom = evaluate_resume_strict(STRONG_NO_METRICS, target_role="Full Stack Engineer")
        self.assertGreaterEqual(r_nom["project_quality_score"], 65)
        self.assertEqual(r_nom["confidence_indicators"]["evaluation_confidence"], "High")

    def test_08_jd_mismatch_keeps_scores_separate(self) -> None:
        r_jd = evaluate_resume_strict(AVERAGE_FRESHER, job_description=SENIOR_CLOUD_JD, target_role="Cloud Architect")
        jd = r_jd["jd_match"]
        self.assertTrue(jd["has_jd"])
        self.assertEqual(jd["resume_quality_score"], r_jd["ats_score"])
        self.assertLess(jd["jd_match_score"], 35)
        self.assertIn("High mismatch", jd["seniority_mismatch"])

    def test_09_recruiter_simulations_and_improvement_studio_no_fake_numbers(self) -> None:
        r = evaluate_resume_strict(AVERAGE_FRESHER, target_role="Software Developer")
        self.assertEqual(len(r["recruiter_simulations"]), 3)
        roles = {sim["role"] for sim in r["recruiter_simulations"]}
        self.assertEqual(roles, {"Technical Recruiter", "HR Recruiter", "Hiring Manager"})
        for rw in r["improvement_studio"]:
            self.assertNotIn("40%", rw["improved"])
            self.assertNotIn("99%", rw["improved"])

    def test_10_version_comparison(self) -> None:
        v1 = evaluate_resume_strict(WEAK_RESUME, target_role="Software Developer")
        v2 = evaluate_resume_strict(EXCELLENT_EXPERIENCED, target_role="Software Developer")
        diff = compare_resume_versions(v1, v2, "Draft 1", "Final")
        self.assertGreater(diff.overall_delta, 40)
        self.assertTrue(len(diff.resolved_issues) > 0)

    def test_11_cover_letter_regression(self) -> None:
        cl = generate_cover_letter(EXCELLENT_EXPERIENCED, company_name="Stripe", target_role="Backend Engineer")
        self.assertIn("PRIYA SHARMA", cl["cover_letter"])
        self.assertNotIn("AYUSH", cl["cover_letter"])
        # Verify analyze_resume wrapper still works
        res = analyze_resume(AVERAGE_FRESHER, target_role="Junior Developer")
        self.assertEqual(res["ats_score"], evaluate_resume_strict(AVERAGE_FRESHER, target_role="Junior Developer")["ats_score"])


if __name__ == "__main__":
    unittest.main()
