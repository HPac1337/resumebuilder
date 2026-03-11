# Resume Tailor — Project Scope

## Overview
A local Flask web app that tailors Ryan Pratt's resume to specific job descriptions using the Claude API. The user pastes a job description, receives fit and ATS scores, and if the fit is strong enough, generates a tailored PDF resume.

---

## Tech Stack
- **Python 3.13** — Flask web server
- **python-docx** — reads and writes the master .docx resume
- **docx2pdf** — converts the tailored .docx to PDF via Microsoft Word COM (Windows only)
- **anthropic SDK** — Claude Opus 4.6 for all AI operations
- **Flask** — local web UI
- **python-dotenv** — loads API key from .env

---

## File Structure
```
C:\Automations\ResumeBuilder\
├── Ryan Pratt Resume 2026 (Master).docx   # Master resume — never modified
├── app.py                                  # Flask routes
├── resume_parser.py                        # Reads/writes the docx
├── tailor.py                               # All Claude API calls + prompts
├── templates/
│   └── index.html                          # Single-page UI
├── output/                                 # Generated .docx and .pdf files
└── .env                                    # ANTHROPIC_API_KEY (not committed)
```

---

## How It Works

### Step 1 — Check Fit Score (`/score`)
- Reads the master resume and sends it + the job description to Claude
- Returns two scores (1.0–10.0):
  - **Fit Score** — overall human screener assessment (experience, skills, seniority match)
  - **ATS Score** — keyword density and match against the JD
- Both scores include a 2-3 sentence summary explaining strengths and gaps
- If fit score is **≥ 6.5**, the "Tailor & Generate PDF" button appears
- If fit score is **< 6.5**, the user is shown the feedback and prompted to try a different job

### Step 2 — Tailor Resume (`/tailor`)
- The fit and ATS summaries from Step 1 are passed into the tailoring prompt
- Claude rewrites three sections of the resume:
  1. **Professional Summary** — fully rewritten from scratch to address the specific role and fix concerns flagged by the scorer
  2. **Core Competencies** — four sections (Operations, Analytics & BI, Technical, Platforms) are reordered by relevance; skills within each section are reordered and irrelevant ones removed
  3. **Most Recent Job Bullets** (Corporate Merchandising Manager, Gold Flora) — bullets are selected, reordered, and rephrased for relevance (5–9 kept)
- The tailored content is applied to a **copy** of the master .docx (original never touched)
- The copy is converted to PDF via Word COM

### Step 3 — Score Comparison
- The tailored resume is scored using the same scoring call
- Both original and tailored scores are displayed side by side (Fit + ATS)
- Improvement of **≥ 1.5 points** on either score is considered meaningful (shown in green)
- If improvement is below threshold, a warning is shown but the PDF is still available

---

## Resume Structure (docx paragraph indices)
The master resume has a specific structure that `resume_parser.py` targets by index:

| Index | Content |
|-------|---------|
| 0 | Name |
| 1 | Tagline |
| 3 | Contact info |
| 4 | "PROFESSIONAL SUMMARY" heading |
| 5 | Professional Summary paragraph ← **editable** |
| 6 | "CORE COMPETENCIES & TOOLS" heading |
| 7 | "PROFESSIONAL EXPERIENCE" heading |
| 8 | Most recent job title line |
| 9–17 | Bullet points for most recent job ← **editable** |
| 18+ | Earlier jobs, Prior Experience, Education, References |

Core Competencies are stored in **Table 0** (4 rows × 2 cols: heading | skills).
Prior experience is in **Table 1**, Education/Certs in **Table 2**.

---

## Editable Sections
Only these three areas are modified in the tailored resume. Everything else (formatting, earlier jobs, education, certifications, references, contact info) is left exactly as-is.

1. Professional Summary (paragraph index 5)
2. Core Competencies table (table 0, all 4 rows)
3. Most recent job bullets (paragraph indices 9–17, extras are deleted not blanked)

---

## Claude Prompting Rules
The following constraints are enforced in all prompts:

**No embellishment** — Claude may only use skills and experience explicitly present in the resume. Nothing is invented or added.

**Banned phrases and punctuation** (to avoid AI-sounding output):
- Em dashes (— or --)
- "at the intersection of", "leverages", "passionate about", "driven by"
- "dynamic", "results-driven", "detail-oriented", "strategic thinker"
- "synergy", "move the needle", "deep dive", "bandwidth", "value-add"
- "best-in-class", "robust", "cutting-edge", "game-changer", "transformative"
- "seamlessly", "holistic", "spearheaded", "proven track record"
- "uniquely positioned", "with a passion for"

**Professional Summary rules:**
- Complete rewrite from scratch — never append to existing text
- 3-4 sentences, third-person implied (no "I")
- Must address concerns flagged by the fit/ATS scorer
- No fluff, no generic buzzwords

---

## Known Issues / Future Work
- Only the most recent job (Corporate Merchandising Manager) has editable bullets. Earlier roles are not modified.
- The app runs locally only (no auth, no deployment). Intended for personal use.
- PDF conversion requires Microsoft Word to be installed and not open/frozen.
- `pythoncom.CoInitialize()` is called before each PDF conversion to handle Flask's threading model on Windows.

---

## Running the App
```bash
cd C:\Automations\ResumeBuilder
python app.py
```
Open browser to: `http://localhost:5000`

API key is stored in `.env`:
```
ANTHROPIC_API_KEY=sk-ant-...
```
