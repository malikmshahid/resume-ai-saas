# ScanPass — AI Resume / ATS Optimizer

Resume upload karo + job description paste karo → AI batayega match score,
missing keywords, ATS parsing issues, aur behtar bullet points.

## Project Structure

```
resume-ai-saas/
├── backend/
│   ├── main.py            # FastAPI app, /analyze endpoint
│   ├── resume_parser.py   # PDF/DOCX se text extract
│   ├── ai_analyzer.py     # Claude API call + JSON parsing
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    └── index.html         # Single-file UI (vanilla JS, no build step)
```

## Backend Setup

```bash
cd backend
pip install -r requirements.txt

# .env file banao
cp .env.example .env
# .env mein apni Anthropic API key daalo:
# ANTHROPIC_API_KEY=sk-ant-...

# Run karo
python main.py
# Server chalega: http://localhost:8000
```

Test karne k liye: `http://localhost:8000/health` open karo, `{"status":"ok"}` aana chahiye.

## Frontend Setup

`frontend/index.html` ko seedha browser mein khol sakte ho — koi build step nahi chahiye.

Agar backend kisi doosre URL pe deployed hai (localhost nahi), to `index.html` khulne se
pehle browser console mein ya HTML mein ye line add karo:

```html
<script>window.SCANPASS_API_URL = "https://your-backend-url.com";</script>
```

Ye `<script src="...">` wali line se **pehle** honi chahiye jahan API_BASE_URL use hota hai —
ya seedha `index.html` k andar `const API_BASE_URL = ...` line edit kar do.

## Deployment (Production)

**Backend:** Railway, Render, ya Fly.io pe deploy karo (free tier available).
- Environment variable set karo: `ANTHROPIC_API_KEY`
- Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

**Frontend:** Netlify, Vercel, ya GitHub Pages pe `index.html` deploy karo (static hosting).
- Deploy se pehle `API_BASE_URL` ko apne live backend URL se update kar do.

## Monetization Plan

1. **Free tier**: 1 scan/day (rate-limit backend side se, user IP ya session based)
2. **Paid tier**: Gumroad se ek-time credits pack (jaise "10 scans - $5") ya monthly
   subscription. CyberShield mein jo Supabase license system banaya tha, wahi pattern
   yahan bhi reuse ho sakta hai — license key generate ho, backend verify kare before
   allowing scan.
3. **B2B angle**: Career counselors, university placement cells, recruitment agencies ko
   bulk licenses bech sakte ho.

## Next Steps / TODO

- [ ] Rate limiting add karo (free tier abuse na ho)
- [ ] Supabase license verification integrate karo (CyberShield wala pattern)
- [ ] Resume history save karo (Supabase DB, user login k saath)
- [ ] PDF export of the analysis report
- [ ] Gumroad product listing bana kar backend se webhook connect karo
