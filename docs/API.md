# API reference

The workspace requires a session cookie. Send `X-Enclave-Request: 1` on POST, PATCH, and DELETE requests, including sign-in. The browser frontend supplies this header automatically.

| Method and path | Purpose |
|---|---|
| POST /api/auth/signup | Supply email and password (12–256 characters). Returns an account session and a one-time recovery key. |
| POST /api/auth/signin | Supply email and password to obtain a seven-day session. |
| GET /api/auth/me | Read the signed-in account. |
| GET /api/auth/session | Read the account email or null for a guest. |
| POST /api/auth/signout | Invalidate the current session and clear its cookie. |
| POST /api/auth/recover | Supply email, recovery_key, and a new password. Rotates the key and invalidates previous sessions. |

Use HTTPS in deployments and configure the proxy so FastAPI sees the original HTTPS scheme for secure cookies. Existing ownerless records stay inaccessible through the workspace.


Base: `http://127.0.0.1:8000/api`. Interactive schemas and request validation: `/docs`; machine-readable schema: `/openapi.json`.

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Database and Gemini configuration status (does not bill Gemini) |
| GET | /categories | Supported classification categories |
| POST | /documents/upload | Multipart `files`, one or many, maximum 30; per-file results |
| GET | /documents | q, category, page, page_size |
| GET | /documents/{id} | Metadata, pages, fields and processing job |
| GET | /documents/{id}/status | Current progress/error |
| GET | /documents/{id}/download | Stream original; `inline=true` enables preview |
| DELETE | /documents/{id} | Cascading deletion; 409 while queued/processing |
| POST | /documents/{id}/reprocess | Queue retry; replaces corrected fields |
| PATCH | /documents/{id}/fields/{field_id} | `{ "value": "corrected value" }` |
| GET | /documents/{id}/export | format=json or csv; CSV formula cells escaped |
| POST | /search | Keyword/semantic query with combined filters |
| GET | /stats | Counts, category distribution and recent uploads |
| POST | /chat | Question, conversation ID, scope, filters and operation |
| GET | /chat/{conversation_id} | Most recent 50 stored turns in chronological order |

Search example:

```json
{"query":"payment terms","mode":"semantic","category":"Invoice","date_from":"2026-01-01","amount_min":100,"page":1,"page_size":12}
```

Chat example (omit document_ids to use all documents; an empty array selects none):

```json
{"question":"What are the payment terms?","conversation_id":"demo-1","document_ids":["YOUR_DOCUMENT_OBJECT_ID"],"operation":"answer"}
```

Available operations: `answer`, `count`, `invoice_total`. Filters shared by search/chat: category, name (person or organization), reference, date_from/date_to, amount_min/amount_max, document_ids. Filters combine with AND. Values within a field-kind group are matched as alternatives. Date filters refer to any extracted document date, not upload time. Amounts do not imply currency conversion.

Lists use `{items, total}`; search also returns `bounded`. Errors use `{error: {message, details?}}`. Upload batches return HTTP 201 with per-file `document`, `duplicate` or validation `error` results; inspect every item. Shared database outages use HTTP 503. Model answers include `answer`, `citations`, `mode`, and optional warning/cached flags. Citation page numbers are one-based.
