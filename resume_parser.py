"""
Reads and writes the resume docx using landmark detection.
Works with any resume that follows the expected section structure —
no hardcoded paragraph indices.

Expected structure:
  - A paragraph with text "PROFESSIONAL SUMMARY" followed by the summary paragraph
  - A table (first table in the doc) containing Core Competencies
    Each row: col 0 = section heading, col 1 = comma-separated skills
  - A paragraph with text "PROFESSIONAL EXPERIENCE" followed by the first job title line
    Job title lines are identified by containing " | " and a tab character
    Bullet points are all paragraphs between the first and second job title lines
"""
from docx import Document


MASTER_PATH = "Ryan Pratt Resume 2026 (Master).docx"


def load_resume():
    return Document(MASTER_PATH)


# ---------------------------------------------------------------------------
# Landmark detection helpers
# ---------------------------------------------------------------------------

def _is_job_title_line(text):
    """Job title lines contain ' | ' and a tab (e.g. 'Title  |  Company\t2020-2022')."""
    return " | " in text and "\t" in text


def _find_summary_para(paragraphs):
    """Return the paragraph immediately after the PROFESSIONAL SUMMARY heading."""
    for i, para in enumerate(paragraphs):
        if para.text.strip().upper() == "PROFESSIONAL SUMMARY":
            # Find the next non-empty paragraph
            for j in range(i + 1, len(paragraphs)):
                if paragraphs[j].text.strip():
                    return j
    raise ValueError("Could not find PROFESSIONAL SUMMARY section in document.")


def _find_bullet_paragraphs(paragraphs):
    """
    Return (start_idx, end_idx) of bullet paragraphs for the most recent job.
    Bullets are the paragraphs between the first and second job title lines
    after the PROFESSIONAL EXPERIENCE heading.
    """
    in_experience = False
    first_job_idx = None
    bullet_start = None
    bullet_end = None

    for i, para in enumerate(paragraphs):
        text = para.text.strip()

        if text.upper() == "PROFESSIONAL EXPERIENCE":
            in_experience = True
            continue

        if not in_experience:
            continue

        if _is_job_title_line(text):
            if first_job_idx is None:
                # This is the most recent job title
                first_job_idx = i
                bullet_start = i + 1
            else:
                # This is the second job title — bullets end here
                bullet_end = i - 1
                break

    if bullet_start is None:
        raise ValueError("Could not find most recent job bullets in document.")

    # If there's no second job title found, bullets run to end of section
    if bullet_end is None:
        bullet_end = bullet_start
        for i in range(bullet_start, len(paragraphs)):
            if paragraphs[i].text.strip():
                bullet_end = i

    return bullet_start, bullet_end


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_data(doc):
    """Extract editable sections as plain data."""
    data = {}
    paragraphs = doc.paragraphs

    # Professional Summary
    summary_idx = _find_summary_para(paragraphs)
    data["about_me"] = paragraphs[summary_idx].text

    # Core Competencies from first table
    table = doc.tables[0]
    competencies = {}
    section_order = []
    for row in table.rows:
        heading = row.cells[0].text.strip()
        skills_raw = row.cells[1].text.strip()
        skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
        if heading:
            competencies[heading] = skills
            section_order.append(heading)
    data["competencies"] = competencies
    data["section_order"] = section_order

    # Most recent job bullets
    bullet_start, bullet_end = _find_bullet_paragraphs(paragraphs)
    bullets = []
    for idx in range(bullet_start, bullet_end + 1):
        text = paragraphs[idx].text.strip()
        if text:
            bullets.append(text)
    data["bullets"] = bullets

    return data


def apply_changes(doc, tailored):
    """
    Apply Claude's tailored output back to a document copy.

    tailored dict keys:
        about_me        str
        section_order   list[str]
        competencies    dict[str, list[str]]
        bullets         list[str]
    """
    paragraphs = doc.paragraphs

    # 1. Update Professional Summary
    summary_idx = _find_summary_para(paragraphs)
    _set_paragraph_text(paragraphs[summary_idx], tailored["about_me"])

    # 2. Reorder + update competencies table
    table = doc.tables[0]
    ordered_sections = tailored["section_order"]
    comp_map = tailored["competencies"]
    for row_idx, row in enumerate(table.rows):
        if row_idx >= len(ordered_sections):
            break
        section_name = ordered_sections[row_idx]
        skills = comp_map.get(section_name, [])
        _set_cell_text(row.cells[0], section_name)
        _set_cell_text(row.cells[1], ", ".join(skills))

    # 3. Update bullet points — re-detect after summary change (indices may shift)
    paragraphs = doc.paragraphs
    bullet_start, bullet_end = _find_bullet_paragraphs(paragraphs)
    new_bullets = [b for b in tailored["bullets"] if b.strip()]
    total_slots = bullet_end - bullet_start + 1

    for i in range(total_slots):
        idx = bullet_start + i
        para = doc.paragraphs[idx]
        if i < len(new_bullets):
            _set_paragraph_text(para, new_bullets[i])
        else:
            _delete_paragraph(para)

    return doc


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _set_paragraph_text(para, new_text):
    """Replace paragraph text while preserving the formatting of the first run."""
    if not para.runs:
        para.clear()
        para.add_run(new_text)
        return
    first_run = para.runs[0]
    first_run.text = new_text
    for run in para.runs[1:]:
        run.text = ""


def _delete_paragraph(para):
    """Remove a paragraph element from the document entirely."""
    p = para._element
    p.getparent().remove(p)


def _set_cell_text(cell, new_text):
    """Replace all text in a table cell's first paragraph."""
    _set_paragraph_text(cell.paragraphs[0], new_text)
