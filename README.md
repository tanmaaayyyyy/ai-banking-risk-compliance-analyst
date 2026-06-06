# AI Banking Risk & Compliance Analyst

A production-grade multi-agent AI system that helps banking employees analyze financial documents, assess risk, and verify regulatory compliance — in seconds instead of hours.

> **Resume centerpiece project** demonstrating: LangGraph · FastAPI · RAG · MCP · PostgreSQL · ChromaDB · React · LoRA Fine-tuning · Cloud deployment

---

## What It Does

A bank employee uploads policies, RBI circulars, and KYC guidelines. They then ask a question:

> *"Can we approve a ₹50 lakh unsecured business loan for this customer?"*

Four specialist AI agents collaborate in sequence:

```
Research Agent → Compliance Agent → Risk Agent → Recommendation Agent
```

Each agent retrieves relevant documents (RAG), applies domain expertise, and passes findings to the next. The final output is a structured recommendation — Approve / Reject / Escalate — with full audit trail.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Agent Orchestration** | LangGraph (StateGraph) |
| **RAG / Retrieval** | LangChain + ChromaDB (pgvector-ready) |
| **LLM** | OpenAI GPT-4o-mini (configurable) |
| **Backend API** | FastAPI + Uvicorn |
| **Database** | SQLite (dev) / PostgreSQL (prod) |
| **MCP Server** | Custom MCP-compatible tools layer (FastAPI) |
| **Frontend** | React 18 + Vite + Tailwind CSS |
| **Fine-tuning** | PEFT LoRA on Qwen2.5 / Llama 3.2 |
| **Deployment** | Docker Compose / Render / Railway |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        React Dashboard                       │
│  Dashboard │ Analyze │ Documents │ Simulator │ History       │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP (REST)
┌────────────────────────▼────────────────────────────────────┐
│                     FastAPI Backend                          │
│  /documents  /query/analyze  /history  /simulator/predict    │
└────┬──────────────────┬──────────────────────┬──────────────┘
     │                  │                      │
┌────▼────┐    ┌────────▼────────┐    ┌────────▼────────┐
│ChromaDB │    │  LangGraph      │    │   PostgreSQL /   │
│(Vector  │◄───│  Agent Graph    │    │    SQLite        │
│  Store) │    │                 │    │  (Queries,       │
└─────────┘    │ [Research]      │    │   Documents,     │
               │ [Compliance]    │    │   Feedback)      │
               │ [Risk]          │    └─────────────────┘
               │ [Recommendation]│
               └────────┬────────┘
                        │ MCP Protocol
               ┌────────▼────────┐
               │   MCP Server    │
               │ search_policy() │
               │ search_reg()    │
               │ lookup_customer │
               │ calculate_risk()│
               └─────────────────┘
```

---

## Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- OpenAI API key

### 1. Clone and configure

```bash
git clone <repo-url>
cd "AI Banking Risk & Compliance Analyst"

# Copy env file
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 2. Install backend

```bash
cd backend
pip install -r requirements.txt
cd ..
```

### 3. Seed the knowledge base

```bash
python seed_documents.py
```

This ingests the sample banking documents (KYC guidelines, loan policy, AML policy) into ChromaDB.

### 4. Start the backend

```bash
$env:PYTHONPATH = "."
python -m uvicorn backend.main:app --reload --port 8000
```

### 5. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

### 6. Open the app

- **UI**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs

---

## Using Docker Compose (full stack)

```bash
cp .env.example .env
# Edit .env and set OPENAI_API_KEY

docker-compose up --build
```

This starts PostgreSQL, FastAPI backend, and the React frontend.

---

## Agent Pipeline

### Agent 1 — Research Agent
Queries ChromaDB with the user's question. Retrieves relevant chunks from uploaded policies and regulations. Synthesizes a structured summary of applicable rules.

### Agent 2 — Compliance Agent
Evaluates KYC completeness, AML flags, RBI regulatory requirements, and internal policy compliance. Outputs: `Compliant | Non-Compliant | Requires Review` + specific issues found.

### Agent 3 — Risk Agent
Calculates credit risk, market risk, operational risk. Outputs a risk score (0–100) and risk level (`Low | Medium | High`) with key contributing factors.

### Agent 4 — Recommendation Agent
Synthesizes all three specialist outputs into a final executive recommendation: `Approve | Reject | Escalate | Pending`. Includes rationale, conditions, and next steps.

---

## MCP Server

The project includes a custom MCP (Model Context Protocol) server exposing five banking tools:

| Tool | Description |
|------|-------------|
| `search_policy` | Semantic search over internal banking policies |
| `search_regulation` | Semantic search over RBI regulations |
| `lookup_customer` | Retrieve customer profile by ID |
| `calculate_risk` | Calculate risk score from financial parameters |
| `search_documents` | Search across all uploaded documents |

Start the MCP server standalone:
```bash
python -m backend.mcp_tools.server
```

---

## Risk Simulator

The `/simulator/predict` endpoint provides instant loan approval prediction without running the full agent pipeline. Useful for quick screening:

```bash
curl -X POST http://localhost:8000/api/v1/simulator/predict \
  -H "Content-Type: application/json" \
  -d '{
    "credit_score": 720,
    "annual_income_lakhs": 20,
    "loan_amount_lakhs": 50,
    "employment_type": "business",
    "years_in_business": 4,
    "kyc_status": "complete",
    "aml_status": "clear"
  }'
```

---

## Fine-Tuning

Generate a synthetic banking compliance Q&A dataset and fine-tune a small model with LoRA:

```bash
# Step 1: Generate dataset
python -m fine_tuning.generate_dataset

# Step 2: Fine-tune (requires GPU for practical speed)
python -m fine_tuning.train --model Qwen/Qwen2.5-1.5B-Instruct --output ./models/banking-lora
```

The dataset includes ~200 curated banking compliance Q&A pairs covering KYC, AML, loan policies, NPA classifications, and RBI guidelines.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/documents/upload` | Upload a PDF/TXT policy document |
| GET | `/api/v1/documents/` | List all documents |
| POST | `/api/v1/query/analyze` | Submit a compliance/risk question |
| GET | `/api/v1/query/{id}` | Get analysis result + agent trace |
| GET | `/api/v1/history/` | Query history |
| POST | `/api/v1/history/feedback` | Submit helpfulness feedback |
| POST | `/api/v1/customers/` | Create a customer profile |
| POST | `/api/v1/simulator/predict` | Instant risk prediction |

Full interactive docs: http://localhost:8000/docs

---

## Resume Bullet Points

> *Developed a multi-agent banking risk and compliance assistant using LangGraph (Research, Compliance, Risk, and Recommendation agents), FastAPI, PostgreSQL, ChromaDB (RAG pipeline), and custom MCP tools. Implemented document retrieval with semantic search over RBI circulars and internal loan policies. Fine-tuned a Qwen2.5-1.5B model on banking compliance Q&A using LoRA/PEFT. Built an observability dashboard showing agent traces, token usage, and retrieved document chunks. Deployed on cloud infrastructure (backend on Render/Railway, frontend on Vercel).*

---

## Project Structure

```
AI Banking Risk & Compliance Analyst/
├── backend/
│   ├── agents/          # LangGraph agent graph + 4 specialist agents
│   ├── rag/             # Document ingestion + ChromaDB retriever
│   ├── mcp_tools/       # MCP server with 5 banking tools
│   ├── api/             # FastAPI routers (documents, query, history, simulator)
│   ├── database/        # SQLAlchemy models + async DB connection
│   ├── config.py        # Pydantic settings
│   └── main.py          # FastAPI app entry point
├── frontend/
│   └── src/
│       ├── pages/       # Dashboard, Analyze, Documents, Customers, Simulator, History
│       └── components/  # Sidebar, AgentTrace, RiskBadge
├── fine_tuning/         # Dataset generation + LoRA training script
├── sample_documents/    # Sample KYC, loan policy, AML documents
├── seed_documents.py    # Knowledge base seeder
├── docker-compose.yml
└── .env.example
```

---

## Cloud Deployment

| Service | Recommended Platform |
|---------|---------------------|
| FastAPI backend | Render (free tier) or Railway |
| PostgreSQL | Supabase or Neon (free tier) |
| ChromaDB | Self-hosted on backend server |
| React frontend | Vercel (free tier) |

See deployment guides in `docs/deployment.md` (coming soon).
