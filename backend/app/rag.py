import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_postgres import PGVector
from pydantic import BaseModel

load_dotenv()

embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vector_store = PGVector(
    embeddings=embeddings,
    collection_name="documents",
    connection=os.environ["DATABASE_URL"],
)
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")


def ingest_pdf(path: str, document_id: str, filename: str) -> int:
    """Load a PDF, split it, and store the chunks in pgvector."""
    pages = PyPDFLoader(path).load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = splitter.split_documents(pages)
    for c in chunks:
        c.metadata["document_id"] = document_id
        c.metadata["filename"] = filename
    vector_store.add_documents(chunks)
    return len(chunks)

def answer_question(question: str, document_id: str, k: int = 4) -> dict:
    """Retrieve chunks from one document and ask the LLM to answer from them."""
    # filter so we only search inside the chosen document
    docs = vector_store.similarity_search(
        question, k=k, filter={"document_id": document_id}
    )
    if not docs:
        return {"answer": "No content found for this document.", "sources": []}

    context = "\n\n".join(
        f"[Page {d.metadata['page'] + 1}] {d.page_content}" for d in docs
    )
    prompt = f"""Answer the question using ONLY the context below.
If the answer is not in the context, say "I don't know based on the document."

Context:
{context}

Question: {question}"""

    result = llm.invoke(prompt)
    content = result.content
    if isinstance(content, list):
        content = "".join(
            b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text"
        )

    sources = [
        {
            "filename": d.metadata["filename"],
            "page": d.metadata["page"] + 1,
            "snippet": d.page_content[:200],
        }
        for d in docs
    ]
    return {"answer": content, "sources": sources}

def summarize_document(path: str) -> str:
    """Read the whole PDF and ask the LLM for a summary."""
    pages = PyPDFLoader(path).load()
    full_text = "\n\n".join(p.page_content for p in pages)

    prompt = f"""Summarise the document below in 5-7 clear bullet points.
Use only the information in the document.

Document:
{full_text}"""

    result = llm.invoke(prompt)
    content = result.content
    if isinstance(content, list):
        content = "".join(
            b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text"
        )
    return content

class FAQ(BaseModel):
    question: str
    answer: str


class FAQList(BaseModel):
    faqs: list[FAQ]


def generate_faqs(path: str) -> list[dict]:
    """Read the whole PDF and ask the LLM for FAQs in a fixed structure."""
    pages = PyPDFLoader(path).load()
    full_text = "\n\n".join(p.page_content for p in pages)

    structured_llm = llm.with_structured_output(FAQList)
    result = structured_llm.invoke(
        f"""Write 5 frequently asked questions with short answers about the document below.
Use only the information in the document.

Document:
{full_text}"""
    )
    return [f.model_dump() for f in result.faqs]