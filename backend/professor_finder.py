"""
Professor Finder
Uses a search API (Serper.dev — https://serper.dev) to surface public faculty
profile pages matching a field of study / country / academic level. This does
NOT scrape emails directly or guarantee accuracy — it returns links to public
pages so the user can open them, confirm the professor's real contact info
themselves, and then add that professor manually. Requires a SERPER_API_KEY
environment variable (free tier available at serper.dev).
"""
import os
import requests

SERPER_API_KEY = os.environ.get("SERPER_API_KEY", "")
SERPER_URL = "https://google.serper.dev/search"


def suggest_professors(field_of_study: str, country: str, academic_level: str = "", count: int = 6) -> list:
    if not SERPER_API_KEY:
        raise RuntimeError(
            "Professor search isn't configured yet — a SERPER_API_KEY is needed on the backend."
        )

    if not field_of_study.strip() or not country.strip():
        raise RuntimeError("Field of study and country are required to search.")

    level_term = f"{academic_level} " if academic_level else ""
    query = f'{field_of_study} professor faculty {level_term}{country} research email contact'

    try:
        resp = requests.post(
            SERPER_URL,
            headers={"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"},
            json={"q": query, "num": count},
            timeout=15,
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as e:
        raise RuntimeError(f"Professor search failed: {e}")

    results = []
    for item in data.get("organic", [])[:count]:
        results.append({
            "title": item.get("title", ""),
            "link": item.get("link", ""),
            "snippet": item.get("snippet", ""),
        })

    if not results:
        raise RuntimeError("No public faculty pages found for that search — try a broader field or country.")

    return results
