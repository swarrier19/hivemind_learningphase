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