# InsightIQ • 10-day delivery plan

One milestone per working day. Each row defines a verifiable exit condition. Future days are planned scope. Reassess readiness after the final gates.

| Day | Deliverable | Acceptance check |
| --- | --- | --- |
| 1 | Independent Git repository, responsive React/TypeScript/Tailwind workspace, persistent themes, FastAPI connectivity, local setup and tests | Production build passes, health contract and failure handling tested, empty state contains no invented results |
| 2 | CSV and XLSX ingestion with Pandas, isolated dataset IDs and deletion | Validate type, size, decompression and row limits. Test malformed files, duplicate headers and cross-user isolation |
| 3 | Automated profiling and EDA | Verify types, missingness, uniqueness, distributions and summary statistics against fixtures including empty columns |
| 4 | DuckDB query service | Allow one parsed SELECT on authorized tables only. Disable external access and extensions, isolate workers and enforce time, memory and output limits. Test rejected operations |
| 5 | Ollama natural language to SQL | Send minimum schema context, validate model output through day 4 controls, show SQL and handle unavailable models and ambiguous prompts |
| 6 | Interactive Plotly charts and dashboards | Verify chart selection, filtering, saved views and accessible tabular equivalents against query results |
| 7 | Conversational analytics and business insights | Ground answers in result cells, test follow-ups, injection resistance, unsupported claims and session boundaries |
| 8 | Demo mode and end-to-end experience | Include clearly labeled synthetic datasets with known answers, test reset, keyboard navigation, mobile and both themes |
| 9 | Docker and GitHub Actions | Build non-root images, exercise Compose health checks, run tests and dependency scans on PRs, publish versioned images on approved releases |
| 10 | Release review, documentation and deployment gates | Verify authentication, retention, rate limits, logs, recovery and rollback. Document measured performance, architecture, OpenAPI examples and remaining risks before deployment |

## Session handoff

Day 1 implemented locally. API and web tests, production build and live proxy check passed. Browser review remains pending. Before publishing, verify GitHub CLI access as Sohum04 and push only main. Next implementation milestone is day 2. Resume by checking git status and recent commits, running the README checks and reviewing this file. Update this section after each milestone. Never commit customer datasets, credentials or private prompts.
