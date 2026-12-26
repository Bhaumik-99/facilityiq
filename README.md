# FacilityIQ

**AI-Powered Facilities Operations & Business Review Automation Platform**

- **Live Web App (Vercel):** https://facilityiq-plum.vercel.app/
- **Live API Docs (Render):** https://facilityiq-7sm7.onrender.com/docs

FacilityIQ consolidates fragmented commercial real estate (CRE) operational data—maintenance records, tenant complaints, vendor logs, utility readings, and engineering inspection PDFs—into a single deterministic analytics engine, an evidence-backed tool-calling Operations Assistant, an automated escalation queue, and a human-in-the-loop Monthly/Quarterly Business Review (MBR/QBR) generator exporting executive **PPTX** and **PDF** reports.

Built for Integrated Facilities Management (IFM) portfolios with a strict architectural boundary: **all financial, SLA, variance, and trend KPIs are computed deterministically in Python/Pandas**, while the assistant orchestrates database and retrieval tools rather than fabricating numerical answers.

---

## Key Capabilities

| Module | Functionality |
| --- | --- |
| **Operations Overview & QBR Benchmarking** | Portfolio and site-level KPIs (complaints, SLA compliance, avg resolution time, OpEx vs budget, energy intensity), 6-month trend charts, discipline variance tables, property health matrix, vendor SLA governance scorecard, and Q4 vs Q3 quarterly comparison. |
| **Data Ingestion & Validation** | Multi-file `.xlsx`, `.xls`, `.csv`, and `.pdf` upload with automatic schema classification, deduplication, missing-field detection, negative-amount rejection, deterministic SLA flag reconciliation, row-level audit reports, and stage-then-commit persistence. |
| **Operations Assistant (Tool-Calling + RAG)** | Natural-language operational analysis backed by 6 deterministic Python/SQL tools and TF-IDF retrieval over ingested PDF RCAs and governance minutes. Every response exposes cited ticket/invoice/document evidence and an inspectable tool-execution trace with per-tool latencies. |
| **MBR & QBR Automation** | Generates structured Monthly Business Reviews and Quarterly Business Reviews from live database snapshots, supports inline narrative editing, and exports board-ready **PowerPoint (`.pptx`)** decks and **PDF (`.pdf`)** reports with embedded high-DPI charts. |
| **Human-in-the-Loop Approval Workflow** | Manager governance states (`Draft` → `In Review` → `Changes Requested` / `Approved`) with reviewer identity, review notes, and approval timestamps stamped directly onto exported decks and PDFs. |
| **Workflow Automation & Alerts** | Deterministic rule engine evaluating overdue critical/high work orders, SLA breach thresholds, category OpEx spikes, single-invoice outliers, and vendor SLA shortfalls with `Acknowledge`, `Escalate`, and `Resolve` actions. |

---

## System Architecture

```mermaid
flowchart LR
    subgraph Sources["Operational Inputs"]
        XLS["Excel / CSV<br/>Complaints, OpEx, Energy"]
        PDF["PDF Reports<br/>RCAs, Vendor Audits"]
    end

    subgraph Backend["FastAPI Backend (Render / Docker)"]
        ING["Ingestion & Validation Engine<br/>(Pandas + pypdf)"]
        DB[("PostgreSQL / SQLite<br/>SQLAlchemy ORM")]
        KPI["Deterministic Analytics<br/>MoM / Budget / QBR"]
        RAG["Operational Document RAG<br/>(TF-IDF Cosine Search)"]
        AGENT["Operations Assistant<br/>OpenAI Tool-Calling /<br/>Deterministic Orchestrator"]
        RULES["Workflow Alert Rules<br/>SLA & Cost Anomalies"]
        RPT["Report Engine<br/>python-pptx + ReportLab + Matplotlib"]
    end

    subgraph Frontend["React + TypeScript App (Vercel)"]
        UI["Operations Overview · Ingestion<br/>Assistant · MBR/QBR · Alerts"]
    end

    XLS --> ING
    PDF --> ING
    ING -->|Validated Clean Rows| DB
    DB --> KPI
    DB --> RAG
    DB --> RULES
    KPI --> AGENT
    RAG --> AGENT
    KPI --> RPT
    UI <-->|REST / JSON + Binary Exports| Backend
```

### Why Deterministic Calculations Matter
In commercial real estate operations, an LLM estimating a 1% variance error or miscounting SLA breaches breaks executive trust. FacilityIQ separates concerns cleanly:
1. **Python/Pandas** executes all aggregations, budget variances, MoM deltas, QoQ bridges, and SLA calculations directly against normalized database tables.
2. **The Operations Assistant** selects tools (`get_monthly_kpis`, `get_breached_and_open_tickets`, `get_expense_analysis`, `get_vendor_performance`, `compare_quarters`, `search_operational_notes`), inspects the returned JSON, and presents concise findings with verifiable citations.
3. **Resilient Execution**: If `OPENAI_API_KEY` is configured, live LLM tool-calling synthesizes responses over tool outputs. When no external key is set, the built-in deterministic orchestrator runs the exact same Python tools natively so deployments work reliably out of the box.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons |
| **Backend API** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2 |
| **Data Processing & Validation** | Pandas, OpenPyXL, NumPy, pypdf |
| **Database & ORM** | SQLAlchemy 2.0 (PostgreSQL via `psycopg2-binary` in production; SQLite for zero-config local/free-tier runs) |
| **Report Generation** | `python-pptx`, `ReportLab`, `Matplotlib` |
| **Deployment** | Vercel (Frontend), Render (Backend), Docker & Docker Compose |

---

## End-to-End Demo Walkthrough

FacilityIQ ships pre-seeded with 6 months (**Jul 2025 – Dec 2025**) of realistic multi-site APAC commercial portfolio data across four properties (*Marina Bay Tower*, *One Raffles Place*, *Cyberjaya Tech Hub*, *BGC Corporate Plaza*), plus a downloadable **January 2026 3-file sample Excel pack** containing deliberate data-quality defects.

1. **Inspect Baseline Portfolio (`2025-12`)**
   - Open **Operations Overview** to review December KPIs (`142` complaints, `118` resolved, `24` open, `12` SLA breaches, `$200,000` maintenance OpEx, `+8.4%` MoM), vendor SLA governance, and switch to **QBR Comparison (`2025-Q4 vs 2025-Q3`)**.
2. **Ingest & Validate Multi-File Excel Uploads**
   - Navigate to **Data Ingestion** and download the 3 sample January 2026 workbooks (`complaints`, `expenses`, `energy`).
   - Upload all 3 files simultaneously. Inspect the row-level validation audit catching a duplicate ticket ID, a missing vendor, an SLA flag mismatch, and a negative invoice error.
   - Click **Approve & Commit** on each batch. Clean rows are persisted, workflow alerts trigger automatically, and `2026-01` appears in the global period selector.
3. **Query the Operations Assistant**
   - Open **Operations Assistant** and run *"What were the major operational issues this month?"* or *"Compare Q4 2025 vs Q3 2025 operational performance."*
   - Expand **Tool Execution Trace** to inspect the exact Python tools invoked, arguments passed, latency in milliseconds, and cited work orders/invoices/PDF RCAs.
4. **Generate, Approve & Export an MBR / QBR**
   - Open **MBR / QBR Reviews**, generate a new MBR or QBR, edit executive commentary inline, record reviewer sign-off, click **Approve Final Report**, and download the live **PPTX** presentation or **PDF** executive report.

---

## Project Structure

```text
facilityiq/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI entrypoint, CORS, startup seeding
│   │   ├── config.py               # Environment settings (DB, CORS, optional LLM keys)
│   │   ├── database.py             # SQLAlchemy engine & session factory
│   │   ├── models.py               # ORM schema (Complaints, Expenses, Energy, Vendors, Reviews, Alerts, Batches, Docs)
│   │   ├── seed.py                 # Deterministic 6-month APAC CRE synthetic dataset
│   │   ├── routers/                # dashboard, ingestion, agent, reviews, alerts
│   │   └── services/               # analytics, ingestion, rag, agent, workflows, reports, sample_files
│   ├── tests/
│   │   └── test_e2e.py             # End-to-end API, ingestion, agent & PPTX/PDF binary verification
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/client.ts           # Typed API client
│   │   ├── components/             # Layout, KpiCard, StatusBadge
│   │   ├── pages/                  # DashboardPage, IngestionPage, AgentPage, ReviewsPage, AlertsPage
│   │   ├── types/index.ts          # Domain TypeScript interfaces
│   │   ├── App.tsx
│   │   └── index.css
│   ├── vercel.json                 # SPA rewrites for Vercel
│   ├── package.json
│   └── .env.example
├── render.yaml                     # Render Blueprint specification
├── docker-compose.yml              # Local full-stack container setup
└── README.md
```

---

## API Reference

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/dashboard/summary?period=2025-12&site=All+Sites` | Deterministic monthly KPIs, trends, variance, vendor scorecard, site matrix |
| `GET` | `/api/dashboard/qbr?current_quarter=2025-Q4&previous_quarter=2025-Q3` | Quarterly comparison KPIs and discipline cost bridge |
| `POST` | `/api/ingestion/upload` | Multi-file `.xlsx`/`.csv`/`.pdf` upload & validation staging |
| `POST` | `/api/ingestion/batches/{batch_id}/commit` | Commit validated rows to database & run alert rules |
| `GET` | `/api/ingestion/samples/{complaints\|expenses\|energy}` | Download sample January 2026 `.xlsx` test files |
| `POST` | `/api/agent/query` | Run Operations Assistant with deterministic tools + RAG trace |
| `GET` | `/api/reviews` | List generated MBR and QBR business reviews |
| `POST` | `/api/reviews/generate` | Generate a new MBR or QBR draft from live metrics |
| `PATCH` | `/api/reviews/{review_id}` | Save edited executive summary, findings, and recommended actions |
| `POST` | `/api/reviews/{review_id}/decision` | Update approval status (`In Review`, `Changes Requested`, `Approved`) |
| `GET` | `/api/reviews/{review_id}/export/pptx` | Download generated PowerPoint deck (`.pptx`) |
| `GET` | `/api/reviews/{review_id}/export/pdf` | Download generated executive PDF report (`.pdf`) |
| `GET` | `/api/alerts` | List active workflow alerts |
| `POST` | `/api/alerts/scan?period=2025-12` | Trigger deterministic anomaly & SLA alert rule scan |
| `PATCH` | `/api/alerts/{alert_id}` | Transition alert (`Acknowledged`, `Escalated`, `Resolved`) |
| `POST` | `/api/admin/reset-demo` | Restore initial baseline dataset |

Interactive OpenAPI documentation is available at `/docs` when the backend is running.

---

## Local Development

### Prerequisites
- Python **3.12+**
- Node.js **20+** and npm

### 1. Start the Backend (FastAPI)

```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

> If port `8000` is occupied, run on another port (e.g., `--port 8001`) and set `VITE_PROXY_TARGET=http://127.0.0.1:8001` before starting Vite.

### 2. Start the Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` requests to the local FastAPI server automatically.

### 3. Run End-to-End Verification

```bash
# Backend end-to-end test suite (KPIs, 3-file ingestion, agent, MBR/QBR PPTX & PDF exports)
cd backend
PYTHONPATH=. python tests/test_e2e.py

# Frontend TypeScript check & production bundle
cd frontend
npm run build
```

### 4. Run with Docker Compose

```bash
docker compose up --build
```

---

## Deployment (Render + Vercel)

### Backend on Render
1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint** and connect the repository. [`render.yaml`](./render.yaml) provisions `facilityiq-api` automatically (`rootDir: backend`, `healthCheckPath: /api/health`).
3. Configure optional environment variables in Render:
   - `DATABASE_URL` — Connect a Render PostgreSQL instance (or leave the default SQLite path for zero-cost demo hosting).
   - `CORS_ORIGINS` — Comma-separated custom domains (all `https://*.vercel.app` origins are already permitted).
   - `OPENAI_API_KEY` — Optional; enables live OpenAI function-calling over the Python tools. Without it, the deterministic tool orchestrator runs natively.
4. Copy the deployed API base URL (e.g., `https://facilityiq-api.onrender.com`).

### Frontend on Vercel
1. Import the same repository in Vercel.
2. Set **Root Directory** to `frontend` (Framework Preset: `Vite`, Build Command: `npm run build`, Output Directory: `dist`).
3. Add the environment variable:
   - `VITE_API_BASE_URL` = `https://facilityiq-api.onrender.com`
4. Deploy. [`frontend/vercel.json`](./frontend/vercel.json) handles client-side SPA rewrites automatically.

---

## Synthetic Data Notice

All facility metrics, work orders, vendor records, utility figures, and inspection briefs included in the baseline seed and sample Excel files are **synthetic illustrative data** created for demonstration purposes and do not represent actual client or JLL records.
