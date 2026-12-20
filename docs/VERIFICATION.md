# Verification record

## December 19, 2026

The React production build passed. All 41 backend tests passed, including isolated MongoDB/GridFS integration, spaCy name extraction, digital PDF extraction, and Tesseract OCR. The OCR run used the Pillow preprocessing path.

All seven supplied files completed processing through FastAPI. The mixed PDF produced a digital first page and an OCR second page. Each scanned receipt yielded 50.00. A scoped invoice calculation returned USD 1,250.00. With Gemini disabled, a contract query returned a reference to the original contract. Semantic search reported its service as unavailable.

Chrome exercised the homepage field selector, upload, duplicate handling, original download, CSV and JSON export, correction, full text, search, scoped count, conversation history, reprocessing, and deletion against loopback test services. All seven main routes fit 320px and 390px viewports without horizontal page overflow.

Live MiniLM embeddings, Atlas Vector Search, and Gemini generation remain unverified. The subsequent account update added private libraries and recovery keys. The full suite passed with 42 tests, including two-user access isolation and session invalidation against MongoDB. Processing still uses in-process jobs.

## Historical run on December 9, 2026

| Check | Result |
|---|---|
| Frontend TypeScript compilation + Vite production build | Passed (`npm run build --prefix frontend`) |
| Backend tests | **37 passed, 4 skipped** |
| File signatures/types/size, duplicate handling and storage rollback | Passed unit tests |
| Classification, regex fields, evidence, chunk overlap/coverage | Passed unit tests |
| Keyword pagination and metadata/vector query construction | Passed with explicit database doubles |
| Bounded Unicode RAG context, citation checks, missing Gemini, database counts | Passed unit tests |
| ASGI API validation, upload scheduling, field corrections, deletion/conflicts | Passed with explicit database doubles |
| Pipeline failure and embedding-unavailable recovery | Passed unit tests |
| Real MongoDB/GridFS/text-index integration | **Skipped**: MONGODB_TEST_URI not configured |
| PyMuPDF digital/mixed extraction | **Skipped**: PyMuPDF not installed here |
| Real Tesseract OCR | **Skipped**: Tesseract executable unavailable |
| Real spaCy name extraction | **Skipped**: spaCy/model unavailable |
| Real MiniLM embeddings and Atlas Vector Search | **Not exercised**: model/dependencies and Atlas credentials/index unavailable |
| Real Gemini generated answers/quota behavior | **Not exercised**: credentials/model unavailable; fallback paths tested |
| Fictional sample PDFs | Generated, rendered with Poppler and visually inspected; digital text checked separately |
| Browser end-to-end walkthrough/responsive visual QA | **Not exercised**: no connected browser available |

The environment has Python 3.14 and restricted outbound networking. Available cached packages were installed into the repository's ignored virtual environment; the full ML/OCR dependency set could not be installed. The complete requirements and recommended Python 3.11/3.12 setup remain in the repository.

The sandbox blocks the Python event-loop cross-thread wakeup mechanism, causing the ordinary HTTP test runner to hang. For the reported run, a temporary external runner added a 10 ms event-loop timer to wake the selector and invoked `pytest -q`. It did not modify application handlers, requests, mocks or assertions. Test code uses standard HTTPX ASGI transport and pytest-anyio; on a normal local machine run `python -m pytest -q` directly. No real Atlas integration is claimed by these mocked HTTP tests.

The frontend build emits nonfatal warnings about ignored `use client` directives in lucide-react. The build completes successfully. Frontend dependencies are lockfile-pinned; the Rollup/esbuild overrides select compatible versions available in the environment's package cache.

## Recheck after local configuration

1. Install every backend dependency, spaCy English data, Tesseract and MiniLM.
2. Run `python -m pytest -q` from backend; PDF/OCR/spaCy tests should now execute.
3. Set a dedicated `MONGODB_TEST_URI` and run `python -m pytest -m integration -q`. The test creates and removes a random `enclave_test_*` database only.
4. Configure the application Atlas database and Vector Search index; follow the demo guide with the actual samples.
5. Configure Gemini and verify a contract answer cites the correct document and page. Also check an unsupported question returns insufficient evidence rather than an invented answer.
6. Confirm the UI on desktop and a narrow mobile viewport. Exercise upload, edit, export, retry, scoped chat and deletion end-to-end.

## Dependency-install follow-up

Frontend dependencies are installed and the production build passes. The cached spaCy package and `en_core_web_sm` model were installed into `backend/.venv`; the model loads and recognizes person entities. `pip check` reports no broken requirements among installed packages. A blank `backend/.env` was created from the example without overwriting existing configuration.

The full requirements installation remains incomplete: PyMuPDF, OpenCV, Sentence Transformers/PyTorch, Tesseract and the MiniLM model are unavailable. Package downloads failed because this execution session cannot resolve pypi.org; system installation directories are not writable. Finish these installations from a normal network-enabled terminal before the document-processing demo.
