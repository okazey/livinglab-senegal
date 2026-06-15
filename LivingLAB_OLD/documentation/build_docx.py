"""
Référentiel National des Living Labs au Sénégal
Markdown → PNG (Mermaid) + DOCX

Usage : python build_docx.py
"""
import re, os, subprocess, base64, sys
from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ── Chemins ────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
INPUT_MD   = BASE_DIR / "Référentiel National des Living Labs au Sénégal.md"
OUTPUT_DIR = BASE_DIR / "mermaid_images"
OUTPUT_DOCX= BASE_DIR / "Référentiel National des Living Labs au Sénégal.docx"
MMD_CONFIG = BASE_DIR / "mermaid-config.json"

OUTPUT_DIR.mkdir(exist_ok=True)

# ── Labels des diagrammes (pour les noms de fichiers) ─────────────────────────
DIAGRAM_LABELS = [
    "fig1_ecosysteme_acteurs",
    "fig2_gouvernance",
    "fig3_cycle_methodologique",
    "fig4b_reseau_national",
    "fig5_kpi_status",
]

# ── Palette ────────────────────────────────────────────────────────────────────
COLOR_TITLE   = RGBColor(0x1A, 0x53, 0x76)
COLOR_H2      = RGBColor(0x1A, 0x53, 0x76)
COLOR_H3      = RGBColor(0x2E, 0x86, 0xAB)
COLOR_H4      = RGBColor(0x5B, 0x8C, 0x5A)


# ══════════════════════════════════════════════════════════════════════════════
# ÉTAPE 1 — Extraction et rendu des diagrammes Mermaid
# ══════════════════════════════════════════════════════════════════════════════

def extract_mermaid_blocks(md_path: Path) -> list[str]:
    blocks = []
    current = []
    inside = False
    for line in md_path.read_text(encoding='utf-8').splitlines():
        if line.strip().startswith('```mermaid'):
            inside = True
            current = []
        elif inside and line.strip() == '```':
            inside = False
            blocks.append('\n'.join(current))
        elif inside:
            current.append(line)
    return blocks


def render_mermaid_blocks(blocks: list[str]) -> list[Path]:
    """Render each Mermaid block to PNG via mmdc. Returns list of PNG paths."""
    png_paths = []

    for idx, code in enumerate(blocks):
        label = DIAGRAM_LABELS[idx] if idx < len(DIAGRAM_LABELS) else f"diagram_{idx+1}"
        mmd_file = OUTPUT_DIR / f"{label}.mmd"
        png_file = OUTPUT_DIR / f"{label}.png"

        # Remplace tout "\" utilisé comme séparateur de ligne dans les labels Mermaid
        # couvre "\ " (backslash espace) et "\" directement suivi d'un caractère
        clean_code = re.sub(r'\\(?= )', '<br/>', code)      # "\ " → "<br/>"
        clean_code = re.sub(r'\\(?=[^\s"\'\\])', '<br/>', clean_code)  # "\X" → "<br/>X"
        mmd_file.write_text(clean_code, encoding='utf-8')

        mmdc_exe = os.environ.get("APPDATA", "") + r"\npm\mmdc.cmd"
        # Dimensions adaptées par type de diagramme
        # LR flowcharts (fig3, fig4b) sont très larges ; TD flowcharts sont plus hauts
        is_lr = "flowchart LR" in code or "graph LR" in code
        is_td_tall = "subgraph" in code and ("flowchart TD" in code or "graph TD" in code)
        if is_lr:
            w, h = "2000", "600"
        elif is_td_tall:
            w, h = "1200", "1400"
        else:
            w, h = "1400", "1000"

        cmd = [
            mmdc_exe,
            "-i", str(mmd_file),
            "-o", str(png_file),
            "-c", str(MMD_CONFIG),
            "--width",  w,
            "--height", h,
            "--backgroundColor", "white",
        ]

        print(f"  Rendu {label}.png ...", end=" ", flush=True)
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"ERREUR\n{result.stderr[:300]}")
        else:
            print("OK")

        png_paths.append(png_file if png_file.exists() else None)

    return png_paths


# ══════════════════════════════════════════════════════════════════════════════
# ÉTAPE 2 — Construction du DOCX
# ══════════════════════════════════════════════════════════════════════════════

def set_cell_bg(cell, hex_color: str):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)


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


def apply_inline_fmt(para, text: str):
    pattern = re.compile(r'(\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`)')
    last = 0
    for m in pattern.finditer(text):
        if m.start() > last:
            para.add_run(text[last:m.start()])
        if m.group(2):
            para.add_run(m.group(2)).bold = True
        elif m.group(3):
            r = para.add_run(m.group(3)); r.italic = True
        elif m.group(4):
            r = para.add_run(m.group(4))
            r.font.name = 'Courier New'; r.font.size = Pt(9)
        last = m.end()
    if last < len(text):
        para.add_run(text[last:])


def parse_table(doc, lines):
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
            apply_inline_fmt(para, cell_text)
            if r_idx == 0:
                set_cell_bg(cell, '1A5376')
                for run in para.runs:
                    run.bold = True
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif r_idx % 2 == 0:
                set_cell_bg(cell, 'EAF2F8')


def insert_diagram(doc, png_path: Path | None, caption: str, diagram_idx: int):
    """Insert PNG image centered with a styled caption."""
    para_img = doc.add_paragraph()
    para_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para_img.paragraph_format.space_before = Pt(6)
    para_img.paragraph_format.space_after  = Pt(2)

    if png_path and png_path.exists():
        run = para_img.add_run()
        run.add_picture(str(png_path), width=Inches(6.0))
    else:
        para_img.add_run(f"[Diagramme {diagram_idx+1} — image non disponible]").italic = True

    # Caption
    para_cap = doc.add_paragraph()
    para_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para_cap.paragraph_format.space_before = Pt(2)
    para_cap.paragraph_format.space_after  = Pt(10)
    run_cap = para_cap.add_run(caption)
    run_cap.italic = True
    run_cap.font.size = Pt(9)
    run_cap.font.color.rgb = RGBColor(0x44, 0x44, 0x44)


def style_doc(doc):
    doc.styles['Normal'].font.name = 'Calibri'
    doc.styles['Normal'].font.size = Pt(11)
    for name, size, color in [
        ('Heading 1', 20, COLOR_H2),
        ('Heading 2', 15, COLOR_H3),
        ('Heading 3', 12, COLOR_H4),
        ('Heading 4', 11, COLOR_H4),
    ]:
        h = doc.styles[name]
        h.font.name = 'Calibri'
        h.font.size = Pt(size)
        h.font.color.rgb = color
        h.font.bold = True


FIGURE_CAPTIONS = {
    0: "Figure 1 — Écosystème des acteurs d'un Living Lab sénégalais",
    1: "Figure 2 — Organigramme de gouvernance du réseau national des Living Labs",
    2: "Figure 3 — Cycle méthodologique itératif des Living Labs sénégalais",
    3: "Figure 4b — Relations entre les sites du réseau national",
    4: "Figure 5 — Statut du cycle d'expérimentation (tableau de bord KPI)",
}


def convert(md_path: Path, png_paths: list, docx_path: Path):
    lines = md_path.read_text(encoding='utf-8').splitlines()

    doc = Document()
    style_doc(doc)
    for section in doc.sections:
        section.top_margin    = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin   = Cm(3)
        section.right_margin  = Cm(2.5)

    in_code  = False
    in_table = False
    table_lines = []
    is_mermaid   = False
    diagram_idx  = 0
    i = 0

    # Track whether the next caption-line belongs to a mermaid diagram
    pending_mermaid_caption = False

    while i < len(lines):
        raw     = lines[i]
        stripped = raw.strip()

        # ── Code / Mermaid blocks ────────────────────────────────────────────
        if stripped.startswith('```'):
            if not in_code:
                in_code    = True
                is_mermaid = 'mermaid' in stripped
            else:
                if is_mermaid:
                    # Insert the rendered PNG
                    caption = FIGURE_CAPTIONS.get(diagram_idx, f"Figure {diagram_idx+1}")
                    png = png_paths[diagram_idx] if diagram_idx < len(png_paths) else None
                    insert_diagram(doc, png, caption, diagram_idx)
                    diagram_idx += 1
                    pending_mermaid_caption = True
                in_code    = False
                is_mermaid = False
            i += 1
            continue

        if in_code:
            i += 1
            continue

        # ── Skip the italic caption line that immediately follows a Mermaid image
        #    (we already injected it inside insert_diagram)
        if pending_mermaid_caption:
            pending_mermaid_caption = False
            if re.match(r'^\*Figure\s', stripped) or re.match(r'^\*Figure\s', stripped.lstrip('*')):
                i += 1
                continue

        # ── Tables ──────────────────────────────────────────────────────────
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
            if level == 1 and para.runs:
                para.runs[0].font.color.rgb = COLOR_TITLE
                para.runs[0].font.size = Pt(20)
            i += 1
            continue

        # ── Blockquote ───────────────────────────────────────────────────────
        bq_match = re.match(r'^>\s*(.*)', stripped)
        if bq_match:
            para = doc.add_paragraph(style='Normal')
            para.paragraph_format.left_indent  = Inches(0.4)
            para.paragraph_format.space_before = Pt(3)
            para.paragraph_format.space_after  = Pt(3)
            apply_inline_fmt(para, bq_match.group(1))
            for run in para.runs:
                run.italic = True
                run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
            i += 1
            continue

        # ── Bullet list ──────────────────────────────────────────────────────
        if re.match(r'^[-*]\s+', stripped):
            para = doc.add_paragraph(style='List Bullet')
            apply_inline_fmt(para, re.sub(r'^[-*]\s+', '', stripped))
            i += 1
            continue

        # ── Numbered list ────────────────────────────────────────────────────
        ol_match = re.match(r'^\d+\.\s+(.*)', stripped)
        if ol_match:
            para = doc.add_paragraph(style='List Number')
            apply_inline_fmt(para, ol_match.group(1))
            i += 1
            continue

        # ── Italic caption (non-mermaid, e.g. plain text figure captions) ────
        if re.match(r'^\*Figure\s', stripped):
            para = doc.add_paragraph(style='Normal')
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = para.add_run(stripped.strip('*'))
            run.italic = True; run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            i += 1
            continue

        # ── Empty line ───────────────────────────────────────────────────────
        if not stripped:
            i += 1
            continue

        # ── Normal paragraph ─────────────────────────────────────────────────
        clean = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', stripped)
        para  = doc.add_paragraph(style='Normal')
        apply_inline_fmt(para, clean)
        i += 1

    if in_table and table_lines:
        parse_table(doc, table_lines)

    doc.save(str(docx_path))
    print(f"DOCX enregistre : {docx_path.name}")


# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    print("=== Extraction des diagrammes Mermaid ===")
    blocks = extract_mermaid_blocks(INPUT_MD)
    print(f"  {len(blocks)} diagramme(s) trouvé(s)")

    print("\n=== Rendu PNG ===")
    png_paths = render_mermaid_blocks(blocks)

    print("\n=== Construction du DOCX ===")
    convert(INPUT_MD, png_paths, OUTPUT_DOCX)

    print("\nTermine.")
