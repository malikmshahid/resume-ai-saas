"""
AI Analyzer
Sends resume text + job description to Claude and gets back a structured
ATS-style analysis: match score, missing keywords, section-wise feedback,
and improved bullet point suggestions.
"""
import os
import json
import re
from groq import Groq

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are an expert ATS (Applicant Tracking System) resume reviewer \
and professional career coach. You analyze a candidate's resume against a specific \
job description and return ONLY a valid JSON object — no markdown fences, no preamble, \
no extra commentary. The JSON must follow this exact schema:

{
  "match_score": <integer 0-100>,
  "verdict": "<one short sentence summary>",
  "missing_keywords": ["keyword1", "keyword2", ...],
  "matched_keywords": ["keyword1", "keyword2", ...],
  "ats_issues": ["issue1", "issue2", ...],
  "section_feedback": {
    "summary": "<feedback on resume summary/objective section>",
    "experience": "<feedback on work experience section>",
    "skills": "<feedback on skills section>",
    "education": "<feedback on education section>"
  },
  "improved_bullets": [
    {"original": "<original bullet from resume>", "improved": "<rewritten stronger version>"}
  ],
  "overall_suggestions": ["suggestion1", "suggestion2", "suggestion3"]
}

Rules:
- match_score reflects how well the resume aligns with the job description for ATS keyword \
matching AND human recruiter appeal.
- missing_keywords: important skills/terms from the job description absent in the resume.
- matched_keywords: important skills/terms present in both.
- ats_issues: formatting or structural problems that could confuse an ATS parser \
(e.g. tables, headers/footers, missing section titles, unusual fonts noted in text flow, \
no clear job titles/dates).
- improved_bullets: pick 3-5 of the weakest existing bullets and rewrite them to be more \
quantified, action-oriented, and keyword-aligned. Never invent fake numbers/metrics that \
aren't plausible from context — instead prompt the candidate to add real metrics using \
brackets like [X%] or [X hours].
- Be honest and specific. Do not be generically positive if the resume is a poor match.
- Return ONLY the JSON object, nothing else."""


def _extract_json(raw_text: str) -> dict:
    """Strip markdown fences if present and parse JSON safely."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```json\s*|^```\s*|```$", "", cleaned, flags=re.MULTILINE).strip()
    return json.loads(cleaned)


def analyze_resume(resume_text: str, job_description: str) -> dict:
    """
    Calls Claude with the resume text and job description, returns parsed
    structured analysis dict. Raises RuntimeError on API or parsing failure.
    """
    user_message = f"""JOB DESCRIPTION:
{job_description}

---

CANDIDATE RESUME:
{resume_text}

---

Analyze this resume against the job description and return the JSON object as specified."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=4000,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
        )
        raw_text = response.choices[0].message.content
        return _extract_json(raw_text)

    except json.JSONDecodeError as e:
        raise RuntimeError(f"AI response could not be parsed as JSON: {e}")
    except Exception as e:
        raise RuntimeError(f"AI analysis failed: {e}")
