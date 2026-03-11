"""
Sends resume data + job description to Claude and returns structured tailoring instructions.
"""
import json
import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

SYSTEM_PROMPT = """You are a professional resume writer. Your job is to tailor a resume to a specific job description.

STRICT RULES:
- Do NOT invent, fabricate, or embellish any skills, experience, accomplishments, or credentials.
- Only use skills and experience that are explicitly present in the provided resume data.
- You may rephrase, reorder, add emphasis, or remove items — but never add something that isn't already there.
- Bullet points must remain grounded in the original accomplishments — rephrase for relevance but do not change facts.

PROFESSIONAL SUMMARY RULES (most important):
- You MUST completely rewrite the Professional Summary from scratch. Do NOT keep the original text or append to it.
- Write it as a cohesive, natural paragraph that sounds like a human wrote it — not AI-generated filler.
- Draw only from the candidate's actual experience, skills, and accomplishments present in the resume.
- Lead with what is most relevant to this specific job. Emphasize the experience, skills, and results the employer is looking for.
- Keep it to 3-4 sentences. Every sentence must earn its place — no fluff, no generic buzzwords.
- Do not start with "I". Write in third person implied (no subject pronoun).

BANNED WORDS, PHRASES, AND PUNCTUATION — never use any of the following:
- Em dashes (— or --)
- "at the intersection of"
- "It's not about X, it's about Y"
- "leverages" / "leverage"
- "passionate about"
- "driven by"
- "in today's fast-paced"
- "dynamic"
- "results-driven"
- "detail-oriented"
- "strategic thinker"
- "thought leader"
- "synergy" / "synergize"
- "move the needle"
- "deep dive"
- "circle back"
- "bandwidth"
- "value-add"
- "best-in-class"
- "robust"
- "cutting-edge"
- "game-changer" / "game-changing"
- "transformative"
- "seamlessly"
- "holistic"
- "spearheaded"
- "proven track record"
- "with a passion for"
- "uniquely positioned"

You must respond with ONLY valid JSON — no markdown, no explanation, no code fences."""

USER_PROMPT_TEMPLATE = """Here is the candidate's current resume data:

=== ABOUT ME ===
{about_me}

=== CORE COMPETENCIES ===
Current section order: {section_order}
{competencies_block}

=== MOST RECENT JOB BULLETS ===
{bullets_block}

=== JOB DESCRIPTION ===
{job_description}

=== SCORING FEEDBACK (use this to guide your tailoring) ===
A resume screener already evaluated this resume against the job description and identified the following concerns and strengths:

Fit assessment: {fit_summary}
ATS assessment: {ats_summary}

Use this feedback directly when tailoring. Specifically:
- If the screener flagged something as a potential negative (e.g. industry mismatch, over-seniority, irrelevant domain), do NOT lead with it or emphasize it. Reframe or omit where possible without being dishonest.
- If the screener identified missing keywords, work them in naturally where they genuinely apply to the candidate's experience.
- If the screener noted strengths, make sure those remain prominent.

---

Based on the job description and scoring feedback above, return a JSON object with exactly these keys:

{{
  "about_me": "<tailored About Me paragraph>",
  "section_order": ["<section1>", "<section2>", "<section3>", "<section4>"],
  "competencies": {{
    "<section1>": ["<skill1>", "<skill2>", ...],
    "<section2>": [...],
    "<section3>": [...],
    "<section4>": [...]
  }},
  "bullets": ["<bullet1>", "<bullet2>", ...]
}}

Rules for each field:
- about_me: Completely rewrite from scratch — do NOT preserve or append to the original text. Write a tight 3-4 sentence paragraph tailored to this specific job. No fluff, no generic phrases, no AI-sounding language. Only draw from the candidate's actual experience in the resume. Actively address the concerns flagged in the scoring feedback.
- section_order: All 4 sections must be present, ordered from most to least relevant to the job.
- competencies: For each section, keep all original skills but reorder them (most relevant first). You may remove skills that are irrelevant, but do not add new ones.
- bullets: Keep the most relevant bullets (minimum 5, maximum 9). Rephrase for relevance but do not change facts or invent accomplishments. Prioritize bullets that address the strengths noted in the scoring feedback."""


SCORE_SYSTEM_PROMPT = """You are an expert resume screener with deep knowledge of ATS (Applicant Tracking Systems). Evaluate a resume against a job description on two dimensions.

Be objective and strict on both scores.

You must respond with ONLY valid JSON — no markdown, no explanation, no code fences."""

SCORE_PROMPT_TEMPLATE = """Score this resume against the job description on two dimensions.

=== RESUME ===
About Me: {about_me}

Core Competencies:
{competencies_block}

Most Recent Role Bullets:
{bullets_block}

=== JOB DESCRIPTION ===
{job_description}

---

Return a JSON object with exactly these keys:
{{
  "fit_score": <number from 1.0 to 10.0, one decimal place>,
  "fit_summary": "<2-3 sentence explanation — what aligns well and what gaps exist>",
  "ats_score": <number from 1.0 to 10.0, one decimal place>,
  "ats_summary": "<2-3 sentence explanation of ATS keyword match, missing terms, and formatting concerns>"
}}

Scoring criteria:

fit_score — overall human assessment:
- Relevant experience and tenure
- Matching skills and tools
- Industry/domain alignment
- Seniority fit

ats_score — keyword and parse-ability assessment:
- How many required and preferred keywords from the JD appear verbatim or near-verbatim in the resume
- Whether critical job title keywords appear
- Whether required tools, technologies, or certifications are explicitly named
- Penalize heavily for important JD keywords that are completely absent
- Do not penalize for formatting (tables, columns) as this is a pre-parsed text representation"""


def score_fit(resume_data, job_description):
    comp_block = build_competencies_block(
        resume_data["competencies"], resume_data["section_order"]
    )
    bullets_block = "\n".join(f"- {b}" for b in resume_data["bullets"])

    user_prompt = SCORE_PROMPT_TEMPLATE.format(
        about_me=resume_data["about_me"],
        competencies_block=comp_block,
        bullets_block=bullets_block,
        job_description=job_description,
    )

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=768,
        system=SCORE_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]

    return json.loads(raw)


def build_competencies_block(competencies, section_order):
    lines = []
    for section in section_order:
        skills = competencies.get(section, [])
        lines.append(f"{section}: {', '.join(skills)}")
    return "\n".join(lines)


def tailor_resume(resume_data, job_description, fit_summary="", ats_summary=""):
    comp_block = build_competencies_block(
        resume_data["competencies"], resume_data["section_order"]
    )
    bullets_block = "\n".join(f"- {b}" for b in resume_data["bullets"])

    user_prompt = USER_PROMPT_TEMPLATE.format(
        about_me=resume_data["about_me"],
        section_order=", ".join(resume_data["section_order"]),
        competencies_block=comp_block,
        bullets_block=bullets_block,
        job_description=job_description,
        fit_summary=fit_summary or "No fit feedback provided.",
        ats_summary=ats_summary or "No ATS feedback provided.",
    )

    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw = message.content[0].text.strip()

    # Strip markdown code fences if Claude returns them anyway
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1]
        raw = raw.rsplit("```", 1)[0]

    return json.loads(raw)
