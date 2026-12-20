import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_postgres import PGVector

load_dotenv()

embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vector_store = PGVector(
    embeddings=embeddings,
    collection_name="documents",
    connection=os.environ["DATABASE_URL"],
)
llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash")

question = "How does StreamMark detect deepfakes?"

# 1. RETRIEVE: find the closest chunks
docs = vector_store.similarity_search(question, k=4)
context = "\n\n".join(
    f"[Page {d.metadata['page'] + 1}] {d.page_content}" for d in docs
)

# 2. PROMPT: tell the LLM to use only the context
prompt = f"""Answer the question using ONLY the context below.
If the answer is not in the context, say "I don't know based on the document."

Context:
{context}

Question: {question}"""

# 3. GENERATE
answer = llm.invoke(prompt)
content = answer.content
if isinstance(content, list):
    content = "".join(b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text")
print(content)

print("\nSources:")
for d in docs:
    print("-", d.metadata["filename"], "page", d.metadata["page"] + 1)