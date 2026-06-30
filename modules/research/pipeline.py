"""
pipeline.py
-----------
The orchestrator. This is intentionally a plain sequence of function
calls, not a LangGraph agent graph.

Why no agent framework: none of the four chosen features (case
indexing, metadata extraction, literature tagging, research
summaries) require a runtime decision about *which* tool to call --
every document goes through the same fixed sequence of steps. An
agent/supervisor pattern earns its complexity when the next step
genuinely depends on a judgment call the system has to make on the
fly (e.g. "should this query hit PubMed or arXiv?" in the original
blueprint's literature-search feature, which isn't one of your four).
Here, that judgment call doesn't exist -- so a fixed pipeline is
faster, cheaper, and has far fewer places to silently break.

Vector storage: one embedding per document (not chunked) is enough to
support "find similar cases/papers," which is what literature tagging
and case indexing actually need. Chunked, multi-document conversational
retrieval (the NotebookLM-style chat feature) is a different problem
with a different storage shape -- it's out of scope here because it's
not one of your four priority features, not because it's hard.
"""

import datetime

import chromadb
from sentence_transformers import SentenceTransformer

import shared.config as config
from modules.research import db
from modules.research import document_parser
from modules.research import metadata_extractor
from modules.research import entity_tagger
from modules.research import case_indexer
from modules.research import summarizer

_embedder = None
_collection = None


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        # First call downloads ~80MB from huggingface.co and caches it
        # locally -- every call after that is instant and offline.
        _embedder = SentenceTransformer(config.EMBEDDING_MODEL_NAME)
    return _embedder


def _get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=config.CHROMA_PATH)
        _collection = client.get_or_create_collection("medlens_documents")
    return _collection


def ingest_document(
    file_path: str,
    doc_type: str = "paper",
    pubmed_email: str | None = None,
    summary_type: str = "standard",
    run_verification: bool = False,
) -> dict:
    """
    Runs one document through all four features in sequence and
    returns a single consolidated dict. Every intermediate result is
    also written to SQLite (db.py) and the Chroma vector store, so
    nothing here is lost if you only look at the return value once.
    """
    # --- Step 1: parse -------------------------------------------------
    parsed = document_parser.extract_text_and_layout(file_path)
    raw_text = parsed["text"]

    # --- Step 2: de-identify FIRST for case documents -------------------
    # Originally this ran metadata extraction on raw_text and only
    # de-identified afterward for the embedding step -- which let a
    # patient's name slip into `documents.title`, because the title is
    # guessed from the largest font on page 1 (almost always the
    # patient's name on a clinical note), and that guess never passed
    # through the redaction regexes at all. Redacting before anything
    # else touches the text is the only ordering that actually closes
    # that hole, demo-grade regex or not.
    text = case_indexer.deidentify(raw_text) if doc_type == "case" else raw_text

    # --- Step 3: metadata extraction ------------------------------------
    metadata = metadata_extractor.build_metadata(
        file_path, parsed, pubmed_email=pubmed_email if doc_type != "case" else None,
        text_override=text if doc_type == "case" else None,
    )
    if doc_type == "case":
        # guess_title() reads font-size spans directly, not `text` --
        # so it bypasses the redaction above entirely. Scrub it too.
        metadata["title"] = case_indexer.deidentify(metadata["title"])
    metadata.update({
        "source_path": file_path,
        "doc_type": doc_type,
        "ingested_at": datetime.datetime.utcnow().isoformat(),
    })
    document_id = db.insert_document(metadata)

    # --- Step 4: literature tagging --------------------------------------
    entities = entity_tagger.extract_entities(text)
    tags = entity_tagger.generate_tags(text)
    db.insert_entities(document_id, entities)
    db.insert_tags(document_id, tags)

    # --- Step 5 (case_type only): structured case fields ------------------
    if doc_type == "case":
        case_record, _ = case_indexer.build_case_record(document_id, text)
        db.insert_case(case_record)

    # --- Step 6: research summary -----------------------------------------
    summary = summarizer.generate_summary(text, summary_type=summary_type)
    db.insert_summary(document_id, summary)

    verification = None
    if run_verification:
        verification = summarizer.verify_summary(text, summary["content"])

    # --- Step 7: vector storage (enables "find similar" later) -----------
    # `text` is already redacted for case documents at this point -- the
    # vector store, like every other table, only ever sees de-identified
    # content for case-type documents.
    embedder = _get_embedder()
    vector = embedder.encode(text[:5000]).tolist()
    collection = _get_collection()
    collection.upsert(
        ids=[str(document_id)],
        embeddings=[vector],
        metadatas=[{"doc_type": doc_type, "title": metadata.get("title") or ""}],
        documents=[text[:2000]],
    )

    return {
        "document_id": document_id,
        "metadata": metadata,
        "entities": entities,
        "tags": tags,
        "summary": summary,
        "verification": verification,
        "tagging_mode": entity_tagger.current_mode(),
    }


def find_similar(query_text: str, n_results: int = 5) -> dict:
    """Semantic search across everything ingested so far."""
    embedder = _get_embedder()
    vector = embedder.encode(query_text).tolist()
    collection = _get_collection()
    return collection.query(query_embeddings=[vector], n_results=n_results)
