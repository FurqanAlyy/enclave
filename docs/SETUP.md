# Installation and configuration

## Linux

Install Python 3.11/3.12, Node 22 and Tesseract with English language data. On Debian/Ubuntu:

```bash
sudo apt update
sudo apt install python3-venv tesseract-ocr tesseract-ocr-eng
python3 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
python -m spacy download en_core_web_sm
tesseract --version
cp backend/.env.example backend/.env
```

Use a Python 3.11/3.12 executable if your distribution defaults to a newer unsupported ML runtime. OpenCV uses the headless wheel. If its module is unavailable, OCR preprocesses grayscale images with Pillow.

## Windows (PowerShell)

Install Python 3.12 and Node 22. Install a Windows Tesseract build from the provider linked in the [Tesseract installation documentation](https://tesseract-ocr.github.io/tessdoc/Installation.html). Add the directory containing `tesseract.exe` (often `C:\Program Files\Tesseract-OCR`) to PATH, then open a new terminal.

```powershell
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
python -m spacy download en_core_web_sm
Copy-Item backend\.env.example backend\.env
tesseract --version
```

If activation is blocked, use `backend\.venv\Scripts\python.exe` directly instead of changing machine-wide execution policies.

## Atlas and Vector Search

1. Create an Atlas deployment that supports Vector Search. Create a database user with read/write access to `docuvault`.
2. Allow your development machine's current IP in Atlas Network Access. Copy the Python driver URI; URL-encode special characters in the password.
3. Set `MONGODB_URI` and `MONGODB_DB_NAME=docuvault` in `backend/.env`.
4. Start FastAPI once. It creates the regular unique, text and metadata indexes. The `document_chunks` collection exists after index initialization, even before the first upload.
5. In Atlas, navigate to the deployment's Search / Vector Search indexes, create a **Vector Search** index using the JSON editor, select database `docuvault`, collection `document_chunks`, and name it `document_vector_index`.
6. Paste [vector-index.json](vector-index.json). The `embedding` vector has **384 dimensions**, cosine similarity. `document_id` is a filter field containing BSON ObjectIds.
7. Wait for index status **Ready**. Upload a sample and wait for processing. Index updates can lag behind database writes; retry a semantic search after a short interval.

The application filters candidate document IDs through ordinary MongoDB queries, then applies those IDs as vector pre-filters. No separate vector store or automatic paid embedding service is used.

References: [MongoDB vector index definition](https://www.mongodb.com/docs/vector-search/indexes/vector-search-type/), [vector aggregation stage](https://www.mongodb.com/docs/manual/reference/operator/aggregation/vectorsearch/).

## Models and Gemini

```bash
cd backend
python -m spacy download en_core_web_sm
python -c "from app.services.embeddings import model; print(model().get_sentence_embedding_dimension())"
```

The last command downloads MiniLM on first use and should print `384`. The model is cached locally. It must be available before an offline demo. Changing the embedding model requires a compatible 384-dimensional model, complete reprocessing and index review.

Create a Gemini API key in Google AI Studio. Choose a currently available text-generation model for your account and set its model ID in `GEMINI_MODEL`. The app uses the documented `generateContent` REST endpoint; it does not place keys in browser code. See [Gemini generateContent documentation](https://ai.google.dev/api/generate-content). Models, quotas and availability are account-dependent; no model ID is hardcoded.

```env
MONGODB_URI=mongodb+srv://USER:URL_ENCODED_PASSWORD@YOUR_CLUSTER/
MONGODB_DB_NAME=docuvault
GEMINI_API_KEY=YOUR_KEY
GEMINI_MODEL=YOUR_AVAILABLE_MODEL_ID
EMBEDDING_MODEL=all-MiniLM-L6-v2
VECTOR_INDEX_NAME=document_vector_index
MAX_FILE_SIZE_MB=50
RAG_TOP_K=5
RAG_CONTEXT_TOKEN_BUDGET=2000
```

Process environment variables override `.env`. Restart FastAPI after edits. Never commit credentials. Top K is constrained to 3–5. Context budget is 256–8000; the implementation uses a deliberately conservative UTF-8 byte allowance as an upper bound for context token use, including serialized source labels. This can use fewer model tokens than the configured limit. The question is bounded to 2000 characters, history to two short turns, output to 600 tokens.

## Run

```bash
# Terminal 1, backend virtual environment active
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
# Terminal 2
cd frontend
npm install
npm run dev
```

Use one backend worker. Do not expose either service publicly. Avoid `--reload` during a live processing demo: reload interrupts in-process background jobs. The frontend development proxy is the simplest local deployment. A frontend production build is available with `npm run build`; `vite preview` is for inspecting the built UI, not a separate public deployment recipe.

## Troubleshooting

- **Database offline:** check URI, password escaping, Atlas IP list, cluster state and DNS. Restart after setup so indexes initialize.
- **Failed OCR:** confirm `tesseract --version`, English trained data and OpenCV are installed. Try the included scan; reprocess after fixing setup.
- **Missing person/organization fields:** install `en_core_web_sm` and reprocess. Regex fields can still be extracted without the model.
- **Semantic indexing warning:** pre-download MiniLM; check installed sentence-transformers/PyTorch support. Reprocess the document.
- **Semantic search 503:** check the Atlas index name, dimension, filter field and Ready status.
- **Gemini unavailable/quota:** review server configuration or retry after quota resets. Processing, metadata and keyword search do not depend on Gemini.
- **Interrupted job:** restart marks Pending/Processing as Failed. Reprocess explicitly; originals remain stored.
- **Deletion interrupted:** retry deleting a document in Deleting state; cascading cleanup is idempotent.
