# Resume Tailor

A local web app that tailors your resume to a specific job description using Claude AI. Paste a job description, get a fit and ATS score, and generate a tailored PDF — without embellishing your experience.

## How It Works

1. **Paste a job description** and click *Check Fit Score*
2. Receive a **Fit Score** (overall match) and **ATS Score** (keyword match), each with a brief explanation
3. If your fit score is **6.5 or higher**, click *Tailor & Generate PDF*
4. The app rewrites your resume to better match the role and scores the result
5. A before/after score comparison shows whether the tailoring made a meaningful improvement
6. Download the tailored PDF

### What Gets Tailored
- **Professional Summary** — fully rewritten to address the specific role and any concerns flagged by the scorer
- **Core Competencies** — four sections reordered by relevance; skills within each section reordered and trimmed
- **Most Recent Job Bullets** — most relevant bullets kept and rephrased; irrelevant ones removed

The master resume is never modified. All changes go to a copy.

## Setup

### Prerequisites
- Python 3.10+
- Microsoft Word (required for PDF conversion on Windows)
- An [Anthropic API key](https://console.anthropic.com)

### Install
```bash
git clone https://github.com/HPac1337/resumebuilder.git
cd resumebuilder
pip install flask python-docx anthropic python-dotenv docx2pdf
```

### Configure
Create a `.env` file in the project root:
```
ANTHROPIC_API_KEY=sk-ant-...
```

Add your master resume `.docx` to the project root. Then update the filename and paragraph indices in `resume_parser.py` to match your document's structure.

### Run
```bash
python app.py
```

Open your browser to `http://localhost:5000`

## Notes

- Tailoring uses **Claude Opus 4.6**. Each full run (score + tailor + re-score) costs roughly $0.10–0.20.
- The app enforces strict no-embellishment rules — Claude can only rephrase and reorder content that already exists in your resume.
- PDF conversion requires Microsoft Word to be installed and not frozen/open with a blocking dialog.

## Project Structure
```
├── app.py              # Flask routes
├── resume_parser.py    # Reads and writes the .docx
├── tailor.py           # Claude API calls and prompts
├── templates/
│   └── index.html      # Web UI
├── output/             # Generated resumes (gitignored)
└── PROJECT_SCOPE.md    # Full technical reference
```
