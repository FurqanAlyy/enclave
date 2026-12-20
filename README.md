# Enclave

A local document intelligence workspace: upload PDFs and images, extract digital text or OCR, classify documents, review fields, search by keyword or meaning, and ask a cited AI assistant. React + TypeScript + Vite + Tailwind; Python + FastAPI; MongoDB Atlas and GridFS. Each account has its own document library.

Choose **Continue as guest** for a private one-hour workspace. Guest conversations stay in the open assistant view. Guest uploads and extracted data are temporary and are cleaned up after expiry, manual session end, or switching to an account. Create an account with an email and password and save the one-time recovery key. Password recovery rotates the key and invalidates earlier sessions. Files and conversations created before accounts were introduced stay unassigned. To bring an old original into your library, sign in and upload it again. Gemini receives selected evidence only when you ask an AI question; ingestion never calls Gemini.

## Quick start

Use **Python 3.11 or 3.12** and **Node.js 22 LTS**. Python 3.14 support varies across ML dependencies. Install Tesseract first (see [Windows and Linux setup](docs/SETUP.md)).

```bash
# From the repository root (Linux)
python3.12 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m spacy download en_core_web_sm
cp backend/.env.example backend/.env
```

Fill in `MONGODB_URI` in `backend/.env`. Set `GEMINI_API_KEY` and `GEMINI_MODEL` to enable generated answers; neither is required for document processing or keyword search. Create the Atlas vector index using [these instructions](docs/SETUP.md#atlas-and-vector-search).

```bash
# Download the embedding model once while internet access is available.
cd backend
python -c "from app.services.embeddings import model; model()"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173**. Swagger: **http://127.0.0.1:8000/docs**. Vite proxies `/api` to FastAPI. Keep the backend to one worker because background processing is deliberately in-process. No frontend secrets are needed.

## Included

- Public product homepage with an interactive sample invoice at `/`. Open `/workspace` for the operational overview.
- Dashboard with live counts, category distribution, recent documents and duplicate counts.
- Single or bulk upload, drag-and-drop, file validation, SHA-256 deduplication and GridFS originals.
- Page-level PDF extraction, OCR for scanned pages/images, weighted classification, regex and spaCy field extraction.
- Original preview, page text, evidence/confidence, field correction, CSV/JSON export, retry and cascading deletion.
- Keyword and Atlas vector search, combined metadata filters and pagination.
- All-library or selected-document chat, persisted conversation history, source links, bounded context, query caching and graceful Gemini failure.
- Explicit database operations for document counts and invoice totals, grouped by currency and excluding ambiguous totals.
- Fictional samples, focused tests, schema/index documentation and a [demo walkthrough](docs/DEMO.md).

## Test and build

```bash
cd backend
python -m pytest -q
# Optional: opt into a REAL isolated database test; uses a random enclave_test_* DB.
MONGODB_TEST_URI='mongodb+srv://...' python -m pytest -m integration -q
cd ../frontend
npm run build
```

Tests use explicit doubles only in test code. The application never substitutes fake database results or simulated AI responses. Integration tests skip when `MONGODB_TEST_URI` is unset; a configured but broken connection fails. See [verification results and limits](docs/VERIFICATION.md).

## How it works

```mermaid
flowchart LR
  UI[React workspace] --> API[FastAPI]
  API --> H[Validate and SHA-256]
  H --> DB[(MongoDB metadata)]
  H --> FS[(GridFS originals)]
  H --> BG[BackgroundTasks]
  BG --> PDF[PyMuPDF per page]
  PDF --> OCR[Tesseract / OpenCV for scans]
  PDF --> TXT[Extracted text]
  OCR --> TXT
  TXT --> RULES[Keywords / regex / spaCy]
  TXT --> EMB[Local MiniLM chunks and embeddings]
  RULES --> DB
  EMB --> VS[(Atlas Vector Search)]
  API --> RET[Keyword + vector retrieval]
  RET --> VS
  RET --> DB
  RET --> BOUND[Bounded evidence and citations]
  BOUND --> GEM[Gemini]
  GEM --> UI
```

More: [architecture and schemas](docs/ARCHITECTURE.md), [setup](docs/SETUP.md), [API guide](docs/API.md).

## Practical limits

BackgroundTasks are not durable. Restarted jobs become Failed with a visible retry action. Reprocessing replaces extracted fields, including manual corrections. Missing spaCy or embeddings yield visible warnings; keyword search remains available after text extraction. Missing Tesseract fails scanned documents clearly. Semantic search requires a ready Atlas index and is eventually consistent after updates.

Classification and extraction confidence values are **heuristics**, not calibrated probabilities. Dates support ISO or US numeric formats; amounts use dot decimals and comma thousands. Addresses are recognized when explicitly labeled. Invoice totals require an explicit currency and total label; mixed currencies are never added together. Counts and totals obey explicit UI scope/filters, not guessed natural-language date constraints. No arbitrary generated database queries are executed.

The current PDF OCR heuristic treats pages with fewer than 40 non-whitespace digital characters as scanned. Scanned image regions on an otherwise text-rich page are not separately OCRed. Individual pages are rendered at bounded resolution; originals are read into memory up to the configured upload size. Extracted searchable document text is capped at 8 million UTF-8 bytes to stay below MongoDB's document-size limit. Full page records remain available.
