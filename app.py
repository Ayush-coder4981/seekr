"""Seekr V2: Advanced Recruiter Intelligence & Resume Optimization Platform (Streamlit UI)."""

from __future__ import annotations

import json
import os

from dotenv import load_dotenv
import streamlit as st

from utils.document_processor import process_resume_document
from utils.gemini_service import DEFAULT_MODEL, analyze_resume, generate_cover_letter
from utils.job_search import search_jobs
from utils.version_compare import compare_resume_versions

load_dotenv()

st.set_page_config(page_title="Seekr V2 — Recruiter Intelligence Platform", page_icon="🎯", layout="wide")

st.title("🎯 Seekr V2 — Recruiter Intelligence & Resume Optimization Engine")
st.caption("Strict 100-point rubric · 5-tier skill verification · 14-point project case studies · 3 recruiter simulations · Version comparison")

with st.sidebar:
    st.header("⚙️ Settings")
    api_key_input = st.text_input("Gemini API Key (Optional)", value=os.getenv("GEMINI_API_KEY", ""), type="password")
    model_choice = st.selectbox("Gemini Model", ["gemini-3.8-flash", "gemini-3.1-pro-preview", "gemini-4-carbon"], index=0)
    st.divider()
    st.subheader("📄 Upload Resume")
    uploaded_file = st.file_uploader("Upload PDF, DOCX, TXT, or MD", type=["pdf", "docx", "txt", "md"])
    pasted_resume = st.text_area("Or paste resume text", height=150)

resume_text = ""
ext_report = None
if uploaded_file is not None:
    try:
        resume_text, ext_report = process_resume_document(uploaded_file, uploaded_file.name)
    except Exception as exc:
        st.sidebar.error(f"Could not parse file: {exc}")
elif pasted_resume.strip():
    resume_text = pasted_resume.strip()

if "versions" not in st.session_state:
    st.session_state["versions"] = []

tab_audit, tab_jd, tab_studio, tab_versions, tab_cover, tab_jobs = st.tabs([
    "📊 Recruiter Audit", "🎯 JD Match", "✨ Improvement Studio", "🔀 Version Compare", "✉️ Cover Letter", "💼 Job Radar"
])

with tab_audit:
    c1, c2 = st.columns([2, 1])
    with c1:
        target_role = st.text_input("Target Role (recommended)", placeholder="e.g. Backend Software Engineer")
    with c2:
        st.write("")
        st.write("")
        run_btn = st.button("🚀 Run V2 Recruiter Audit", type="primary", use_container_width=True)
    jd_input = st.text_area("Optional Target Job Description", height=100)

    if run_btn:
        if not resume_text:
            st.warning("Upload or paste a resume in the sidebar first.")
        else:
            with st.spinner("Running 10-category rubric, skill verification, project case studies & recruiter simulations..."):
                try:
                    res = analyze_resume(resume_text, job_description=jd_input, target_role=target_role, api_key=api_key_input, model=model_choice)
                    st.session_state["v2_result"] = res
                    label = uploaded_file.name if uploaded_file else f"Version {len(st.session_state['versions']) + 1}"
                    st.session_state["versions"].append({"label": label, "result": res})
                except Exception as exc:
                    st.error(str(exc))

    if "v2_result" in st.session_state:
        res = st.session_state["v2_result"]
        conf = res["confidence_indicators"]
        ext = res["extraction_quality"]
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Overall Score", f"{res['ats_score']}/100", res["band"])
        m2.metric("Market Readiness", res["market_readiness"])
        m3.metric("Project Quality", f"{res['project_quality_score']}/100")
        m4.metric("Extraction Quality", f"{ext['extraction_score']}/100", conf["extraction_confidence"])
        m5.metric("Evidence / Eval Conf.", f"{conf['evidence_confidence']} / {conf['evaluation_confidence']}")

        st.info(res["summary"])

        st.subheader("10-Category Section Breakdown")
        for cat in res["category_breakdown"]:
            st.progress(cat["score"] / cat["max"], text=f"{cat['name']}: {cat['score']} / {cat['max']}")

        st.subheader("Recruiter Simulation Perspectives")
        rcols = st.columns(3)
        for col, sim in zip(rcols, res["recruiter_simulations"]):
            with col.container(border=True):
                st.markdown(f"**{sim['role']}** — `{sim['verdict']}` ({sim['score_100']}/100)")
                st.caption(sim["reasoning"])
                for concern in sim["key_concerns"]:
                    st.markdown(f"- {concern}")

        with st.expander("5-Tier Skill Verification", expanded=False):
            for sk in res["skill_evidence"]:
                st.markdown(f"- **{sk['skill']}** (`{sk['classification']}`, {sk['category']}): {sk['evidence']} — *{sk['technical_depth']}*")

        with st.expander("Individual Project Case Studies (14 Dimensions)", expanded=False):
            for p in res["project_case_studies"]:
                st.markdown(f"**{p['title']}** — {p['score']}/100 ({p['verdict']})")
                st.caption("Present: " + ", ".join(p["dimensions_present"]))
                for rec in p["recommendations"]:
                    st.markdown(f"- {rec}")

        st.download_button("⬇️ Download Full V2 JSON Audit", data=json.dumps(res, indent=2), file_name="seekr_v2_audit.json", mime="application/json")

with tab_jd:
    if "v2_result" in st.session_state and st.session_state["v2_result"]["jd_match"]["has_jd"]:
        jd = st.session_state["v2_result"]["jd_match"]
        j1, j2, j3, j4 = st.columns(4)
        j1.metric("Resume Quality", f"{jd['resume_quality_score']}/100")
        j2.metric("JD Match", f"{jd['jd_match_score']}/100")
        j3.metric("Technical Match", f"{jd['technical_skill_match_score']}/100")
        j4.metric("Experience Relevance", f"{jd['experience_relevance_score']}/100")
        st.write("**Seniority Alignment:**", jd["seniority_mismatch"])
        st.write("**Demonstrated Matches:**", ", ".join(jd["demonstrated_matching_skills"]) or "None")
        st.write("**Missing Required Skills:**", ", ".join(jd["missing_skills"]) or "None")
    else:
        st.info("Paste a Job Description in the Recruiter Audit tab and run an audit to view 4-score JD matching.")

with tab_studio:
    if "v2_result" in st.session_state:
        for rw in st.session_state["v2_result"]["improvement_studio"]:
            with st.container(border=True):
                st.markdown(f"**{rw['section']}**")
                st.caption(f"Original: {rw['original']}")
                st.warning(f"Problem: {rw['problem']}")
                st.text_area("Improved Version (Editable)", value=rw["improved"], key=f"studio_{rw['id']}")
                st.caption(f"Why better: {rw['reason']} | Missing details needed: {rw['missing_details_prompt']}")
    else:
        st.info("Run a Recruiter Audit first to populate the Improvement Studio.")

with tab_versions:
    vers = st.session_state["versions"]
    if len(vers) >= 2:
        diff = compare_resume_versions(vers[-2]["result"], vers[-1]["result"], vers[-2]["label"], vers[-1]["label"])
        st.success(diff.summary)
        c1, c2, c3 = st.columns(3)
        c1.metric("Overall Delta", f"{diff.overall_delta:+d}")
        c2.metric("Project Quality Delta", f"{diff.project_quality_delta:+d}")
        c3.metric("ATS Delta", f"{diff.ats_delta:+.1f}")
    else:
        st.info("Upload and audit at least 2 resume versions to compare Before vs. After progress.")

with tab_cover:
    c1, c2, c3 = st.columns(3)
    cl_name = c1.text_input("Your Name")
    cl_company = c2.text_input("Target Company")
    cl_role = c3.text_input("Role Title")
    if st.button("✍️ Generate Cover Letter", type="primary"):
        if resume_text and cl_company and cl_role:
            out = generate_cover_letter(resume_text, cl_company, cl_role, candidate_name=cl_name, api_key=api_key_input, model=model_choice)
            st.text_area("Cover Letter", value=out["cover_letter"], height=280)
        else:
            st.warning("Upload a resume and enter Target Company & Role Title.")

with tab_jobs:
    q = st.text_input("Job Keyword", value="Python")
    if st.button("🔍 Search Live Jobs"):
        skills = st.session_state.get("v2_result", {}).get("skills_analysis", {}).get("listed", [])
        jobs, msg = search_jobs(query=q, candidate_skills=skills)
        st.caption(msg)
        for j in jobs:
            st.markdown(f"- **{j['title']}** at {j['company']} ({j['location']}) — {j['match_pct']}% match")
