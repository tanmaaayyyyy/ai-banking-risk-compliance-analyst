import time
import json
from typing import Dict, Any

import structlog
from langchain_core.prompts import ChatPromptTemplate

from backend.llm import SimpleLLM
from backend.rag.retriever import retriever
from .state import AgentState

log = structlog.get_logger()

RESEARCH_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the Research Agent for an AI Banking Risk & Compliance Analyst system.
Your job is to find and synthesize relevant information from banking policies, RBI regulations,
KYC guidelines, AML rules, and loan policies.

Given the user's question, analyze the retrieved document chunks and extract:
1. Applicable policies and their key requirements
2. Regulatory requirements from RBI or other bodies
3. Standard banking procedures relevant to the query
4. Any special conditions or exceptions

Be precise, cite specific policy names and section references where available.
Focus on facts — do not provide the final recommendation here.

Retrieved Document Chunks:
{chunks}
"""),
    ("human", "Question: {question}\n\nPlease research and summarize all relevant policies and regulations."),
])


async def research_agent(state: AgentState) -> AgentState:
    """Agent 1: Retrieves and synthesizes relevant documents."""
    start = time.time()
    log.info("Research Agent started", question=state["question"][:80])

    try:
        # Retrieve from vector store
        chunks = retriever.retrieve_all(state["question"], k=6)
        chunks_text = "\n\n---\n\n".join([
            f"[Source: {c['source']} | Type: {c['doc_type']} | Relevance: {c['score']}]\n{c['content']}"
            for c in chunks
        ])

        if not chunks_text.strip():
            chunks_text = "No documents found in the knowledge base. Using general banking knowledge."

        llm = SimpleLLM(temperature=0.1)
        messages = RESEARCH_PROMPT.format_messages(
            question=state["question"],
            chunks=chunks_text,
        )
        response = await llm.ainvoke(messages)

        elapsed = (time.time() - start) * 1000
        state["research_output"] = response.content
        state["research_chunks"] = chunks
        state["execution_times"]["research"] = round(elapsed, 1)
        state["token_usage"]["research"] = {
            "input": response.usage_metadata.get("input_tokens", 0),
            "output": response.usage_metadata.get("output_tokens", 0),
        }

        log.info("Research Agent completed", elapsed_ms=elapsed, chunks=len(chunks))

    except Exception as e:
        log.error("Research Agent failed", error=str(e))
        state["research_output"] = f"Research could not be completed: {str(e)}"
        state["research_chunks"] = []
        state["error"] = str(e)

    return state
