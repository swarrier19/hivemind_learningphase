from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 1. LOAD: one Document per PDF page
loader = PyPDFLoader("sample_docs/test.pdf")
pages = loader.load()
print(f"Loaded {len(pages)} pages")
print("Metadata of page 1:", pages[0].metadata)

# 2. SPLIT: break pages into overlapping chunks
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
chunks = splitter.split_documents(pages)
print(f"Created {len(chunks)} chunks")

# 3. INSPECT: look at the first 3 chunks
for c in chunks[:3]:
    print("\n--- chunk ---")
    print("page:", c.metadata.get("page"), "| length:", len(c.page_content))
    print(c.page_content)

import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_postgres import PGVector

load_dotenv()

# 4. EMBED: turns text into vectors (lists of numbers)
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

# 5. STORE: pgvector is the vector database inside Postgres
vector_store = PGVector(
    embeddings=embeddings,
    collection_name="documents",
    connection=os.environ["DATABASE_URL"],
)

for c in chunks:
    c.metadata["document_id"] = "test-doc-1"
    c.metadata["filename"] = "test.pdf"

vector_store.add_documents(chunks)
print("Stored chunks in pgvector")

# 6. RETRIEVE: the core of RAG
results = vector_store.similarity_search("How does StreamMark detect deepfakes?", k=3)
for r in results:
    print("\n--- match (page", r.metadata.get("page"), ") ---")
    print(r.page_content[:300])