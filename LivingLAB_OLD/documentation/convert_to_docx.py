"""
Convert Référentiel National des Living Labs au Sénégal (Markdown → DOCX)
"""
import re
from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

INPUT_MD = "Référentiel National des Living Labs au Sénégal.md"
OUTPUT_DOCX = "Référentiel National des Living Labs au Sénégal.docx"

# ── Palette FDSUT ──────────────────────────────────────────────────────────────
COLOR_TITLE   = RGBColor(0x1A, 0x53, 0x76)   # bleu FDSUT foncé
COLOR_H2      = RGBColor(0x1A, 0x53, 0x76)
COLOR_H3      = RGBColor(0x2E, 0x86, 0xAB)   # bleu moyen
COLOR_H4      = RGBColor(0x5B, 0x8C, 0x5A)   # vert
COLOR_TABLE_H = RGBColor(0x1A, 0x53, 0x76)
COLOR_TABLE_S = RGBColor(0xEA, 0xF2, 0xF8)   # bleu très clair (lignes paires)


def set_cell_bg(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)


def set_cell_bold(cell, bold=True):
    for para in cell.paragraphs:
        for run in para.runs:
            run.bold = bold


def add_horizontal_rule(doc):
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '1A5376')
    pBdr.append(bottom)
    pPr.append(pBdr)


def apply_inline_formatting(para, text: str):
    """Handle **bold**, *italic*, and `code` within a paragraph."""
    pattern = re.compile(r'(\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`)')
    last = 0
    for m in pattern.finditer(text):
        if m.start() > last:
            para.add_run(text[last:m.start()])
        if m.group(2):
            run = para.add_run(m.group(2))
            run.bold = True
        elif m.group(3):
            run = para.add_run(m.group(3))
            run.italic = True
        elif m.group(4):
            run = para.add_run(m.group(4))
            run.font.name = 'Courier New'
            run.font.size = Pt(9)
        last = m.end()
    if last < len(text):
        para.add_run(text[last:])


def style_doc(doc: Document):
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)

    for lvl, name, size, color, bold in [
        (1, 'Heading 1', 20, COLOR_H2,  True),
        (2, 'Heading 2', 15, COLOR_H3,  True),
        (3, 'Heading 3', 12, COLOR_H4,  True),
        (4, 'Heading 4', 11, COLOR_H4,  True),
    ]:
        h = doc.styles[name]
        h.font.name = 'Calibri'
        h.font.size = Pt(size)
        h.font.color.rgb = color
        h.font.bold = bold


def parse_table(doc: Document, lines: list):
    rows = []
    for line in lines:
        if re.match(r'^\|[-| :]+\|', line):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        rows.append(cells)
    if not rows:
        return

    cols = len(rows[0])
    table = doc.add_table(rows=len(rows), cols=cols)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.LEFT

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx]
        for c_idx, cell_text in enumerate(row_data):
            cell = row.cells[c_idx]
            para = cell.paragraphs[0]
            apply_inline_formatting(para, cell_text)
            para.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if r_idx == 0:
                set_cell_bg(cell, '1A5376')
                for run in para.runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 0:
                set_cell_bg(cell, 'EAF2F8')


def convert(md_path: str, docx_path: str):
    with open(md_path, encoding='utf-8') as f:
        lines = f.readlines()

    doc = Document()
    style_doc(doc)

    # Page margins
    for section in doc.sections:
        section.top_margin    = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin   = Cm(3)
        section.right_margin  = Cm(2.5)

    in_code_block = False
    in_table = False
    table_lines = []
    skip_mermaid = False
    i = 0

    while i < len(lines):
        raw = lines[i].rstrip('\n')
        stripped = raw.strip()

        # ── Mermaid / code blocks ────────────────────────────────────────────
        if stripped.startswith('```'):
            if not in_code_block:
                in_code_block = True
                skip_mermaid = 'mermaid' in stripped
                if not skip_mermaid:
                    doc.add_paragraph('[bloc de code]').style = doc.styles['Normal']
            else:
                in_code_block = False
                skip_mermaid = False
            i += 1
            continue

        if in_code_block:
            i += 1
            continue

        # ── Table detection ──────────────────────────────────────────────────
        if stripped.startswith('|'):
            if not in_table:
                in_table = True
                table_lines = []
            table_lines.append(stripped)
            i += 1
            continue
        else:
            if in_table:
                parse_table(doc, table_lines)
                in_table = False
                table_lines = []

        # ── Horizontal rule ──────────────────────────────────────────────────
        if stripped in ('---', '***', '___'):
            add_horizontal_rule(doc)
            i += 1
            continue

        # ── Headings ─────────────────────────────────────────────────────────
        h_match = re.match(r'^(#{1,4})\s+(.*)', stripped)
        if h_match:
            level = len(h_match.group(1))
            text  = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', h_match.group(2))
            text  = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
            para  = doc.add_heading(text, level=level)
            if level == 1:
                para.runs[0].font.color.rgb = COLOR_TITLE
                para.runs[0].font.size = Pt(20)
            i += 1
            continue

        # ── Blockquote ───────────────────────────────────────────────────────
        bq_match = re.match(r'^>\s*(.*)', stripped)
        if bq_match:
            para = doc.add_paragraph(style='Normal')
            para.paragraph_format.left_indent = Inches(0.4)
            para.paragraph_format.space_before = Pt(4)
            para.paragraph_format.space_after  = Pt(4)
            apply_inline_formatting(para, bq_match.group(1))
            for run in para.runs:
                run.italic = True
                run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
            i += 1
            continue

        # ── Bullet lists ─────────────────────────────────────────────────────
        li_match = re.match(r'^[-*]\s+(.*)', stripped)
        if li_match:
            para = doc.add_paragraph(style='List Bullet')
            apply_inline_formatting(para, li_match.group(1))
            i += 1
            continue

        # ── Numbered lists ───────────────────────────────────────────────────
        ol_match = re.match(r'^\d+\.\s+(.*)', stripped)
        if ol_match:
            para = doc.add_paragraph(style='List Number')
            apply_inline_formatting(para, ol_match.group(1))
            i += 1
            continue

        # ── Bold metadata lines (top of doc) ────────────────────────────────
        meta_match = re.match(r'^\*\*(.+?)\*\*\s*[:\—–-]\s*(.*)', stripped)
        if meta_match:
            para = doc.add_paragraph(style='Normal')
            r1 = para.add_run(meta_match.group(1) + ' : ')
            r1.bold = True
            para.add_run(meta_match.group(2))
            i += 1
            continue

        # ── Italic caption lines ─────────────────────────────────────────────
        if re.match(r'^\*Figure\s', stripped) or re.match(r'^\*[A-Z]', stripped):
            para = doc.add_paragraph(style='Normal')
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = para.add_run(stripped.strip('*'))
            run.italic = True
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            i += 1
            continue

        # ── Empty lines ──────────────────────────────────────────────────────
        if not stripped:
            i += 1
            continue

        # ── Normal paragraph ─────────────────────────────────────────────────
        para = doc.add_paragraph(style='Normal')
        clean = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', stripped)
        apply_inline_formatting(para, clean)
        i += 1

    # Flush pending table
    if in_table and table_lines:
        parse_table(doc, table_lines)

    doc.save(docx_path)
    print(f"OK  Fichier cree : {docx_path}")


if __name__ == '__main__':
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    convert(INPUT_MD, OUTPUT_DOCX)
