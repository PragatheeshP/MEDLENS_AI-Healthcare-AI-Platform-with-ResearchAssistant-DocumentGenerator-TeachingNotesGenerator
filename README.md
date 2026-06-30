# MEDLENS Healthcare Platform

> **AI-Powered Healthcare Intelligence Platform** — Clinical Documentation, Educational Content Generation, and Medical Research Assistance.

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Tech Stack](#tech-stack)
4. [Modules](#modules)
5. [Installation](#installation)
6. [Environment Configuration](#environment-configuration)
7. [Usage](#usage)
8. [API Integration](#api-integration)
9. [Data Flow](#data-flow)
10. [Security & Compliance](#security--compliance)
11. [Development](#development)
12. [License](#license)

---

## Overview

MEDLENS is a unified healthcare AI platform designed to streamline clinical workflows across three core capabilities:

| Capability | Module | Description |
|------------|--------|-------------|
| **2** | Clinical Documentation | LangGraph-powered workflow for generating structured clinical documents from transcripts and media |
| **3** | Educational Content | Sarvam-30B powered generator for procedure summaries, teaching notes, presentations, and learning modules |
| **4** | Research Assistant | Groq + ChromaDB pipeline for paper/case indexing, metadata extraction, entity tagging, and summarization |

### Key Features

- **Clinical Documentation Generator** — Multi-modal AI analysis (text + images/video) with doctor review gates
- **Educational Content Generator** — Multilingual (EN/TA/HI) procedure summaries, teaching notes, PPTX exports
- **Research Assistant** — Document ingestion, semantic search, entity extraction, literature tagging, and fact-checking
- **Privacy-First** — De-identification pipelines for clinical case data
- **Export Ready** — PDF, PPTX, Word, and Excel generation

---

## Architecture

```
+-----------------------------------------------------------------------------+
|                         MEDLENS Healthcare Platform                              |
|                    Unified Streamlit Dashboard                                |
+-----------------------------------------------------------------------------+
|  +--------------+  +------------------+  +------------------------------+   |
|  | Clinical     |  | Educational      |  | Research                     |   |
|  | Documentation|  | Content Gen      |  | Assistant                    |   |
|  |              |  |                  |  |                              |   |
|  | LangGraph    |  | Sarvam-30B      |  | Groq + ChromaDB              |   |
|  | Workflow     |  | Multilingual    |  | + scispaCy                   |   |
|  +------+-------+  +--------+---------+  +--------------+---------------+   |
|         |                   |                           |                   |
|         v                   v                           v                   |
|  +---------------------------------------------------------------------+    |
|  |                     Shared Infrastructure                            |    |
|  |  +-------------+  +-------------+  +-------------+  +----------+  |    |
|  |  | SQLite DB   |  | ChromaDB    |  | Config      |  | Exporters|  |    |
|  |  | (Structured)|  | (Vector)    |  | (.env)      |  | (PDF/PPTX)|  |    |
|  |  +-------------+  +-------------+  +-------------+  +----------+  |    |
|  +---------------------------------------------------------------------+    |
+-----------------------------------------------------------------------------+
```

---

## Tech Stack

### Core Framework
| Component | Technology | Version |
|-----------|-----------|---------|
| UI Framework | Streamlit | Latest |
| Workflow Engine | LangGraph | Latest |
| State Management | TypedDict (Python) | 3.10+ |

### AI / LLM Models
| Capability | Primary Model | Fallback | Provider |
|------------|--------------|----------|----------|
| Clinical Documentation | llama-4-scout (vision) | llama-3.3-70b | Groq |
| Educational Content | sarvam-30b | — | Sarvam AI |
| Research Summaries | llama-3.1-8b-instant | llama-3.3-70b-versatile | Groq |
| Research Chat | llama-3.1-8b-instant | — | Groq |

### Data & Storage
| Layer | Technology | Purpose |
|-------|-----------|---------|
| Structured Storage | SQLite | Documents, entities, tags, summaries, cases, repository |
| Vector Storage | ChromaDB | Semantic search & similarity matching |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | Document vectorization |
| Entity Extraction | scispaCy (en_core_sci_sm) / Fallback keywords | Medical NER |

### Document Processing
| Component | Library | Purpose |
|-----------|---------|---------|
| PDF Parsing | PyMuPDF (fitz) | Text & layout extraction |
| PDF Text Extraction | pdfplumber | Educational module PDF upload |
| PDF Generation | fpdf2 | Export educational content |
| PPTX Generation | python-pptx | Presentation export |
| PubMed Enrichment | Biopython (Entrez) | Metadata enrichment |

### NLP & ML
| Component | Library | Purpose |
|-----------|---------|---------|
| Biomedical NER | scispaCy | Medical entity extraction |
| Embeddings | sentence-transformers | Semantic similarity |
| De-identification | Regex + NLP | PHI redaction |

---

## Modules

### 1. Clinical Documentation (`modules/clinical/`)

LangGraph-based workflow with 5 swimlanes:

```
+-------------+    +-------------+    +-------------+    +-------------+    +-------------+
|   INPUTS    | -> | INGESTION   | -> | AI ENGINE   | -> |   REVIEW    | -> | DISTRIBUTION|
|             |    | & PRE-PROC  |    |             |    |             |    |             |
+-------------+    +-------------+    +-------------+    +-------------+    +-------------+
| Transcript  |    | Consent     |    | Template    |    | Doctor      |    | PDF Export  |
| Metadata    |    | Validation  |    | Selection   |    | Approval    |    | Word Export |
| Media       |    | Media Prep  |    | Context     |    | Edits       |    | Excel Export|
|             |    | Enrichment  |    | Generation  |    | Rejection   |    | Downstream  |
|             |    | Temporal Map|    | Annotation  |    |             |    | Interfaces  |
+-------------+    +-------------+    +-------------+    +-------------+    +-------------+
```

**Key Files:**
- `graph.py` — LangGraph workflow definition
- `state.py` — TypedDict state schema
- `templates.py` — Specialty-specific LLM prompts
- `render.py` — Streamlit UI

### 2. Educational Content (`modules/educational/`)

Four-output generator with chat follow-up:

```
Input (Transcript/PDF)
    |
    +--> Procedure Summary
    +--> Teaching Notes
    +--> Presentation Content (→ PPTX)
    +--> Learning Module Draft
    +--> Chat Follow-up
```

**Key Files:**
- `generator.py` — LLM prompt engineering & generation
- `exporter.py` — PDF & PPTX export utilities
- `sarvam_client.py` — Sarvam API client
- `render.py` — Streamlit UI

### 3. Research Assistant (`modules/research/`)

Four-feature pipeline:

```
Upload (PDF/TXT)
    |
    +--> Document Parsing (PyMuPDF)
    +--> De-identification (Cases only)
    +--> Metadata Extraction (Regex + PubMed)
    +--> Literature Tagging (scispaCy / Fallback)
    +--> Case Indexing (Structured fields)
    +--> Research Summary (Groq LLM)
    +--> Fact Verification (Chain-of-verification)
    +--> Semantic Search (ChromaDB)
```

**Key Files:**
- `pipeline.py` — Orchestrator
- `document_parser.py` — PDF/TXT parsing
- `metadata_extractor.py` — DOI, abstract, PubMed enrichment
- `entity_tagger.py` — Medical NER & content classification
- `case_indexer.py` — PHI redaction & structured case extraction
- `summarizer.py` — LLM summarization with verification
- `db.py` — SQLite schema & CRUD
- `render.py` — Streamlit UI

---

## Installation

### Prerequisites
- Python 3.10+
- pip

### Step 1: Clone Repository
```bash
git clone <repository-url>
cd medlens-healthcare-platform
```

### Step 2: Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# OR
venv\Scripts\activate  # Windows
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Required Packages
```
streamlit
langgraph
requests
fpdf2
python-pptx
pymupdf
pdfplumber
chromadb
sentence-transformers
biopython
groq
scispacy
```

### Step 4: Download scispaCy Model (Optional)
```bash
pip install scispacy
pip install https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_core_sci_sm-0.5.4.tar.gz
```

---

## Environment Configuration

Create a `.env` file in the project root:

```env
# API Keys
SARVAM_API_KEY=your_sarvam_api_key_here
GROQ_API_KEY=gsk_your_groq_api_key_here

# Database & Storage
DB_PATH=./data/medlens.db
CHROMA_PATH=./data/chroma

# Model Configuration
EMBEDDING_MODEL_NAME=all-MiniLM-L6-v2

# PubMed (NCBI E-utilities)
PUBMED_EMAIL=your_email@example.com

# Application
APP_NAME=MEDLENS Healthcare Platform
DEBUG=false
```

### API Key Sources
- **Sarvam AI**: https://dashboard.sarvam.ai
- **Groq**: https://console.groq.com (free tier available)
- **PubMed**: Email only (no key required)

---

## Usage

### Launch the Unified Dashboard
```bash
streamlit run app.py
```

### Module Navigation
The dashboard presents three tabs:
1. **Clinical Documentation** — Upload transcripts & media, generate documents
2. **Educational Content** — Paste procedure text or upload PDFs
3. **Research Assistant** — Upload papers/cases, search, summarize

### Sample Data
Generate synthetic test documents:
```bash
python modules/research/sample_data.py
```

---

## API Integration

### Sarvam AI (Educational Content)
```python
from modules.educational.sarvam_client import call_sarvam

response = call_sarvam(
    system_prompt="You are a medical education assistant...",
    user_message="Generate teaching notes for appendectomy...",
    temperature=0.4
)
```

### Groq (Research & Clinical)
```python
from groq import Groq
client = Groq(api_key=GROQ_API_KEY)

response = client.chat.completions.create(
    model="llama-3.1-8b-instant",
    messages=[...],
    temperature=0.1
)
```

### ChromaDB (Semantic Search)
```python
from modules.research.pipeline import find_similar

results = find_similar("diabetes treatment guidelines", n_results=5)
```

---

## Data Flow

### Clinical Documentation Flow
```
Transcript (JSON) --> Ingestion Node --> Consent Check --> Template Selection
                                                              |
Media (Images/Videos) --> Preprocessing --> Visual Analysis ----|
                                                              v
                                                    Context Building --> AI Generation
                                                              |
                                                    EMR Data ---|      |
                                                                        v
                                                              Doctor Review Gate
                                                              |           |
                                                              v           v
                                                        APPROVE --> Finalize --> Export (PDF/Word/Excel)
                                                        REJECT --> Return to Queue
```

### Research Pipeline Flow
```
PDF/TXT Upload --> Parse --> De-identify (if case) --> Extract Metadata
                                                              |
                                                    PubMed Enrichment (if DOI) ---|
                                                              |
                                                              v
                                                    Entity Extraction (scispaCy/Fallback)
                                                              |
                                                    Content Classification ---|
                                                              |
                                                              v
                                                    Generate Summary (Groq)
                                                              |
                                                    Fact Verification (optional) ---|
                                                              |
                                                              v
                                                    Store in SQLite + ChromaDB
                                                              |
                                                              v
                                                    Semantic Search Available
```

---

## Security & Compliance

### Privacy Measures
- **De-identification**: Regex-based PHI redaction for case documents (names, dates, MRNs)
- **Vector Store Safety**: Only de-identified text embedded in ChromaDB
- **No Real Patient Data**: Designed for synthetic/demo data in PoC phase

### Important Disclaimer
> The de-identification pipeline uses regex pattern matching and is **NOT a validated PHI scrubber**. For production use with real patient data, implement a compliance-grade de-identification pipeline and conduct a privacy review.

### Data Handling
- Raw clinical text is redacted before any processing
- Metadata extraction runs on redacted text for case documents
- Repository drafts are user-managed and opt-in for indexing

---

## Development

### Project Structure
```
medlens-healthcare-platform/
├── app.py                          # Main Streamlit entry point
├── .env                            # Environment variables
├── requirements.txt                # Python dependencies
├── data/                           # SQLite & ChromaDB storage
├── modules/
│   ├── clinical/
│   │   ├── graph.py               # LangGraph workflow
│   │   ├── state.py               # State schema
│   │   ├── templates.py           # LLM prompts
│   │   ├── render.py              # Streamlit UI
│   │   └── nodes/                 # Workflow nodes
│   ├── educational/
│   │   ├── generator.py           # Content generation
│   │   ├── exporter.py            # PDF/PPTX export
│   │   ├── sarvam_client.py       # API client
│   │   └── render.py              # Streamlit UI
│   └── research/
│       ├── pipeline.py            # Orchestrator
│       ├── document_parser.py     # PDF/TXT parsing
│       ├── metadata_extractor.py  # Metadata & PubMed
│       ├── entity_tagger.py       # NER & classification
│       ├── case_indexer.py        # PHI redaction
│       ├── summarizer.py          # LLM summarization
│       ├── db.py                  # SQLite operations
│       ├── sample_data.py         # Synthetic data generator
│       └── render.py              # Streamlit UI
├── shared/
│   └── config.py                  # Centralized configuration
└── uploads/                       # Temporary media storage
```

### Adding a New Specialty Template
Edit `modules/clinical/templates.py`:
```python
NEW_SPECIALTY_TEMPLATE = "You are a [specialty] specialist..."
TEMPLATE_MAP["New Specialty"] = NEW_SPECIALTY_TEMPLATE
```

### Extending the Research Pipeline
1. Add new feature module in `modules/research/`
2. Import and call from `pipeline.py` in `ingest_document()`
3. Update `render.py` to display new outputs

---

## License

This project is proprietary and confidential. Unauthorized copying, distribution, or use is strictly prohibited.

---

## Support

For issues, feature requests, or API key setup assistance, contact the MEDLENS development team.

---

**MEDLENS Healthcare Platform**
*AI-Powered Clinical Intelligence*
