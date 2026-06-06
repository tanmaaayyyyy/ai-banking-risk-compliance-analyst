import time
import json
import re
from typing import Dict, Any

import structlog
from langchain_core.prompts import ChatPromptTemplate

from backend.llm import SimpleLLM
from backend.rag.retriever import retriever
from .state import AgentState

log = structlog.get_logger()

COMPLIANCE_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the Compliance Agent for an AI Banking Risk & Compliance Analyst system.
Your role is to determine whether the requested banking action complies with all applicable regulations.

You must evaluate:
1. KYC (Know Your Customer) compliance — are all required documents and verifications present?
2. AML (Anti-Money Laundering) compliance — are there any suspicious patterns or violations?
3. RBI regulatory compliance — does the action comply with RBI circulars and guidelines?
4. Internal policy compliance — does it meet the bank's internal credit and risk policies?
5. FEMA compliance (if applicable for foreign exchange or international transactions)

Based on your research context and regulatory documents retrieved, provide:
- Overall compliance status: "Compliant", "Non-Compliant", or "Requires Review"
- Specific issues found (if any)
- Missing documents or verifications (if any)
- Regulatory references

Research Context:
{research_output}

Additional Compliance Documents Retrieved:
{compliance_chunks}

Respond in this format:
STATUS: [Compliant/Non-Compliant/Requires Review]
ISSUES:
- [Issue 1 or "None"]
MISSING_DOCS:
- [Missing document or "None"]
REGULATORY_REFERENCES:
- [Specific regulation cited]
ANALYSIS:
[Detailed compliance analysis]
"""),
    ("human", "Question: {question}\n\nPlease perform a full compliance review."),
])


async def compliance_agent(state: AgentState) -> AgentState:
    """Agent 2: Checks regulatory and policy compliance."""
    start = time.time()
    log.info("Compliance Agent started")

    try:
        compliance_chunks = retriever.retrieve_regulations(state["question"], k=4)
        if not compliance_chunks:
            compliance_chunks = retriever.retrieve_all("compliance KYC AML RBI regulations", k=3)

        chunks_text = "\n\n---\n\n".join([
            f"[Source: {c['source']} | Type: {c['doc_type']}]\n{c['content']}"
            for c in compliance_chunks
        ])

        llm = SimpleLLM(temperature=0.0)
        messages = COMPLIANCE_PROMPT.format_messages(
            question=state["question"],
            research_output=state.get("research_output", ""),
            compliance_chunks=chunks_text or "No compliance documents available.",
        )
        response = await llm.ainvoke(messages)

        raw = response.content

        # Parse structured response
        status = _extract_field(raw, "STATUS") or "Requires Review"
        issues = _extract_list(raw, "ISSUES")
        state["compliance_output"] = raw
        state["compliance_chunks"] = compliance_chunks
        state["compliance_status"] = status
        state["compliance_issues"] = issues

        elapsed = (time.time() - start) * 1000
        state["execution_times"]["compliance"] = round(elapsed, 1)
        state["token_usage"]["compliance"] = {
            "input": response.usage_metadata.get("input_tokens", 0),
            "output": response.usage_metadata.get("output_tokens", 0),
        }

        log.info("Compliance Agent completed", status=status, elapsed_ms=elapsed)

    except Exception as e:
        log.error("Compliance Agent failed", error=str(e))
        state["compliance_output"] = f"Compliance check could not be completed: {str(e)}"
        state["compliance_status"] = "Requires Review"
        state["compliance_issues"] = []

    return state


def _extract_field(text: str, field: str) -> str:
    pattern = rf"^{field}:\s*(.+)$"
    match = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else ""


def _extract_list(text: str, field: str) -> list:
    pattern = rf"{field}:\n((?:- .+\n?)+)"
    match = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)
    if not match:
        return []
    items = re.findall(r"- (.+)", match.group(1))
    return [i.strip() for i in items if i.strip().lower() != "none"]
