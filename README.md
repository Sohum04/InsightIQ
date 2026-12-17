# InsightIQ

A conversational analytics workspace under development. Import CSV and XLSX files, explore column distributions and manage temporary datasets in a responsive workspace with light and dark themes. SQL and AI are scheduled in the [ten-day roadmap](DEVELOPMENT_PLAN.md).

## Run locally

Use Python 3.12 and Node 22.13+ with npm. Run from the repository root in two terminals. No credentials, model or dataset are required.

### API

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r api/requirements.txt
.venv/bin/python -m uvicorn api.main:app --reload
```

### Web

```sh
cd web
npm ci
npm run dev -- --host 127.0.0.1
```

Open the URL printed by Vite, normally [localhost on port 5173](http://127.0.0.1:5173). If the API is unavailable, confirm the server is listening on port 8000 and select **Check again**. The connection check times out after five seconds.

[Swagger UI](http://127.0.0.1:8000/docs) · [OpenAPI schema](http://127.0.0.1:8000/openapi.json)

## Import and manage datasets

Choose or drop one file in **Datasets**. Use UTF-8 comma-delimited CSV or an unencrypted XLSX workbook. The first worksheet is read with cached formula values only. The first nonempty row must contain unique, nonblank headers (up to 128 characters). CSV values stay as text to preserve identifiers such as 001. Type inference runs on a separate copy during profiling.

- Limits per import include 5 MiB uploaded, 20 MiB expanded XLSX, 256 archive entries, 50,000 data rows, 200 columns and 500,000 data cells. Text is limited to 32,767 characters per cell and 8 million total.
- Preview shows up to five rows, twelve columns and 160 characters per value. Select a filename to switch datasets. **Remove** deletes the server copy after confirmation. The original file stays on your device.
- One server process keeps up to ten datasets per session, 64 overall and 128 MiB of estimated DataFrame memory. Imports expire one hour after creation and are purged on the next dataset operation. Restarting the server clears all imports. Refresh to update a stale preview.
- The browser stores a random bearer key in session storage. Anyone with that key can access that workspace. Duplicated tabs may share a key. Closing a tab can lose access before server expiry. This local preview has no account authentication or isolated parser workers. Use trusted, non-sensitive files.

### Explore a dataset

After upload, scroll below the preview to **Data profile**. Select any column to see its distribution. The profile uses every imported row, including those beyond the preview.

- Missing counts include nulls, empty strings and whitespace-only cells. Literal text such as `NA` remains a value. Duplicate rows count repeats after the first occurrence, comparing trimmed cells before type inference.
- Distinct counts exclude missing cells. Boolean case and equivalent numeric representations are combined. Columns with padded numbers, long integer strings or common identifier headers such as `customer_id` stay text. Mixed values also fall back to text.
- Numeric summaries include minimum, median, mean, maximum and sample standard deviation when at least two values exist. Up to five distinct numbers are shown individually. More values use five equal-width intervals.
- ISO dates and local date-times show earliest and latest values. Non-numeric distributions show up to five frequent values with labels limited to 100 characters. Bar percentages use present values as the denominator, so the displayed categories may add up to less than 100%.

### Dataset API

Use the same random bearer key for each request. In Swagger UI, use **Authorize** with a freshly generated key (32–128 characters). Keep it private.

| Method | Route | Result |
| --- | --- | --- |
| POST | `/api/datasets` | Send multipart field `file` for a 201 response with ID, dimensions, headers and preview |
| GET | `/api/datasets` | List this session’s active imports |
| GET | `/api/datasets/{dataset_id}/profile` | Return session-scoped quality counts, inferred types, summaries and distributions |
| DELETE | `/api/datasets/{dataset_id}` | Return 204 on removal or 404 for an unknown or inaccessible dataset |

## Verify

```sh
.venv/bin/python -m pytest -q
cd web
npm test
npm run build
```

With Chrome installed and both services running on ports 8000 and 5173, run `npm run test:browser` from `web` for a synthetic CSV lifecycle test. For a manual smoke test, reload after toggling the theme, check the page at phone width, then stop and restart the API between connection checks.

## Current architecture

```mermaid
flowchart LR
  UI[React + TypeScript + Tailwind] -->|/api| Vite[Vite development proxy]
  Vite --> API[FastAPI on loopback]
  API --> Import[Validate CSV or XLSX] --> Frames[Session-scoped Pandas frames]
  Frames --> Profile[Read-only column summaries] --> UI
  UI --> Theme[Theme and session key]
```

## Planned analytics flow

```mermaid
flowchart LR
  Upload[CSV or XLSX] --> Validate[Validate and isolate] --> Pandas[Pandas profile]
  Pandas --> Tables[Scoped tables]
  Question --> Model[Ollama] --> Gate[Validate SQL and permissions]
  Gate --> Worker[Restricted DuckDB worker]
  Tables --> Worker
  Worker --> Results[Bounded results] --> Plotly
  Results --> Insights[Grounded explanations]
```

## Design decisions for interviews

- A relative API path keeps development requests same-origin without permissive CORS. Deployment will need an equivalent reverse proxy and a configurable documentation link.
- The health response identifies the service so an unrelated HTTP 200 cannot mark the workspace connected. Liveness says nothing about future model readiness.
- The server checks the hashed session key before listing or removing datasets. Random IDs identify datasets independently of filenames. Returning identical 404 responses for inaccessible and missing IDs avoids disclosing other sessions’ dataset membership.
- Generated SQL will be treated as untrusted input. Parsing constrains syntax, while worker isolation limits what a valid but expensive query can consume.

This is a local development preview. Keep both servers on loopback. Authentication and deployment safeguards are pending.
