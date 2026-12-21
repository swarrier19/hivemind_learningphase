import os
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.rag import ingest_pdf, answer_question, summarize_document, generate_faqs
from app.graph import graph

app = FastAPI(title="Document Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    document_id = str(uuid.uuid4())
    path = os.path.join(UPLOAD_DIR, f"{document_id}.pdf")

    # save the uploaded file to disk
    with open(path, "wb") as f:
        f.write(await file.read())

    # load, split, embed and store it
    num_chunks = ingest_pdf(path, document_id, file.filename)

    return {
        "document_id": document_id,
        "filename": file.filename,
        "chunks": num_chunks,
    }


class ChatRequest(BaseModel):
    document_id: str
    question: str
    thread_id: str = "default"


@app.post("/chat")
def chat(req: ChatRequest):
    result = graph.invoke(
        {
            "messages": [("user", req.question)],
            "document_id": req.document_id,
        },
        config={"configurable": {"thread_id": req.thread_id}},
    )
    sources = [
        {
            "filename": d.metadata["filename"],
            "page": d.metadata["page"] + 1,
            "snippet": d.page_content[:200],
        }
        for d in result["docs"]
    ]
    return {"answer": result["messages"][-1].content, "sources": sources}

@app.post("/documents/{document_id}/summary")
def summary(document_id: str):
    path = os.path.join(UPLOAD_DIR, f"{document_id}.pdf")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"summary": summarize_document(path)}

@app.post("/documents/{document_id}/faqs")
def faqs(document_id: str):
    path = os.path.join(UPLOAD_DIR, f"{document_id}.pdf")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"faqs": generate_faqs(path)}