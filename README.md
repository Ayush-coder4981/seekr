# Seekr — evidence-backed resume intelligence

Seekr is a resume audit product built around a deterministic Python evaluation engine. The new interface is a Next.js application designed to reduce cognitive load: it leads with the few highest-impact actions, then lets people expand into the underlying evidence.

## Architecture

```text
Browser (Next.js + TypeScript + Tailwind + shadcn-style primitives)
                         │ HTTPS / JSON + multipart
                         ▼
FastAPI adapter ───► Existing Python intelligence engine
                         │
     document processor · strict evaluator · skill evidence · project audit
     recruiter simulation · job matcher · factual improvement suggestions
```

The API does not persist uploaded resumes. It processes uploads in memory and returns the audit to the browser. The in-browser history is session-only; add authenticated storage only when the product has an explicit retention policy.

## What remains deterministic

- The 100-point score, score breakdown, skills evidence, project audit, recruiter simulation, job matcher, and improvement suggestions remain in the existing Python modules.
- Gemini is optional and is never required by the FastAPI route. Do not send a personal API key from the browser.
- AI-generated narrative must never change the deterministic score.

## Features

- **AI Resume Analyzer**: Parses uploaded PDF, DOCX, or TXT resumes (`pypdf`, `pdfplumber`, `python-docx`), computes an ATS & role-fit score, highlights strengths and skill gaps, and generates actionable improvement suggestions using Gemini (`gemini-3.8-flash` default, with `gemini-3.1-pro-preview` and `gemini-4-carbon` options).
- **Automated Cover Letter Generator**: Drafts tailored, editable cover letters grounded in your resume projects and target job description.
- **Real-Time Employer Search**: Queries live remote and tech job boards ([Remotive API](https://remotive.com/api/remote-jobs) and [Arbeitnow API](https://www.arbeitnow.com/api/job-board-api)) and ranks opportunities by skill match against your resume.
- **Offline Demo Mode**: Works out of the box even without a Gemini API key so you can test the full workflow locally.

## Project Structure

```text
seekr/
├── app.py                  # Streamlit multi-tab UI
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── utils/
│   ├── __init__.py
│   ├── resume_parser.py    # PDF/DOCX/TXT extraction & skill detection
│   ├── gemini_service.py   # google-genai integration + Demo Mode fallback
│   └── job_search.py       # Live job board client & skill-match scoring
└── tests/
    └── test_seekr.py       # Unit tests for core modules
```

## Setup & Run Locally

1. **Create a virtual environment and install dependencies**:

   ```bash
   cd seekr
   python -m venv .venv
   source .venv/bin/activate   # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure your Gemini API key** (see [Google AI Studio](https://aistudio.google.com/docs/api-key)):

   ```bash
   cp .env.example .env
   # Edit .env and set GEMINI_API_KEY=your_actual_key
   ```

   *(Note: You can also paste your API key directly in the Streamlit sidebar, or leave it blank to use Demo Mode.)*

3. **Run the Streamlit app**:

   ```bash
   streamlit run app.py
   ```

4. **Run unit tests**:

   ```bash
   python -m unittest discover -s tests -v
   ```

## References

- [Google GenAI Python SDK](https://aistudio.google.com/docs/libraries)
- [Gemini API Models](https://aistudio.google.com/docs/models)
- [Streamlit `st.file_uploader` Docs](https://docs.streamlit.io/develop/api-reference/widgets/st.file_uploader)

## New product UI and API

The legacy Streamlit app is retained as a compatibility interface in `app.py`. The production-oriented interface lives in `frontend/` and talks to `backend/main.py`; both use the same existing `utils/` evaluation modules.

### Run the backend

Use Python 3.11+.

```bash
cd seekr
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy backend\.env.example .env
uvicorn backend.main:app --reload --port 8000
```

The API health check is `http://localhost:8000/health` and API docs are at `http://localhost:8000/docs`.

### Run the frontend

```bash
cd seekr/frontend
copy .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000`. Ensure `NEXT_PUBLIC_API_URL` points to the backend URL.

## Environment variables

| Location | Variable | Meaning |
| --- | --- | --- |
| `frontend/.env.local` | `NEXT_PUBLIC_API_URL` | Public FastAPI base URL |
| `backend/.env` | `CORS_ORIGINS` | Comma-separated approved frontend origins |
| `backend/.env` | `MAX_UPLOAD_BYTES` | Maximum upload size; default 5 MB |
| root `.env` | `GEMINI_API_KEY` | Optional server-only Gemini key; never expose it as `NEXT_PUBLIC_*` |

## Deployment path (prepared, not published)

1. Create a GitHub repository and push this `seekr` directory. Never commit `.env` files or API keys.
2. Deploy `frontend/` to Vercel (choose `frontend` as Root Directory). `frontend/vercel.json` supplies the build config.
3. Deploy the Python service to Render, Railway, Fly.io, or Cloud Run using `backend/Dockerfile`. If the repository contains other folders, make `seekr` the service root.
4. Set the frontend's `NEXT_PUBLIC_API_URL` to the backend HTTPS URL.
5. Set the backend `CORS_ORIGINS=https://your-vercel-domain.vercel.app`, then redeploy the backend and frontend.
6. Test text paste, PDF upload, and JD match on the public URL.

No GitHub repository, Vercel project, or hosting account has been accessed or changed.

## Privacy note

Resume data can include sensitive personal information. The shipped API processes files in memory and does not persist them. Establish retention, deletion, access controls, and a privacy notice before adding accounts or persistent storage.
