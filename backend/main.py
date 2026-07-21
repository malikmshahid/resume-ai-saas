"""
Resume AI Optimizer - Backend API
Endpoints:
  POST /analyze  -> upload resume file + job description, get AI analysis
  GET  /health   -> health check
"""
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from resume_parser import parse_resume
from ai_analyzer import analyze_resume

app = FastAPI(title="Resume AI Optimizer API", version="1.0.0")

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
    resume_file: UploadFile = File(...),
    job_description: str = Form(...),
):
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
