# Learning Notes


## Setup
- Docker Compose runs PostgreSQL with pgvector, so I don't install Postgres myself.
- A venv keeps project libraries separate and must be activated in every new terminal.
- `.env` holds secrets and is in `.gitignore` so it never reaches GitHub.
- Filenames must be exact: `docker_compose.yml` instead of `docker-compose.yml` broke Docker Compose.

## Ingestion and retrieval
- `PyPDFLoader` turns each PDF page into a Document with text and metadata (source, page).
- `RecursiveCharacterTextSplitter` cuts pages into overlapping chunks.
- Chunk size matters: size 100 gave 452 fragments with no context, size 1000 gave 39 readable chunks.
- An embedding turns text into a vector, so search finds meaning rather than keywords.
- pgvector stores those vectors inside PostgreSQL.

## RAG
- RAG = retrieve the nearest chunks, put them in a prompt, tell the LLM to answer only from them.
- The "say I don't know" instruction is what stops made-up answers.
- Sources (filename, page) come from chunk metadata, not from the LLM.
- `filter={"document_id": ...}` limits search to one document.
- Model names get retired. The 404 error message named the replacement.
- Newer Gemini models return a list of blocks, so I extract only the text parts.

## FastAPI and React
- FastAPI generates `/docs`, which I used to test each endpoint before building the UI.
- CORS must be enabled so the React app (port 5173) can call the API (port 8000).
- `useState` holds what the page remembers, and `fetch` calls the API.

## LangGraph
- A graph = state + nodes + edges. Mine is `START -> retrieve -> generate -> END`.
- The checkpointer saves state under a `thread_id`, so the same id means the bot remembers earlier messages.
- `MemorySaver` is in memory only and resets when the server restarts.

## Summary and FAQs
- Summary sends the whole document to the LLM in one prompt. Very long documents would need map-reduce.
- FAQs use `with_structured_output` with a Pydantic model, so the reply has a fixed JSON shape.