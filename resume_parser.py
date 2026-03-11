"""
Reads and writes the master resume docx, preserving all formatting.
"""
from docx import Document
from docx.oxml.ns import qn
import copy


MASTER_PATH = "Ryan Pratt Resume 2026 (Master).docx"

# Paragraph indices from the master document (0-based)
ABOUT_ME_IDX = 5          # Professional Summary paragraph
MOST_RECENT_JOB_TITLE_IDX = 8   # "Corporate Merchandising Manager | Gold Flora..."
BULLET_START_IDX = 9      # First bullet point of most recent job
BULLET_END_IDX = 17       # Last bullet point (inclusive)

# Competency table is doc.tables[0]
# Layout: row 0 = Operations header/cells, row 1 = Analytics & BI, etc.
# Each section occupies 2 columns: col 0 = heading, col 1 = skills


def load_resume():
    return Document(MASTER_PATH)


def extract_data(doc):
    """Extract editable sections as plain data."""
    data = {}

    # About Me / Professional Summary
    data["about_me"] = doc.paragraphs[ABOUT_ME_IDX].text

    # Core Competencies from table 0
    table = doc.tables[0]
    competencies = {}
    section_order = []
    for row in table.rows:
        heading = row.cells[0].text.strip()
        skills_raw = row.cells[1].text.strip()
        skills = [s.strip() for s in skills_raw.split(",") if s.strip()]
        competencies[heading] = skills
        section_order.append(heading)
    data["competencies"] = competencies
    data["section_order"] = section_order

    # Most recent job bullets
    bullets = []
    for idx in range(BULLET_START_IDX, BULLET_END_IDX + 1):
        bullets.append(doc.paragraphs[idx].text)
    data["bullets"] = bullets

    return data


def apply_changes(doc, tailored):
    """
    Apply Claude's tailored output back to a document copy.

    tailored dict keys:
        about_me        str
        section_order   list[str]  — ordered section names
        competencies    dict[str, list[str]]  — section -> skills list
        bullets         list[str]
    """
    # 1. Update About Me
    _set_paragraph_text(doc.paragraphs[ABOUT_ME_IDX], tailored["about_me"])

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

    # 3. Update bullet points for most recent job
    new_bullets = [b for b in tailored["bullets"] if b.strip()]
    total_slots = BULLET_END_IDX - BULLET_START_IDX + 1

    # Fill slots with new bullets, delete extras from the bottom up
    for i in range(total_slots):
        idx = BULLET_START_IDX + i
        para = doc.paragraphs[idx]
        if i < len(new_bullets):
            _set_paragraph_text(para, new_bullets[i])
        else:
            _delete_paragraph(para)

    return doc


def _set_paragraph_text(para, new_text):
    """Replace paragraph text while preserving the style of the first run."""
    if not para.runs:
        para.clear()
        para.add_run(new_text)
        return

    # Preserve first run's formatting, clear the rest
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
    para = cell.paragraphs[0]
    _set_paragraph_text(para, new_text)
