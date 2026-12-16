# InsightIQ

A conversational analytics workspace under development. The first milestone connects a responsive React interface to FastAPI, offers light and dark themes, and lets you check API availability. Uploads, analysis, SQL and AI are scheduled in the [ten-day roadmap](DEVELOPMENT_PLAN.md).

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

## Verify

```sh
.venv/bin/python -m pytest -q
cd web
npm test
npm run build
```

For a manual smoke test, reload after toggling the theme, check the page at phone width, then stop and restart the API between connection checks.

## Current architecture

```mermaid
flowchart LR
  UI[React + TypeScript + Tailwind] -->|GET /api/health| Vite[Vite development proxy]
  Vite --> API[FastAPI on loopback]
  UI --> Theme[Browser theme preference]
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
- The browser only saves the theme. Keeping dataset access on the server will allow ownership checks at each request.
- Generated SQL will be treated as untrusted input. Parsing constrains syntax, while worker isolation limits what a valid but expensive query can consume.

This is a local development preview. Keep both servers on loopback. Authentication and deployment safeguards are pending.
