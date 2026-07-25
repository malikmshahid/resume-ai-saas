"""
Outreach Email Generator
Drafts a personalized cold-outreach email to a professor, based on the
candidate's background and the professor's details (manually entered by
the user — this module does not scrape or look up contact data itself).
"""
import os
from groq import Groq

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """You are an expert at writing cold-outreach emails from prospective \
graduate students/researchers to professors. Write emails that are:
- Concise (150-220 words max)
- Specific — reference the professor's actual research area/interest given, not generic flattery
- Respectful of the professor's time — no walls of text
- Clear about what the student wants (an opening for research collaboration,
  PhD/MPhil supervision, or program guidance) without being presumptuous
- Professional but warm in tone, never overly formal or robotic

Return ONLY the email in this exact format, nothing else:

SUBJECT: <subject line>

<email body, starting with a greeting, ending with a professional sign-off>"""


def draft_outreach_email(
    professor_name: str,
    university: str,
    research_area: str,
    candidate_background: str,
    field_of_study: str = "",
    academic_level: str = "",
    extra_notes: str = "",
) -> dict:
    context = f"""Professor: {professor_name}
University: {university}
Professor's research area/interest: {research_area}
Candidate's field of study: {field_of_study}
Candidate's target degree level: {academic_level}
{f"Additional notes from candidate: {extra_notes}" if extra_notes else ""}

Candidate's background:
{candidate_background}

Write the outreach email now."""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            max_tokens=600,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": context},
            ],
        )
        raw = response.choices[0].message.content.strip()

        subject = ""
        body = raw
        if raw.upper().startswith("SUBJECT:"):
            lines = raw.split("\n", 1)
            subject = lines[0].replace("SUBJECT:", "", 1).strip()
            body = lines[1].strip() if len(lines) > 1 else ""

        return {"subject": subject, "body": body}

    except Exception as e:
        raise RuntimeError(f"Email drafting failed: {e}")
