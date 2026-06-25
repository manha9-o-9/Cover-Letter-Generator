"""
FastAPI entrypoint. Run with: uvicorn app.main:app --reload
"""
import time
import json
import os
from datetime import datetime
from threading import Lock
from dotenv import load_dotenv
load_dotenv()  # reads .env file so GEMINI_API_KEY is available
from collections import defaultdict
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.schemas import CoverLetterRequest, CoverLetterResponse, HealthResponse

from app.prompts import SYSTEM_PROMPT, build_user_prompt
from app.llm_client import stream_cover_letter, MODEL

app = FastAPI(title="Smart Cover Letter Generator")

# Serve index.html at the root
@app.get("/", include_in_schema=False)
def root():
    return FileResponse("index.html")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to your real frontend domain in production
    allow_methods=["POST", "GET"],
)

# Minimal in-memory rate limiter: 5 requests per minute per IP.
# Good enough for an MVP; swap for Redis-backed limiting before real traffic.
_request_log: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT = 5
WINDOW_SECONDS = 60

HISTORY_FILE = "history.json"
history_lock = Lock()


def _check_rate_limit(ip: str) -> None:
    now = time.time()
    recent = [t for t in _request_log[ip] if now - t < WINDOW_SECONDS]
    if len(recent) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Too many requests. Try again shortly.")
    recent.append(now)
    _request_log[ip] = recent


def save_to_history(req: CoverLetterRequest, generated_text: str) -> None:
    record = {
        "timestamp": datetime.utcnow().isoformat(),
        "job_title": req.job_title,
        "company_name": req.company_name,
        "job_description": req.job_description,
        "candidate_background": req.candidate_background,
        "tone": req.tone,
        "word_limit": req.word_limit,
        "generated_cover_letter": generated_text
    }
    with history_lock:
        history = []
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    history = json.load(f)
                    if not isinstance(history, list):
                        history = []
            except Exception:
                history = []
        
        history.append(record)
        
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok", model=MODEL)


@app.get("/history")
def get_history():
    with history_lock:
        if not os.path.exists(HISTORY_FILE):
            return []
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to read history: {str(e)}")


TEMPLATES = [
    {
        "name": "Software Engineering Intern",
        "description": "A CS student applying for a software internship at a tech company.",
        "request": {
            "job_title": "Software Engineering Intern",
            "company_name": "Arbisoft",
            "job_description": (
                "We are looking for a motivated software engineering intern to join our team. "
                "The ideal candidate should have knowledge of Python or JavaScript, "
                "familiarity with Git, and a passion for building software products."
            ),
            "candidate_background": (
                "Final-year BS Computer Science student at FAST-NUCES. "
                "Built a full-stack task management app using Django and React. "
                "Familiar with Git, REST APIs, and Agile workflows."
            ),
            "tone": "confident",
            "word_limit": 250,
        },
    },
    {
        "name": "Junior Data Analyst",
        "description": "A fresh graduate applying for a data analyst role.",
        "request": {
            "job_title": "Junior Data Analyst",
            "company_name": "Telenor Pakistan",
            "job_description": (
                "Seeking a junior data analyst to help analyze customer data and generate reports. "
                "Required skills: Excel, SQL, basic Python or R, and strong attention to detail."
            ),
            "candidate_background": (
                "Recent BS Statistics graduate from University of Karachi. "
                "Completed a data analysis project on e-commerce trends using Python and Pandas. "
                "Proficient in SQL and Excel, including pivot tables and VLOOKUP."
            ),
            "tone": "formal",
            "word_limit": 250,
        },
    },
    {
        "name": "Frontend Developer",
        "description": "A self-taught developer applying for a frontend role.",
        "request": {
            "job_title": "Frontend Developer",
            "company_name": "Folio3",
            "job_description": (
                "Looking for a frontend developer with experience in React.js and Tailwind CSS. "
                "Responsibilities include building responsive UIs, collaborating with designers, "
                "and integrating REST APIs."
            ),
            "candidate_background": (
                "Self-taught frontend developer and final-year IT student at Virtual University. "
                "Developed 3 React.js projects including a portfolio website and a weather app. "
                "Comfortable with Tailwind CSS, REST API integration, and GitHub."
            ),
            "tone": "conversational",
            "word_limit": 280,
        },
    },
]


@app.get("/templates")
def get_templates():
    """Returns 3 pre-filled example requests that students can copy and send to /generate."""
    return TEMPLATES


@app.post("/generate", response_model=CoverLetterResponse)
def generate(req: CoverLetterRequest, request: Request) -> CoverLetterResponse:
    _check_rate_limit(request.client.host)
    user_prompt = build_user_prompt(
        job_title=req.job_title,
        company_name=req.company_name,
        job_description=req.job_description,
        candidate_background=req.candidate_background,
        tone=req.tone,
        word_limit=req.word_limit,
    )

    # Collect all chunks from the generator into a single string
    full_letter = "".join(stream_cover_letter(SYSTEM_PROMPT, user_prompt))
    word_count = len(full_letter.split())

    if full_letter.strip():
        save_to_history(req, full_letter)

    return CoverLetterResponse(letter=full_letter, word_count=word_count)
