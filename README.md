# hivemind_learningphase

An AI-powered assistant for chatting with your documents. Upload a PDF, ask questions about it, get answers with page references, and generate a summary or FAQs.

## Features

- **Upload PDFs**: documents are split into chunks, embedded and stored in PostgreSQL (pgvector)
- **Chat with sources**: answers come only from the document, with filename, page and snippet shown under each answer
- **Conversation memory**: follow-up questions like "what accuracy does it get?" work, using LangGraph
- **Summary**: one-click bullet-point summary of the whole document
- **FAQs**: generates question-and-answer pairs as structured JSON

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React (Vite) |
| Database | PostgreSQL with pgvector (Docker) |
| RAG | LangChain (loader, splitter, retriever) |
| Chat workflow | LangGraph |
| LLM and embeddings | Google Gemini |

## How it works

```
Upload PDF -> split into chunks -> embed (Gemini) -> store in pgvector

Question -> LangGraph: retrieve top chunks -> generate answer -> answer + sources
                       (state and history kept per thread_id)
```

1. **Ingestion**: `PyPDFLoader` reads each page, `RecursiveCharacterTextSplitter` cuts it into chunks (1000 characters, 200 overlap). Each chunk is embedded and stored with metadata (`document_id`, `filename`, `page`).
2. **Retrieval**: the question is embedded and the 4 closest chunks are fetched, filtered by `document_id` so only the chosen document is searched.
3. **Generation**: the chunks go into a prompt that tells the LLM to answer only from the context. Sources come from chunk metadata, not from the LLM.
4. **Memory**: a LangGraph graph (`retrieve` then `generate`) keeps message history in its state, saved per `thread_id`.
5. **Summary and FAQs**: the full document text is sent to the LLM. FAQs use structured output with a Pydantic model.

## Project structure

```
hivemind_learningphase/
├── backend/
│   ├── app/
│   │   ├── main.py      # FastAPI endpoints
│   │   ├── rag.py       # ingestion, Q&A, summary, FAQs
│   │   └── graph.py     # LangGraph chat workflow
│   ├── scripts/         # standalone experiments
│   └── requirements.txt
├── frontend/            # React app
└── docker-compose.yml   # PostgreSQL + pgvector
```

## Setup

### Prerequisites
Python 3.11+, Node.js 20+, Docker Desktop, and a free Gemini API key from https://aistudio.google.com/apikey

### 1. Clone
```bash
git clone https://github.com/swarrier19/hivemind_learningphase.git
cd hivemind_learningphase
```

### 2. Start the database
```bash
docker compose up -d
docker compose exec db psql -U postgres -d docassistant -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### 3. Backend
Create `backend/.env`:
```
GOOGLE_API_KEY=your-key-here
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/docassistant
```
Then, on Windows PowerShell:
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
API docs are at http://localhost:8000/docs

### 4. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/documents` | Upload and ingest a PDF |
| POST | `/chat` | Ask a question (`document_id`, `question`, `thread_id`) |
| POST | `/documents/{id}/summary` | Summarise a document |
| POST | `/documents/{id}/faqs` | Generate FAQs |
| GET | `/health` | Health check |

## Design decisions

- **pgvector instead of a separate vector database**: one PostgreSQL instance can hold both app data and embeddings.
- **Chunk size 1000 / overlap 200**: size 100 produced 452 context-less fragments on a 5-page paper, size 1000 produced 39 readable chunks.
- **Metadata filtering**: every search is filtered by `document_id`, which is also the basis for per-user isolation later.
- **LangGraph over a single chain**: explicit state and nodes make it easy to add steps like question rewriting.

