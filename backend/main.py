"""
Resume AI Optimizer - Backend API
Endpoints:
  POST /analyze  -> upload resume file + job description, get AI analysis
  GET  /health   -> health check
"""
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
from datetime import date

load_dotenv()

from resume_parser import parse_resume
from ai_analyzer import analyze_resume
from cv_generator import generate_cv, regenerate_section
from outreach_generator import draft_outreach_email
from professor_finder import suggest_professors
from cover_letter_generator import generate_cover_letter

app = FastAPI(title="Resume AI Optimizer API", version="1.0.0")

# --- Simple in-memory daily usage limiter (per IP) ---
# NOTE: resets when the server restarts and doesn't share state across
# multiple instances. Good enough as a first cost-control safeguard;
# swap for a persistent store (Redis/Postgres) once traffic grows.
DAILY_FREE_LIMIT = int(os.environ.get("DAILY_FREE_LIMIT", "5"))
_usage_log: dict[str, dict[str, int]] = {}


def check_rate_limit(request: Request):
    ip = request.client.host if request.client else "unknown"
    today = date.today().isoformat()
    day_bucket = _usage_log.setdefault(ip, {})
    used = day_bucket.get(today, 0)
    if used >= DAILY_FREE_LIMIT:
        raise HTTPException(
            status_code=429,
            detail=f"Free daily limit of {DAILY_FREE_LIMIT} AI actions reached for today. Please try again tomorrow.",
        )
    day_bucket[today] = used + 1
    # keep the log from growing forever — drop old dates for this ip
    _usage_log[ip] = {today: day_bucket[today]}

# Allow frontend (any origin for now - lock down to specific domain before production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_FILE_SIZE_MB = 5
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/analyze")
async def analyze(
    request: Request,
    resume_file: UploadFile = File(...),
    job_description: str = Form(...),
):
    check_rate_limit(request)
    # --- Validate inputs ---
    if not job_description or len(job_description.strip()) < 30:
        raise HTTPException(
            status_code=400,
            detail="Job description is too short. Please paste the full job posting.",
        )

    if not resume_file.filename.lower().endswith((".pdf", ".docx")):
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported.",
        )

    file_bytes = await resume_file.read()

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size is {MAX_FILE_SIZE_MB}MB.",
        )

    # --- Parse resume text ---
    try:
        resume_text = parse_resume(resume_file.filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # --- Run AI analysis ---
    try:
        result = analyze_resume(resume_text, job_description)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return {
        "success": True,
        "filename": resume_file.filename,
        "analysis": result,
    }


@app.post("/generate-cv")
async def generate_cv_endpoint(
    request: Request,
    purpose: str = Form(...),  # "work" or "study"
    country: str = Form(...),
    background: str = Form(...),
    field_of_study: str = Form(""),
    intake_year: str = Form(""),
    intake_month: str = Form(""),
    academic_level: str = Form(""),
    target_role: str = Form(""),
    style: str = Form("professional"),
    target_pages: str = Form("1"),
    mode: str = Form("new"),
    resume_file: UploadFile = File(None),
):
    check_rate_limit(request)
    if purpose not in ("work", "study"):
        raise HTTPException(status_code=400, detail="purpose must be 'work' or 'study'.")

    if not country.strip():
        raise HTTPException(status_code=400, detail="Please select a target country.")

    if mode not in ("new", "enhance"):
        raise HTTPException(status_code=400, detail="mode must be 'new' or 'enhance'.")

    if mode == "enhance" and (resume_file is None or not resume_file.filename):
        raise HTTPException(
            status_code=400,
            detail="Enhance mode needs your existing resume uploaded (PDF or DOCX).",
        )

    full_background = background or ""

    # If an existing resume was uploaded, parse it and merge with typed background
    if resume_file is not None and resume_file.filename:
        if not resume_file.filename.lower().endswith((".pdf", ".docx")):
            raise HTTPException(
                status_code=400, detail="Only PDF and DOCX files are supported for upload."
            )
        file_bytes = await resume_file.read()
        try:
            resume_text = parse_resume(resume_file.filename, file_bytes)
            full_background = f"{full_background}\n\nEXISTING RESUME CONTENT:\n{resume_text}".strip()
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    if len(full_background.strip()) < 30:
        raise HTTPException(
            status_code=400,
            detail="Please provide more background info (or upload an existing resume) — too little to work with.",
        )

    try:
        cv = generate_cv(
            purpose=purpose,
            country=country,
            background=full_background,
            field_of_study=field_of_study,
            intake_year=intake_year,
            intake_month=intake_month,
            academic_level=academic_level,
            target_role=target_role,
            style=style,
            target_pages=target_pages,
            mode=mode,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return {"success": True, "cv": cv}


@app.post("/regenerate-section")
async def regenerate_section_endpoint(
    request: Request,
    section_name: str = Form(...),
    current_content: str = Form(...),
    country: str = Form(...),
    purpose: str = Form(...),
    instruction: str = Form(""),
):
    check_rate_limit(request)
    if not current_content.strip():
        raise HTTPException(status_code=400, detail="Nothing to regenerate — section is empty.")

    try:
        improved = regenerate_section(
            section_name=section_name,
            current_content=current_content,
            country=country,
            purpose=purpose,
            instruction=instruction,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return {"success": True, "content": improved}


@app.post("/parse-resume-only")
async def parse_resume_only_endpoint(resume_file: UploadFile = File(...)):
    if not resume_file.filename or not resume_file.filename.lower().endswith((".pdf", ".docx")):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported.")
    file_bytes = await resume_file.read()
    try:
        text = parse_resume(resume_file.filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"success": True, "text": text}


@app.post("/draft-outreach-email")
async def draft_outreach_email_endpoint(
    request: Request,
    professor_name: str = Form(...),
    university: str = Form(...),
    research_area: str = Form(""),
    candidate_background: str = Form(...),
    field_of_study: str = Form(""),
    academic_level: str = Form(""),
    extra_notes: str = Form(""),
):
    check_rate_limit(request)
    if not professor_name.strip() or not university.strip():
        raise HTTPException(status_code=400, detail="Professor name and university are required.")
    if len(candidate_background.strip()) < 20:
        raise HTTPException(status_code=400, detail="Please provide some background about yourself first.")

    try:
        draft = draft_outreach_email(
            professor_name=professor_name,
            university=university,
            research_area=research_area,
            candidate_background=candidate_background,
            field_of_study=field_of_study,
            academic_level=academic_level,
            extra_notes=extra_notes,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return {"success": True, "draft": draft}


@app.post("/suggest-professors")
async def suggest_professors_endpoint(
    request: Request,
    field_of_study: str = Form(...),
    country: str = Form(...),
    academic_level: str = Form(""),
):
    check_rate_limit(request)
    try:
        results = suggest_professors(field_of_study, country, academic_level)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return {"success": True, "results": results}


@app.post("/generate-cover-letter")
async def generate_cover_letter_endpoint(
    request: Request,
    purpose: str = Form(...),
    country: str = Form(...),
    background: str = Form(...),
    target_role: str = Form(""),
    company_or_institution: str = Form(""),
    field_of_study: str = Form(""),
):
    check_rate_limit(request)
    if len(background.strip()) < 20:
        raise HTTPException(status_code=400, detail="Please provide some background first.")
    try:
        letter = generate_cover_letter(
            purpose=purpose,
            country=country,
            background=background,
            target_role=target_role,
            company_or_institution=company_or_institution,
            field_of_study=field_of_study,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return {"success": True, "letter": letter}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
