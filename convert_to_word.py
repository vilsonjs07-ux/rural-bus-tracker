import os
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def create_word_document(md_path, docx_path):
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = Document()

    # Set page margins (1 inch = 1440 dxa)
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Set default style font
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(4)

    in_code_block = False
    code_lines = []
    in_table = False
    table_rows = []

    def flush_code_block():
        nonlocal code_lines, in_code_block
        if not code_lines:
            in_code_block = False
            return
        code_text = "".join(code_lines)
        # Create a single-cell callout table for code
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        set_cell_background(cell, "F4F6F8")
        set_cell_margins(cell, 120, 120, 180, 180)
        
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.05
        
        run = p.add_run(code_text.rstrip())
        run.font.name = 'Consolas'
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x1B, 0x36, 0x5D)
        
        doc.add_paragraph().paragraph_format.space_after = Pt(4)
        code_lines = []
        in_code_block = False

    def flush_table():
        nonlocal table_rows, in_table
        if not table_rows:
            in_table = False
            return
        
        # Parse table cells
        parsed_rows = []
        for r in table_rows:
            # strip leading/trailing pipe and split
            raw = r.strip()
            if raw.startswith('|'):
                raw = raw[1:]
            if raw.endswith('|'):
                raw = raw[:-1]
            cells = [c.strip() for c in raw.split('|')]
            parsed_rows.append(cells)

        if len(parsed_rows) >= 2 and re.match(r'^[\s\-\:\:]+$', "".join(parsed_rows[1])):
            # Remove markdown divider row
            header = parsed_rows[0]
            data_rows = parsed_rows[2:]
        else:
            header = parsed_rows[0]
            data_rows = parsed_rows[1:]

        num_cols = max(len(r) for r in ([header] + data_rows)) if ([header] + data_rows) else 1
        
        table = doc.add_table(rows=len(data_rows) + 1, cols=num_cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        
        # Header formatting
        for col_idx, text in enumerate(header):
            cell = table.cell(0, col_idx)
            set_cell_background(cell, "1B6F5C") # Primary teal
            set_cell_margins(cell, 120, 120, 140, 140)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(clean_inline_markdown(text))
            run.bold = True
            run.font.name = 'Calibri'
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        # Data rows formatting
        for row_idx, r in enumerate(data_rows):
            bg_color = "F7F9FA" if row_idx % 2 == 1 else "FFFFFF"
            for col_idx in range(num_cols):
                text = r[col_idx] if col_idx < len(r) else ""
                cell = table.cell(row_idx + 1, col_idx)
                set_cell_background(cell, bg_color)
                set_cell_margins(cell, 100, 100, 140, 140)
                p = cell.paragraphs[0]
                run = p.add_run(clean_inline_markdown(text))
                run.font.name = 'Calibri'
                run.font.size = Pt(9.5)
                run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

        doc.add_paragraph().paragraph_format.space_after = Pt(6)
        table_rows = []
        in_table = False

    def clean_inline_markdown(text):
        # Remove bold/italic markers for plain run insertion or handle basic cleanup
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
        text = re.sub(r'\*(.*?)\*', r'\1', text)
        text = re.sub(r'`(.*?)`', r'\1', text)
        return text

    def add_styled_paragraph(text, style_name='Normal', space_before=Pt(0), space_after=Pt(4), bold=False, italic=False, color=None, font_size=None):
        p = doc.add_paragraph(style=style_name)
        p.paragraph_format.space_before = space_before
        p.paragraph_format.space_after = space_after
        p.paragraph_format.line_spacing = 1.15
        
        # Handle simple bold splitting
        tokens = re.split(r'(\*\*.*?\*\*|`.*?`|\$.*?\$)', text)
        for tok in tokens:
            if not tok:
                continue
            if tok.startswith('**') and tok.endswith('**'):
                r = p.add_run(tok[2:-2])
                r.bold = True
            elif tok.startswith('`') and tok.endswith('`'):
                r = p.add_run(tok[1:-1])
                r.font.name = 'Consolas'
                r.font.size = Pt(10)
                r.font.color.rgb = RGBColor(0x8B, 0x1A, 0x1A)
            elif tok.startswith('$') and tok.endswith('$'):
                r = p.add_run(tok[1:-1])
                r.italic = True
                r.font.name = 'Cambria Math'
            else:
                r = p.add_run(tok)
                if bold:
                    r.bold = True
                if italic:
                    r.italic = True
            
            if font_size:
                r.font.size = font_size
            if color:
                r.font.color.rgb = color
        return p

    for line in lines:
        stripped = line.strip()

        # Handle Code blocks
        if stripped.startswith('```'):
            if in_code_block:
                flush_code_block()
            else:
                if in_table:
                    flush_table()
                in_code_block = True
                code_lines = []
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        # Handle Tables
        if stripped.startswith('|') and '|' in stripped[1:]:
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(stripped)
            continue
        elif in_table:
            flush_table()

        if not stripped:
            continue

        # Headings
        if line.startswith('# '):
            p = add_styled_paragraph(line[2:].strip(), space_before=Pt(16), space_after=Pt(6), bold=True, font_size=Pt(20), color=RGBColor(0x11, 0x4A, 0x3F))
        elif line.startswith('## '):
            p = add_styled_paragraph(line[3:].strip(), space_before=Pt(14), space_after=Pt(4), bold=True, font_size=Pt(15), color=RGBColor(0x1B, 0x6F, 0x5C))
        elif line.startswith('### '):
            p = add_styled_paragraph(line[4:].strip(), space_before=Pt(10), space_after=Pt(3), bold=True, font_size=Pt(12.5), color=RGBColor(0x2C, 0x3E, 0x50))
        elif line.startswith('#### '):
            p = add_styled_paragraph(line[5:].strip(), space_before=Pt(8), space_after=Pt(2), bold=True, font_size=Pt(11), color=RGBColor(0x33, 0x33, 0x33))
        elif re.match(r'^\d+\.\s', stripped):
            # Ordered list
            add_styled_paragraph(stripped, space_before=Pt(1), space_after=Pt(3))
        elif stripped.startswith('- ') or stripped.startswith('* '):
            # Bullet list
            p = add_styled_paragraph("•  " + stripped[2:], space_before=Pt(1), space_after=Pt(3))
        elif stripped.startswith('---'):
            # Divider
            continue
        else:
            add_styled_paragraph(stripped, space_before=Pt(2), space_after=Pt(4))

    # Flush any remaining
    if in_code_block:
        flush_code_block()
    if in_table:
        flush_table()

    doc.save(docx_path)
    print(f"Successfully created: {docx_path}")

if __name__ == '__main__':
    md_file = r'd:\Real time bus tracking\Rural_Bus_Tracker_Technical_Documentation.md'
    docx_file = r'd:\Real time bus tracking\Rural_Bus_Tracker_Technical_Documentation.docx'
    create_word_document(md_file, docx_file)
