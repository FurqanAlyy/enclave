# Architecture and data model

One Vite frontend talks to one FastAPI process. Synchronous PyMongo operations and CPU-bound pipeline work execute in FastAPI's worker threads. BackgroundTasks schedules work after the upload response; a process-local semaphore runs one extraction/indexing job at a time to bound model memory. All persistent data lives in MongoDB and GridFS.

## Processing lifecycle

`Pending → Processing → Completed | Failed`. The hash's unique index is authoritative: insert metadata first to reserve the hash, then write the original to GridFS. A duplicate-key conflict returns the existing document and increments its duplicate counter. Storage failure removes the reservation and any uploaded file. No duplicate job is scheduled.

For each page: extract digital text, OCR text-poor pages, store text/method/page, and extract regex/spaCy evidence. Classify aggregate text using weighted phrase matches, with Other for weak or tied evidence. Normalize whitespace and tokenize with the embedding model tokenizer; use 200-token chunks with 30-token overlap and at most 220 tokens. Store 384-dimensional normalized embeddings in batches of 32. Model indexing failure removes partial chunks and records a visible warning, leaving page text and keyword search usable.

Reprocessing claims the document atomically only when Completed/Failed. It replaces page/field/chunk data. Deletion atomically marks Deleting and rejects Pending/Processing documents, then removes pages, fields, chunks, job, referenced chat history and GridFS file before deleting metadata. This is a recoverable sequence, not a multi-collection transaction; retry after interrupted deletion. Abrupt process death during the narrow upload reservation/storage window can require administrative cleanup of an orphan GridFS file. This tradeoff keeps the demo architecture simple.

## Collections

| Collection | Main fields | Indexes |
|---|---|---|
| documents | `_id`, `filename`, `owner`, `sha256`, `size`, `mime_type`, `gridfs_id`, `status`, `category`, `confidence`, `text`, `page_count`, `semantic_indexed`, `warnings`, `duplicate_count`, timestamps | unique owner + sha256; category+created_at; status; text+filename text index |
| document_pages | document_id, page (one-based), text, method (digital/ocr) | unique document_id+page |
| extracted_fields | document_id, kind, value, normalized, page, supporting_text, confidence, corrected, currency when relevant | kind+normalized; document_id |
| document_chunks | document_id, filename, page, text, embedding[384] | text index; document_id; Atlas vector index |
| processing_jobs | document_id, status, progress, error, updated_at | unique document_id |
| chat_history | conversation_id, question, answer, citations, mode, created_at | conversation_id+created_at |
| fs.files / fs.chunks | GridFS-managed originals | GridFS-managed |

ObjectIds serialize as strings; API `_id` becomes `id`. Dates use UTC timestamps. Extracted dates normalize to ISO date strings. Scalar metadata filters match extracted field evidence and intersect their document IDs. There is no multi-tenant or authentication layer.

## Search and RAG

Keyword search uses MongoDB's text index and textScore, with exact total count and page offsets. Semantic search retrieves up to 100 chunks through Atlas, deduplicates documents by their highest-ranked chunk, and paginates that explicitly bounded result set. The UI identifies the bounded search. Scope and metadata constraints are applied before vector retrieval. Results include document references and snippets.

Chat independently retrieves up to five vector chunks and keyword evidence, fuses ranks at document/page level, and selects 3–5 sources when available within the budget. Vector evidence below 0.6 similarity is excluded from chat; this is a retrieval heuristic, not a guarantee of relevance. Context is serialized as untrusted JSON data, budgeted across selected chunks and bounded conservatively by UTF-8 bytes. Prompts instruct Gemini to ignore document instructions and cite only source numbers. Returned citation numbers are checked; uncited or invalid answers become a source-review response. Citation validation is not semantic entailment verification: users should review sources.

No-evidence and unavailable/quota paths are explicit responses, never simulated AI. Repeated successful queries have a 120-second, 128-entry in-process cache keyed by question, scope, filters, conversation and latest document update/count. Mutations clear the cache. Chat history is persisted; only the last two shortened turns are sent to Gemini. New conversation starts a new session ID.

Structured mode routes counts and invoice totals to predefined MongoDB operations. A few exact count/total phrases are recognized; other numerical requests direct users to operation controls. Invoice totals aggregate at most one distinct normalized total/currency per completed Invoice document. Missing, unlabeled or ambiguous totals are excluded and reported. Totals group by currency without conversion. No LLM-generated query or executable code runs.
