"""
metadata_extractor.py
----------------------
Feature 2: Metadata Extraction.

Two layers, cheapest-first:

  1. Regex/heuristic extraction straight from the parsed text -- DOI,
     abstract, a guessed title. Zero network calls, zero cost, works
     offline.

  2. Optional PubMed enrichment: if a DOI was found AND you supply an
     email (required by NCBI's usage policy, not a paid key), we look
     the paper up on PubMed via Biopython's Entrez wrapper and pull
     the *real* journal name, author list, and abstract. This only
     fires for papers that are actually indexed in PubMed -- most
     biomedical literature is, most random PDFs aren't.

This mirrors the original blueprint's design (PyMuPDF + PubMed
E-utilities) but drops Unstructured.io, OpenCitations, and Semantic
Scholar enrichment for the PoC -- those add real value at scale but
aren't needed to prove the core idea works.
"""

import re
import time

from Bio import Entrez

from modules.research import document_parser

DOI_PATTERN = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")

# Looks for an "Abstract" heading and grabs everything up to the next
# likely section heading. This is a heuristic, not a layout parser --
# it will occasionally grab too much or too little on unusual PDFs.
#
# Deliberately stops only at a *numbered* section heading (e.g. "1.
# Introduction") or "Keywords" -- NOT at bare words like "Background"
# or "Introduction", because structured abstracts (common in clinical
# journals) use exactly those words as sub-headings *inside* the
# abstract itself. Stopping on the bare word truncated the abstract
# to nothing in testing against a structured-abstract sample.
ABSTRACT_PATTERN = re.compile(
    r"Abstract\s*[\n:]?\s*(.+?)(?:\n\s*\d+\.\s+[A-Z]|\n\s*Keywords\b)",
    re.IGNORECASE | re.DOTALL,
)


def extract_doi(text: str) -> str | None:
    match = DOI_PATTERN.search(text)
    if not match:
        return None
    return match.group(0).rstrip(".,;")


def extract_abstract(text: str) -> str:
    match = ABSTRACT_PATTERN.search(text)
    if not match:
        return ""
    return " ".join(match.group(1).split())[:2000]


def enrich_from_pubmed(doi: str, email: str) -> dict:
    """
    [Certain] Free, no API key required. NCBI asks for an email
    address and caps unauthenticated requests at 3/second -- this
    function makes at most 2 calls per run, so that's never a concern
    at PoC scale.

    Returns an empty dict (not an exception) on any failure -- a
    paper simply not being on PubMed is an expected outcome, not a
    bug, so the pipeline should keep going either way.
    """
    Entrez.email = email
    enrichment: dict = {}
    try:
        handle = Entrez.esearch(db="pubmed", term=f"{doi}[doi]")
        search_result = Entrez.read(handle)
        handle.close()

        ids = search_result.get("IdList", [])
        if not ids:
            return enrichment

        pmid = ids[0]
        time.sleep(0.4)  # stay comfortably under the 3 req/sec limit

        handle = Entrez.efetch(db="pubmed", id=pmid, rettype="xml")
        fetched = Entrez.read(handle)
        handle.close()

        article = fetched["PubmedArticle"][0]["MedlineCitation"]["Article"]
        enrichment["pmid"] = str(pmid)
        enrichment["journal"] = str(article.get("Journal", {}).get("Title", ""))

        authors = article.get("AuthorList", [])
        names = [
            f"{a.get('ForeName', '')} {a.get('LastName', '')}".strip()
            for a in authors if "LastName" in a
        ]
        if names:
            enrichment["authors"] = ", ".join(names)

        if "Abstract" in article:
            enrichment["abstract"] = " ".join(
                str(p) for p in article["Abstract"]["AbstractText"]
            )
    except Exception as exc:
        # Deliberately swallowed: PubMed being unreachable or the DOI
        # not resolving should degrade to "no enrichment", not crash
        # the whole ingestion pipeline.
        enrichment["_enrichment_error"] = str(exc)
    return enrichment


def build_metadata(
    file_path: str,
    parsed: dict,
    pubmed_email: str | None = None,
    text_override: str | None = None,
) -> dict:
    """
    text_override: pass de-identified text here for case-type documents.
    Without this, the DOI/abstract regexes (and the title, scrubbed
    separately by the caller) would run against the raw, un-redacted
    text -- which is exactly how a patient's name ended up in the
    `documents.title` column during testing of this pipeline (see
    pipeline.py for the full explanation). Papers have no PHI to begin
    with, so they never need to pass this.
    """
    text = text_override if text_override is not None else parsed["text"]
    title = document_parser.guess_title(parsed["first_page_spans"]) or file_path

    metadata = {
        "title": title,
        "doi": extract_doi(text),
        "abstract": extract_abstract(text),
        "authors": None,
        "journal": None,
        "pub_date": None,
        "pmid": None,
    }

    if metadata["doi"] and pubmed_email:
        enrichment = enrich_from_pubmed(metadata["doi"], pubmed_email)
        for key in ("pmid", "journal", "authors", "abstract"):
            if enrichment.get(key):
                metadata[key] = enrichment[key]

    return metadata
