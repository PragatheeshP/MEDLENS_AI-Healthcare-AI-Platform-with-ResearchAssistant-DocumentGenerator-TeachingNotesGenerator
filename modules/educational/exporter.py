"""
MEDLENS — Export Utilities
Generates downloadable PDF and PPTX from AI-generated content.
"""

import io, re
from fpdf import FPDF
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor


def _strip_md(text: str) -> str:
    """Remove markdown symbols for plain-text rendering."""
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*",    r"\1", text)
    return text.strip()


def safe_text(text: str) -> str:
    """Replace Unicode characters that break latin-1 / Helvetica."""
    replacements = {
        "\u2014": "-",    
        "\u2013": "-",    
        "\u2018": "'",    
        "\u2019": "'",    
        "\u201c": '"',   
        "\u201d": '"',    
        "\u2026": "...", 
        "\u00b7": "-",    
        "\u2022": "*",    
        "\u2192": "->",  
        "\u2190": "<-",  
        "\u00a0": " ",    
        "\u00ae": "(R)",  
        "\u00a9": "(c)",  
        "\u00b0": " deg", 
        "\u03b1": "alpha",
        "\u03b2": "beta",
        "\u03b3": "gamma",
    }
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)
    # Final safety net: drop anything still outside latin-1
    return text.encode("latin-1", errors="ignore").decode("latin-1")


HEADER_H     = 16   
TOP_MARGIN   = 24  
LEFT_MARGIN  = 18
RIGHT_MARGIN = 18
BOTTOM_MARGIN = 16

ACCENT_COLOR  = (0, 150, 136)
HEADING_COLOR = (20, 55, 100)

class PDF(FPDF):
    """FPDF subclass with a branded header. Uses built-in Helvetica only."""

    def header(self):
        self.set_fill_color(*ACCENT_COLOR)
        self.rect(0, 0, 210, HEADER_H, "F")
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(255, 255, 255)
        self.set_xy(0, 0)
        self.cell(210, HEADER_H,
                  "MEDLENS Healthcare Platform - AI Educational Content Generator",
                  align="C")
        self.set_text_color(0, 0, 0)
        self.set_xy(LEFT_MARGIN, TOP_MARGIN)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")
        self.set_text_color(0, 0, 0)

def export_pdf(sections: dict) -> bytes:
    """
    sections = {
        "Procedure Summary":     "...",
        "Teaching Notes":        "...",
        "Presentation Content":  "...",
        "Learning Module Draft": "...",
    }
    Returns PDF bytes.
    """
    pdf = PDF()
    pdf.set_margins(LEFT_MARGIN, TOP_MARGIN, RIGHT_MARGIN)
    pdf.set_auto_page_break(auto=True, margin=BOTTOM_MARGIN)

    for title, content in sections.items():
        if not content:
            continue

        pdf.add_page()
        pdf.set_fill_color(*ACCENT_COLOR)
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 10, f"  {safe_text(title)}",
                 fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
        pdf.set_x(LEFT_MARGIN)
        pdf.set_text_color(0, 0, 0)

        lines = _strip_md(content).split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                pdf.ln(2)
                continue

            safe = safe_text(line)

            if line.endswith(":") and len(line) < 60:
                pdf.set_font("Helvetica", "B", 10)
                pdf.set_text_color(*HEADING_COLOR)
                pdf.set_x(LEFT_MARGIN)
                pdf.multi_cell(pdf.epw, 6, safe)
                pdf.set_text_color(0, 0, 0)
            else:
                pdf.set_font("Helvetica", "", 9)
                pdf.set_x(LEFT_MARGIN)
                pdf.multi_cell(pdf.epw, 5, safe)

        pdf.ln(3)

    return bytes(pdf.output())

PPTX_BG    = RGBColor(10,  25,  60)
PPTX_TITLE = RGBColor(0,  210, 190)
PPTX_BODY  = RGBColor(220, 235, 255)


def _add_slide(prs: Presentation, title_text: str, body_text: str) -> None:
    layout = prs.slide_layouts[6]       # blank
    slide  = prs.slides.add_slide(layout)

    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = PPTX_BG

    txb = slide.shapes.add_textbox(
        Inches(0.4), Inches(0.2), Inches(9.2), Inches(1.0))
    tf = txb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text           = title_text
    p.font.size      = Pt(22)
    p.font.bold      = True
    p.font.color.rgb = PPTX_TITLE

    div = slide.shapes.add_shape(
        1,                              
        Inches(0.4), Inches(1.15),
        Inches(9.2), Inches(0.04),
    )
    div.fill.solid()
    div.fill.fore_color.rgb = PPTX_TITLE
    div.line.fill.background()         
    bxb = slide.shapes.add_textbox(
        Inches(0.4), Inches(1.3), Inches(9.2), Inches(5.7))
    btf = bxb.text_frame
    btf.word_wrap = True

    lines = body_text.strip().split("\n")
    first = True
    for line in lines:
        line = _strip_md(line).strip()
        if not line:
            continue
        p = btf.paragraphs[0] if first else btf.add_paragraph()
        first = False
        p.text           = line
        p.font.size      = Pt(13)
        p.font.color.rgb = PPTX_BODY
        p.space_after    = Pt(4)


def export_pptx(presentation_content: str,
                procedure_name: str = "Clinical Procedure") -> bytes:
    """Parse AI slide content and build a PPTX file."""
    prs = Presentation()
    prs.slide_width  = Inches(10)
    prs.slide_height = Inches(7.5)

    _add_slide(
        prs,
        f"MEDLENS - {procedure_name}",
        "AI-Generated Educational Content\n"
        "Powered by Sarvam-30B  |  MEDLENS Healthcare Platform",
    )

    blocks = re.split(r"###\s*Slide\s*\d+[:\-]?\s*", presentation_content)
    for block in blocks[1:]:            
        block_lines = block.strip().split("\n")
        if not block_lines:
            continue
        slide_title = block_lines[0].strip()
        slide_body  = "\n".join(block_lines[1:]).strip()
        if slide_title:
            _add_slide(prs, slide_title, slide_body)

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()
