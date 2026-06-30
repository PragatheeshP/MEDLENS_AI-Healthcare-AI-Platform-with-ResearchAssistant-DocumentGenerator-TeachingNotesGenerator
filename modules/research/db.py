"""
db.py
-----
All structured storage lives here, in plain SQLite.

Six tables:
  documents  -> one row per ingested paper or case
  entities   -> medical concepts pulled out of the text
  tags       -> literature-tagging output
  summaries  -> every generated summary
  cases      -> case-indexing-specific structured fields
  repository -> PERSONAL drafts (not yet in database)
"""

import sqlite3
from pathlib import Path

import shared.config as config

DB_PATH = Path(config.DB_PATH)

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_path   TEXT,
    doc_type      TEXT,
    title         TEXT,
    authors       TEXT,
    journal       TEXT,
    pub_date      TEXT,
    doi           TEXT,
    pmid          TEXT,
    abstract      TEXT,
    ingested_at   TEXT
);

CREATE TABLE IF NOT EXISTS entities (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id  INTEGER NOT NULL,
    entity_text  TEXT,
    entity_label TEXT,
    FOREIGN KEY (document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS tags (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id  INTEGER NOT NULL,
    tag_value    TEXT,
    tag_category TEXT,
    confidence   REAL,
    FOREIGN KEY (document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS summaries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id  INTEGER NOT NULL,
    summary_type TEXT,
    content      TEXT,
    model_used   TEXT,
    created_at   TEXT,
    FOREIGN KEY (document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS cases (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id         INTEGER NOT NULL UNIQUE,
    age_bucket          TEXT,
    gender              TEXT,
    condition_keywords  TEXT,
    procedure_keywords  TEXT,
    outcome_status      TEXT,
    FOREIGN KEY (document_id) REFERENCES documents(id)
);

-- NEW: Personal repository (drafts not yet in database)
CREATE TABLE IF NOT EXISTS repository (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    doc_type    TEXT,
    content     TEXT,
    created_at  TEXT,
    submitted   INTEGER DEFAULT 0
);
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def insert_document(doc: dict) -> int:
    fields = ["source_path", "doc_type", "title", "authors", "journal",
              "pub_date", "doi", "pmid", "abstract", "ingested_at"]
    row = {f: doc.get(f) for f in fields}
    conn = get_connection()
    cur = conn.execute(
        f"""INSERT INTO documents ({', '.join(fields)})
            VALUES ({', '.join(':' + f for f in fields)})""",
        row,
    )
    conn.commit()
    doc_id = cur.lastrowid
    conn.close()
    return doc_id


def insert_entities(document_id: int, entities: list[dict]) -> None:
    if not entities:
        return
    conn = get_connection()
    conn.executemany(
        "INSERT INTO entities (document_id, entity_text, entity_label) VALUES (?, ?, ?)",
        [(document_id, e["text"], e["label"]) for e in entities],
    )
    conn.commit()
    conn.close()


def insert_tags(document_id: int, tags: list[dict]) -> None:
    if not tags:
        return
    conn = get_connection()
    conn.executemany(
        "INSERT INTO tags (document_id, tag_value, tag_category, confidence) VALUES (?, ?, ?, ?)",
        [(document_id, t["tag_value"], t["tag_category"], t["confidence"]) for t in tags],
    )
    conn.commit()
    conn.close()


def insert_summary(document_id: int, summary: dict) -> None:
    import datetime
    conn = get_connection()
    conn.execute(
        """INSERT INTO summaries (document_id, summary_type, content, model_used, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (document_id, summary["summary_type"], summary["content"],
         summary["model_used"], datetime.datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()


def insert_case(case_record: dict) -> None:
    conn = get_connection()
    conn.execute(
        """INSERT INTO cases (document_id, age_bucket, gender, condition_keywords,
                               procedure_keywords, outcome_status)
           VALUES (:document_id, :age_bucket, :gender, :condition_keywords,
                   :procedure_keywords, :outcome_status)""",
        case_record,
    )
    conn.commit()
    conn.close()


def fetch_document(document_id: int) -> sqlite3.Row | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
    conn.close()
    return row


# ==================== NEW: REPOSITORY (Personal Drafts) ====================

def insert_repository_item(title: str, doc_type: str, content: str) -> int:
    import datetime
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO repository (title, doc_type, content, created_at, submitted)
           VALUES (?, ?, ?, ?, 0)""",
        (title, doc_type, content, datetime.datetime.utcnow().isoformat()),
    )
    conn.commit()
    item_id = cur.lastrowid
    conn.close()
    return item_id


def fetch_repository_items(submitted_only: bool | None = None) -> list[sqlite3.Row]:
    conn = get_connection()
    if submitted_only is None:
        rows = conn.execute("SELECT * FROM repository ORDER BY created_at DESC").fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM repository WHERE submitted = ? ORDER BY created_at DESC",
            (1 if submitted_only else 0,)
        ).fetchall()
    conn.close()
    return rows


def mark_repository_submitted(item_id: int) -> None:
    conn = get_connection()
    conn.execute("UPDATE repository SET submitted = 1 WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()


def delete_repository_item(item_id: int) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM repository WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()


# ==================== NEW: FETCH ALL FOR HISTORY VIEW ====================

def fetch_all_documents(limit: int = 50) -> list[sqlite3.Row]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM documents ORDER BY ingested_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows


def fetch_document_entities(document_id: int) -> list[sqlite3.Row]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT entity_text, entity_label FROM entities WHERE document_id = ?", (document_id,)
    ).fetchall()
    conn.close()
    return rows


def fetch_document_tags(document_id: int) -> list[sqlite3.Row]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT tag_value, tag_category, confidence FROM tags WHERE document_id = ?", (document_id,)
    ).fetchall()
    conn.close()
    return rows


def fetch_document_summary(document_id: int) -> sqlite3.Row | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM summaries WHERE document_id = ? ORDER BY created_at DESC LIMIT 1",
        (document_id,)
    ).fetchone()
    conn.close()
    return row