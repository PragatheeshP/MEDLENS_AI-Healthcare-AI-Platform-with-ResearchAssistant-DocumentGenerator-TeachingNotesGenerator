"""
Parallel Export Engine
Swimlane 5: PDF, Word, Excel generation
"""

import os
from typing import Dict, Any
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from docx import Document
from docx.shared import Inches, Pt
from openpyxl import Workbook
from openpyxl.styles import Font  # <-- CORRECT import for font styling

def generate_pdf(document: Dict[str, Any], output_path: str) -> str:
    """Generate PDF clinical report."""
    doc = SimpleDocTemplate(output_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#2E5090'),
        spaceAfter=20
    )
    story.append(Paragraph("CLINICAL DOCUMENTATION REPORT", title_style))
    story.append(Spacer(1, 12))
    
    meta_data = [
        ["Patient ID:", document.get("patient_id", "N/A")],
        ["Doctor:", document.get("doctor_name", document.get("doctor_id", "N/A"))],
        ["Specialty:", document.get("specialty", "N/A")],
        ["Procedure:", document.get("procedure_type", "N/A")],
        ["Date:", document.get("timestamp", datetime.now().isoformat())],
        ["Version:", str(document.get("version", 1))],
    ]
    meta_table = Table(meta_data, colWidths=[2*inch, 4*inch])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#E8F4FD')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 20))
    
    for doc_type, content in document.get("sections", {}).items():
        story.append(Paragraph(doc_type, styles['Heading2']))
        story.append(Paragraph(content, styles['BodyText']))
        story.append(Spacer(1, 12))
    
    story.append(Spacer(1, 30))
    story.append(Paragraph("APPROVAL", styles['Heading3']))
    story.append(Paragraph(f"Approved by: {document.get('doctor_name', document.get('doctor_id', 'N/A'))}", styles['BodyText']))
    approval_time = document.get("approval_timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M")
    story.append(Paragraph(f"Approval Time: {approval_time}", styles['BodyText']))
    
    doc.build(story)
    return output_path

def generate_word(document: Dict[str, Any], output_path: str) -> str:
    """Generate Word clinical report."""
    doc = Document()
    
    title = doc.add_heading('CLINICAL DOCUMENTATION REPORT', 0)
    title.alignment = 1
    
    doc.add_paragraph()
    table = doc.add_table(rows=6, cols=2)
    table.style = 'Light Grid Accent 1'
    meta = [
        ("Patient ID", document.get("patient_id", "N/A")),
        ("Doctor", document.get("doctor_name", document.get("doctor_id", "N/A"))),
        ("Specialty", document.get("specialty", "N/A")),
        ("Procedure", document.get("procedure_type", "N/A")),
        ("Date", document.get("timestamp", datetime.now().isoformat())),
        ("Version", str(document.get("version", 1))),
    ]
    for i, (key, val) in enumerate(meta):
        table.rows[i].cells[0].text = key
        table.rows[i].cells[1].text = val
    
    doc.add_paragraph()
    
    for doc_type, content in document.get("sections", {}).items():
        doc.add_heading(doc_type, level=1)
        doc.add_paragraph(content)
        doc.add_paragraph()
    
    doc.add_heading('APPROVAL', level=2)
    doc.add_paragraph(f"Approved by: {document.get('doctor_name', document.get('doctor_id', 'N/A'))}")
    approval_time = document.get("approval_timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M")
    doc.add_paragraph(f"Approval Time: {approval_time}")
    
    doc.save(output_path)
    return output_path

def generate_excel(document: Dict[str, Any], output_path: str) -> str:
    """Generate Excel structured data export."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Clinical Report"
    
    # Header - use Font(size=..., bold=...) instead of Pt(...)
    ws['A1'] = "CLINICAL DOCUMENTATION REPORT"
    ws['A1'].font = Font(size=16, bold=True)  # <-- FIXED
    ws.merge_cells('A1:D1')
    
    # Metadata
    meta_rows = [
        ["Patient ID", document.get("patient_id", "N/A")],
        ["Doctor", document.get("doctor_name", document.get("doctor_id", "N/A"))],
        ["Specialty", document.get("specialty", "N/A")],
        ["Procedure", document.get("procedure_type", "N/A")],
        ["Date", document.get("timestamp", datetime.now().isoformat())],
        ["Version", str(document.get("version", 1))],
        ["Approved", "Yes" if document.get("doctor_approved") else "No"],
        ["Approval Time", document.get("approval_timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M")],
    ]
    for i, (key, val) in enumerate(meta_rows, start=3):
        ws[f'A{i}'] = key
        ws[f'B{i}'] = val
    
    # Sections
    start_row = 12
    ws[f'A{start_row}'] = "Document Type"
    ws[f'B{start_row}'] = "Content"
    ws[f'A{start_row}'].font = Font(size=12, bold=True)  # <-- FIXED
    ws[f'B{start_row}'].font = Font(size=12, bold=True)  # <-- FIXED
    
    for i, (doc_type, content) in enumerate(document.get("sections", {}).items(), start=start_row+1):
        ws[f'A{i}'] = doc_type
        ws[f'B{i}'] = content
        ws.row_dimensions[i].height = 60
    
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 80
    
    wb.save(output_path)
    return output_path

def export_all_formats(document: Dict[str, Any], base_dir: str = "exports") -> Dict[str, str]:
    """Parallel export to all three formats."""
    os.makedirs(base_dir, exist_ok=True)
    base_name = f"{document.get('patient_id', 'unknown')}_{document.get('version', 1)}"
    
    exports = {}
    exports["pdf"] = generate_pdf(document, f"{base_dir}/{base_name}.pdf")
    exports["word"] = generate_word(document, f"{base_dir}/{base_name}.docx")
    exports["excel"] = generate_excel(document, f"{base_dir}/{base_name}.xlsx")
    
    return exports