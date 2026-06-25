# CoverCanvas – AI Cover Letter Generator

A FastAPI backend + browser UI that generates tailored, professional cover letters using Google Gemini. Built for students and fresh graduates.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Open .env and replace the placeholder with your real Gemini API key:
```

## Run

```bash
uvicorn app.main:app --reload
```

## Using the UI

Once the server is running, open your browser and go to:

```
http://localhost:8000
```

The UI (CoverCanvas) has three tabs:

| Tab | What it does |
|---|---|
| **Generate** | Fill in job details and generate a cover letter with a word count |
| **Templates** | Pick from 3 pre-filled student examples and load them into the form |
| **History** | Browse all previously generated cover letters |

## API Endpoints

### `POST /generate`
Generates a cover letter and returns JSON.

```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "job_title": "Python Developer",
    "company_name": "Systems Ltd",
    "job_description": "Looking for a Python developer with FastAPI experience.",
    "candidate_background": "Final-year CS student, built 3 AI projects.",
    "tone": "confident",
    "word_limit": 250
  }'
```

**Response:**
```json
{
  "letter": "Dear Hiring Manager, ...",
  "word_count": 238
}
```

**Request fields:**

| Field | Type | Required | Notes |
|---|---|---|---|
| `job_title` | string | ✅ | Max 120 characters |
| `company_name` | string | ✅ | Max 120 characters |
| `job_description` | string | ✅ | Max 4000 characters |
| `candidate_background` | string | ✅ | Max 3000 characters |
| `tone` | string | ✅ | `"formal"`, `"conversational"`, or `"confident"` |
| `word_limit` | integer | ❌ | Default 300, min 50, max 1000 |

---

### `GET /history`
Returns all previously generated cover letters.

```bash
curl http://localhost:8000/history
```

---

### `GET /templates`
Returns 3 pre-filled example requests students can copy and use.

```bash
curl http://localhost:8000/templates
```

---

### `GET /health`
Returns the API status and active model name.

```bash
curl http://localhost:8000/health
# → {"status":"ok","model":"gemini-2.0-flash"}
```

---

## Changing the AI Model

Open `app/llm_client.py` and change the `MODEL` variable:

```python
MODEL = "gemini-2.0-flash"   # default — fast
# MODEL = "gemini-2.5-flash" # newer generation
# MODEL = "gemini-2.5-pro"   # highest quality, slower
```

The server auto-reloads when running with `--reload`, so no restart is needed.

## Interactive API Docs

```
http://localhost:8000/docs
```
