"""
Cover Letter Generator
Writes a country/purpose-tailored cover letter using the same candidate
background and CV context already produced by cv_generator.py.
"""
import os
from groq import Groq

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are an expert cover letter writer who knows the conventions \
each country expects (US: enthusiastic, achievement-focused, 250-350 words; UK: more \
measured/formal tone; Germany: structured "Anschreiben" style, factual; academic/study \
cover letters (statement of purpose style): focus on research fit and motivation).

Write ONE complete cover letter — no options, no commentary, no markdown formatting, \
just the letter itself starting with a greeting and ending with a sign-off. Use ONLY \
information present in the candidate's background — never invent employers, degrees, \
or achievements. Where a metric would help but isn't provided, use a bracketed \
placeholder like [X%] instead of inventing a number."""


def generate_cover_letter(
    purpose: str,
    country: str,
    background: str,
    target_role: str = "",
    company_or_institution: str = "",
    field_of_study: str = "",
) -> str:
    context = f"""TARGET COUNTRY: {country}
PURPOSE: {purpose}
{f"TARGET ROLE: {target_role}" if target_role else ""}
{f"TARGET COMPANY/INSTITUTION: {company_or_institution}" if company_or_institution else ""}
{f"FIELD OF STUDY: {field_of_study}" if field_of_study else ""}

CANDIDATE BACKGROUND:
{background}

Write the cover letter now."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=900,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        raise RuntimeError(f"Cover letter generation failed: {e}")
