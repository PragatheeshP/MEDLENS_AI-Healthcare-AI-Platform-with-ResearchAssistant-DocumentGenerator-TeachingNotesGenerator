"""
case_indexer.py
----------------
Feature 1: Case Indexing.

Read this docstring before pointing this at anything resembling real
patient data.

The de-identification below is regex pattern matching against a
synthetic/demo case text. It is NOT a validated PHI scrubber. Real
de-identification (the kind the original blueprint's "PHI scrubber
(regex + NLP)" line glosses over in one cell of a table) is a
compliance-grade problem: missed names, partial dates, indirect
identifiers (rare disease + small town + age = re-identifiable even
with no name attached) all carry real legal and ethical weight if
this ever touches genuine patient records. For a PoC built on
synthetic case text, this is fine. For anything with real patients,
budget for a proper de-identification pipeline and a privacy review
before this code goes near it -- don't let "the regex worked on my
test case" become the bar.

What this module actually does for the PoC:
  1. Crude de-identification (names/dates/MRNs -> placeholder tokens)
  2. Structured field extraction (age bucket, gender) via regex
  3. Condition/procedure keyword extraction (reuses entity_tagger)
"""

import re

from modules.research import entity_tagger

NAME_PATTERN = re.compile(r"\b[A-Z][a-z]+\s[A-Z][a-z]+\b")  # crude: "Firstname Lastname"
DATE_PATTERN = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")
MRN_PATTERN = re.compile(r"\bMRN[-: ]?\d{4,10}\b", re.IGNORECASE)
AGE_PATTERN = re.compile(r"\b(\d{1,3})[- ]year[- ]old\b", re.IGNORECASE)
GENDER_PATTERN = re.compile(r"\b(male|female|man|woman)\b", re.IGNORECASE)


def deidentify(text: str) -> str:
    text = MRN_PATTERN.sub("[MRN_REDACTED]", text)
    text = DATE_PATTERN.sub("[DATE_REDACTED]", text)
    text = NAME_PATTERN.sub("[NAME_REDACTED]", text)
    return text


def _age_bucket(age: int) -> str:
    if age < 18:
        return "0-17"
    if age < 40:
        return "18-39"
    if age < 60:
        return "40-59"
    if age < 80:
        return "60-79"
    return "80+"


def extract_case_structure(text: str) -> dict:
    age_match = AGE_PATTERN.search(text)
    gender_match = GENDER_PATTERN.search(text)
    return {
        "age_bucket": _age_bucket(int(age_match.group(1))) if age_match else "unknown",
        "gender": gender_match.group(1).lower() if gender_match else "unknown",
    }


def build_case_record(document_id: int, raw_text: str) -> tuple[dict, str]:
    """
    Returns (case_record_dict, deidentified_text). The caller
    (pipeline.py) stores case_record in the `cases` table and embeds
    deidentified_text -- never the raw text -- into the vector store,
    so the vector DB itself never holds an unredacted name or date.
    """
    deid_text = deidentify(raw_text)
    structure = extract_case_structure(deid_text)
    entities = entity_tagger.extract_entities(deid_text)

    procedures = [e["text"] for e in entities if e["label"] == "Procedure"]
    conditions = [e["text"] for e in entities if e["label"] != "Procedure"]

    case_record = {
        "document_id": document_id,
        "age_bucket": structure["age_bucket"],
        "gender": structure["gender"],
        "condition_keywords": ", ".join(conditions) if conditions else None,
        "procedure_keywords": ", ".join(procedures) if procedures else None,
        # Deliberately left for a human to fill in -- inferring clinical
        # outcome from free text reliably needs more than a PoC-grade
        # NER pass, and guessing wrong here is worse than leaving it blank.
        "outcome_status": "unspecified",
    }
    return case_record, deid_text
