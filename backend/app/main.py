import os
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from app.rag import ingest_pdf, answer_question

app = FastAPI(title="Document Assistant")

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


@app.post("/chat")
def chat(req: ChatRequest):
    return answer_question(req.question, req.document_id)