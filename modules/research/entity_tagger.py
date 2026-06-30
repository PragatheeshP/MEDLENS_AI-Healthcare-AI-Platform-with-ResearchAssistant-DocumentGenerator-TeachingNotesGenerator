"""
entity_tagger.py
-----------------
Feature 3: Literature Tagging (and the entity-extraction backbone
that Feature 1, case indexing, also reuses).

Two tagging layers, same fallback philosophy as the original
blueprint's "primary/fallback/tertiary" tool table:

  PRIMARY  : scispaCy (en_core_sci_sm) -- free, open-source, no
             license, no account, no UMLS application needed. It
             ships its own biomedical NER model trained on PubMed
             text. [Certain] This is a genuinely free swap for
             MedCAT: MedCAT's full SNOMED/UMLS-linked model pack
             needs you to register for a UMLS Metathesaurus license
             through NLM before you can download the concept
             database -- not blocked, but not a 2-minute pip install
             either. scispaCy ships ready to use the moment the model
             file finishes downloading.

  FALLBACK : a tiny curated keyword dictionary. This exists purely so
             the pipeline produces *something* and keeps running even
             with zero internet access for model downloads (e.g. a
             locked-down network, or this sandbox). It is NOT a
             substitute for real medical NLP -- treat any tag it
             produces as a placeholder, not a clinical-grade label.

To get the real model on your machine (not this sandbox -- the model
file is hosted on S3, which this environment can't reach):

    pip install scispacy
    pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_core_sci_sm-0.5.4.tar.gz

Content-type tagging (RCT / case report / systematic review / etc.)
uses simple keyword rules rather than scispaCy or an LLM call -- at
PoC scale, regex on section headers gets you 80% of the value for 0%
of the cost or latency. Swap in an LLM classifier later if accuracy
on ambiguous documents matters more than speed.
"""

import re

_NLP = None
_MODE = "fallback"


def _try_load_scispacy() -> None:
    global _NLP, _MODE
    try:
        import spacy
        _NLP = spacy.load("en_core_sci_sm")
        _MODE = "scispacy"
    except Exception:
        # Covers: scispaCy not installed, model not downloaded, or
        # any other load failure. We degrade, we don't crash.
        _NLP = None
        _MODE = "fallback"


_try_load_scispacy()

# Demo-grade only -- see module docstring. Real deployments should
# replace this dict with scispaCy (or MedCAT once you have a UMLS
# license) entirely; don't extend this list as a long-term strategy.
FALLBACK_KEYWORDS = {
    "hypertension": "Cardiovascular",
    "myocardial infarction": "Cardiovascular",
    "heart failure": "Cardiovascular",
    "diabetes": "Endocrine",
    "type 2 diabetes": "Endocrine",
    "stent": "Procedure",
    "laparoscopic": "Procedure",
    "cholecystectomy": "Procedure",
    "biopsy": "Procedure",
    "chemotherapy": "Oncology",
    "pneumonia": "Respiratory",
    "covid-19": "Infectious Disease",
    "sepsis": "Infectious Disease",
    "fracture": "Musculoskeletal",
}

CONTENT_TYPE_RULES = [
    (re.compile(r"systematic review", re.IGNORECASE), "Systematic Review"),
    (re.compile(r"meta-analysis", re.IGNORECASE), "Meta-Analysis"),
    (re.compile(r"randomi[sz]ed controlled trial|\bRCT\b", re.IGNORECASE), "RCT"),
    (re.compile(r"\bcase report\b", re.IGNORECASE), "Case Report"),
    (re.compile(r"\bguideline\b", re.IGNORECASE), "Guideline"),
    (re.compile(r"cohort study", re.IGNORECASE), "Cohort Study"),
    (re.compile(r"retrospective", re.IGNORECASE), "Retrospective Study"),
]


def extract_entities(text: str) -> list[dict]:
    """Returns [{"text": ..., "label": ...}, ...]."""
    if _MODE == "scispacy" and _NLP is not None:
        doc = _NLP(text)
        # scispaCy's mention-detection model doesn't assign fine-grained
        # types out of the box (that needs the UMLS linker, which
        # downloads a ~1GB knowledge base on first use) -- "CONCEPT" is
        # an honest label for what you get without that extra step.
        return [{"text": ent.text, "label": "CONCEPT"} for ent in doc.ents]

    # Word-boundary matching, not plain substring search -- a bare
    # "in keyword in text" check matches "stent" inside "inconsistent",
    # which is exactly the kind of silent false positive a fallback
    # path needs to avoid, since nothing downstream double-checks it.
    return [
        {"text": keyword, "label": category}
        for keyword, category in FALLBACK_KEYWORDS.items()
        if re.search(r"\b" + re.escape(keyword) + r"\b", text, re.IGNORECASE)
    ]


def classify_content_type(text: str) -> str:
    for pattern, label in CONTENT_TYPE_RULES:
        if pattern.search(text):
            return label
    return "Unclassified"


def generate_tags(text: str) -> list[dict]:
    """
    Returns a flat list ready for db.insert_tags():
        [{"tag_value": ..., "tag_category": ..., "confidence": ...}, ...]

    Confidence is deliberately lower (0.5) in fallback mode -- it's an
    honest signal downstream code (or a human reviewer) can filter on,
    rather than pretending a keyword match is as reliable as a trained
    NER model.
    """
    entity_confidence = 0.85 if _MODE == "scispacy" else 0.5

    tags = [
        {"tag_value": ent["text"], "tag_category": "medical_concept", "confidence": entity_confidence}
        for ent in extract_entities(text)
    ]
    tags.append({
        "tag_value": classify_content_type(text),
        "tag_category": "content_type",
        "confidence": 0.7,
    })
    return tags


def current_mode() -> str:
    """'scispacy' or 'fallback' -- useful for logging/debugging."""
    return _MODE
