from typing import Annotated, TypedDict
from langchain_core.messages import AnyMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

from app.rag import vector_store, llm


class ChatState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]  # history, new ones get appended
    document_id: str
    docs: list


def retrieve(state: ChatState):
    question = state["messages"][-1].content
    docs = vector_store.similarity_search(
        question, k=4, filter={"document_id": state["document_id"]}
    )
    return {"docs": docs}


def generate(state: ChatState):
    context = "\n\n".join(
        f"[Page {d.metadata['page'] + 1}] {d.page_content}" for d in state["docs"]
    )
    system = (
        "Answer using ONLY the context below. "
        "If the answer is not in the context, say \"I don't know based on the document.\"\n\n"
        f"Context:\n{context}"
    )
    # system prompt + whole conversation so far
    result = llm.invoke([("system", system)] + state["messages"])
    content = result.content
    if isinstance(content, list):
        content = "".join(
            b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text"
        )
    return {"messages": [AIMessage(content=content)]}


builder = StateGraph(ChatState)
builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "generate")
builder.add_edge("generate", END)

graph = builder.compile(checkpointer=MemorySaver())