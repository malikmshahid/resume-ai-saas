"""
CV Generator
Builds a country-tailored, purpose-specific CV (work or study) from the
candidate's background text (and optionally an existing resume's parsed text).
Uses the same Groq LLM setup as ai_analyzer.py.
"""
import os
import json
import re
from groq import Groq

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are an expert international CV/resume writer. You know the \
specific conventions each country expects for CVs and resumes (length, whether a \
photo/DOB/nationality is included, section order, tone, format — e.g. US resumes are \
1-2 pages with no photo and are achievement-driven; German/EU CVs often use the \
Europass-style structure and may include a photo; UK CVs include a personal statement; \
academic/study CVs for scholarships emphasize research interests, publications, and \
academic achievements over work metrics).

You return ONLY a valid JSON object — no markdown fences, no preamble, no extra \
commentary. The JSON must follow this exact schema:

{
  "country_notes": "<1-2 sentences on CV conventions you applied for this country/purpose>",
  "header": {"full_name": "...", "tagline": "...", "location": "...", "email": "...", "phone": "..."},
  "summary": "<3-4 sentence professional/academic summary tailored to purpose and country>",
  "education": [
    {"degree": "...", "institution": "...", "year": "...", "details": "..."}
  ],
  "experience": [
    {"role": "...", "organization": "...", "dates": "...", "bullets": ["...", "..."]}
  ],
  "skills": ["skill1", "skill2", ...],
  "projects": [
    {"name": "...", "description": "..."}
  ],
  "extra_section": {"title": "<e.g. 'Research Interests' or 'Certifications'>", "items": ["...", "..."]},
  "platform_recommendation": {
    "platform": "<e.g. 'Upwork', 'LinkedIn', 'Fiverr', 'Company career pages', or 'null' if purpose is study>",
    "reasoning": "<1-2 sentences on why this platform fits their skills/target role>",
    "profile_tips": ["<short actionable tip 1>", "<short actionable tip 2>", "<short actionable tip 3>"]
  }
}

Rules:
- If purpose is "study", weight education, research interests, academic projects, and \
relevant coursework/publications higher; experience section can be lighter or omitted \
(empty list) if not relevant.
- If purpose is "work", weight experience and quantified achievements higher.
- Use ONLY information present in the candidate's background text. Never invent \
companies, degrees, dates, or metrics that weren't mentioned. Where a real metric is \
missing but would strengthen a bullet, use a bracketed placeholder like [X%] instead \
of inventing a number.
- Keep bullets action-oriented and concise.
- If purpose is "work", fill "platform_recommendation" with a real, specific platform \
(e.g. a freelancing platform like Upwork/Fiverr, a job board like LinkedIn, or "Company \
career pages" for corporate roles) that best fits the candidate's actual skills and the \
target role — base it on their background, not a generic guess. If purpose is "study", \
set platform_recommendation.platform to null and leave reasoning/profile_tips empty.
- Return ONLY the JSON object, nothing else."""


def _extract_json(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```json\s*|^```\s*|```$", "", cleaned, flags=re.MULTILINE).strip()
    return json.loads(cleaned)


def generate_cv(
    purpose: str,
    country: str,
    background: str,
    field_of_study: str = "",
    intake_year: str = "",
    intake_month: str = "",
    target_role: str = "",
    style: str = "professional",
    target_pages: str = "1",
    mode: str = "new",
    academic_level: str = "",
) -> dict:
    """
    purpose: "work" or "study"
    style: "simple" or "professional"
    target_pages: "1" or "2"
    mode: "new" (build a fresh tailored CV) or "enhance" (keep the original
          resume's section order/structure, only improve wording, keywords,
          and consistency — do not restructure or add unrelated sections)
    Returns structured CV dict. Raises RuntimeError on API/parsing failure.
    """
    context_lines = [f"TARGET COUNTRY: {country}", f"PURPOSE: {purpose}"]
    if purpose == "study":
        if academic_level:
            context_lines.append(f"APPLYING FOR DEGREE LEVEL: {academic_level}")
        if field_of_study:
            context_lines.append(f"FIELD OF STUDY: {field_of_study}")
        if intake_year or intake_month:
            context_lines.append(f"TARGET INTAKE: {intake_month} {intake_year}".strip())
    elif purpose == "work":
        if target_role:
            context_lines.append(f"TARGET ROLE/PLATFORM: {target_role}")

    context_lines.append(f"STYLE: {style} (simple = minimal wording, short bullets, no jargon; "
                          f"professional = polished, achievement-driven, industry-standard tone)")
    context_lines.append(f"TARGET LENGTH: approximately {target_pages} page(s) — size the number of "
                          f"bullets, entries, and detail level to fit this length naturally, don't "
                          f"pad or cram.")

    if mode == "enhance":
        context_lines.append(
            "MODE: ENHANCE EXISTING RESUME. The candidate's background below IS their current "
            "resume — keep the SAME sections and SAME overall order (don't invent unrelated new "
            "sections or reorder existing ones). Within that structure, make VISIBLE, SUBSTANTIVE "
            "improvements, not just minor wording tweaks: "
            "(1) rewrite weak or passive bullets into strong action-verb, achievement-focused "
            "statements; (2) add quantification wherever plausible using bracketed placeholders "
            "like [X%] or [Y clients] if no real number was given; (3) tighten anything wordy or "
            "vague; (4) fix inconsistent tense, formatting, or terminology; (5) align keywords "
            "with the target country/role/field so it reads stronger for both ATS systems and "
            "human reviewers. The candidate should be able to immediately see this is a clear "
            "upgrade over what they submitted, not a copy with a few words changed. If a section "
            "(e.g. projects) is absent from the original, leave it empty rather than adding one."
        )
    else:
        context_lines.append(
            "MODE: BUILD NEW. Restructure and tailor the CV fully for the target country and "
            "purpose, choosing the section order and emphasis that best fits."
        )

    user_message = f"""{chr(10).join(context_lines)}

CANDIDATE BACKGROUND (raw notes or existing resume text):
{background}

---

Generate the CV as the JSON object specified."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=4000,
            response_format={"type": "json_object"},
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
        raise RuntimeError(f"CV generation failed: {e}")


def regenerate_section(
    section_name: str,
    current_content: str,
    country: str,
    purpose: str,
    instruction: str = "",
) -> str:
    """
    Regenerate/improve a single CV section's text. Returns plain improved text
    (not JSON) so it can be dropped straight into the editable field.
    """
    prompt = f"""You are an expert CV writer. Rewrite the following "{section_name}" \
section of a CV targeted at {country} for the purpose of {purpose}. \
{f"Additional instruction: {instruction}" if instruction else ""}

Current content:
{current_content}

Return ONLY the rewritten section text — no preamble, no markdown, no quotes around it."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        raise RuntimeError(f"Section regeneration failed: {e}")
