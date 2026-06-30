"""
document_parser.py
-------------------
Step 1 of the pipeline: turn a file on disk into plain text.

Supports PDF (via PyMuPDF) and TXT files.
"""

import fitz  # PyMuPDF


def extract_text_and_layout(file_path: str) -> dict:
    """
    Returns:
        {
          "text": full plain-text of the document,
          "first_page_spans": [(font_size, text), ...] for page 1,
          "file_type": "pdf" | "txt"
        }
    """
    if file_path.lower().endswith(".txt"):
        return _parse_txt(file_path)
    return _parse_pdf(file_path)


def _parse_txt(file_path: str) -> dict:
    """Parse plain text files."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    first_page_spans = []
    if lines:
        first_page_spans.append((18.0, lines[0]))
        for line in lines[1:10]:
            first_page_spans.append((11.0, line))
    return {
        "text": text,
        "first_page_spans": first_page_spans,
        "file_type": "txt",
    }


def _parse_pdf(file_path: str) -> dict:
    """Parse PDF files."""
    doc = fitz.open(file_path)
    pages_text = []
    first_page_spans = []

    for page_index, page in enumerate(doc):
        pages_text.append(page.get_text())
        if page_index == 0:
            structured = page.get_text("dict")
            for block in structured.get("blocks", []):
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        first_page_spans.append((span["size"], span["text"]))

    doc.close()
    return {
        "text": "\n".join(pages_text),
        "first_page_spans": first_page_spans,
        "file_type": "pdf",
    }


def guess_title(first_page_spans: list[tuple[float, str]]) -> str:
    """
    Heuristic: pick the largest-font span on page 1
    that's long enough to plausibly be a title.
    """
    candidates = [s for s in first_page_spans if len(s[1].strip()) > 8]
    if not candidates:
        return ""
    candidates.sort(key=lambda span: span[0], reverse=True)
    return candidates[0][1].strip()