import time
import json
import re
from typing import Dict, Any

import structlog
from langchain_core.prompts import ChatPromptTemplate

from backend.llm import SimpleLLM
from backend.config import settings
from backend.rag.retriever import retriever
from .state import AgentState

log = structlog.get_logger()

RISK_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the Risk Assessment Agent for an AI Banking Risk & Compliance Analyst system.
Your role is to conduct a comprehensive risk analysis of the banking request.

Evaluate the following risk dimensions:
1. Credit Risk — likelihood of default based on credit profile
2. Market Risk — exposure to market fluctuations affecting repayment
3. Operational Risk — documentation, process, or system risks
4. Concentration Risk — over-exposure to single borrower/sector
5. Liquidity Risk — impact on bank's liquidity position
6. Reputational Risk — potential reputational impact

Use the research context, compliance findings, and risk policy documents to:
- Assign a risk score (0-100, where 0=lowest risk, 100=highest risk)
- Classify risk level: Low (<{low_threshold}), Medium ({low_threshold}-{high_threshold}), High (>{high_threshold})
- Identify key risk factors
- Suggest risk mitigants if applicable

Research Context:
{research_output}

Compliance Findings:
{compliance_output}

Risk Policy Documents Retrieved:
{risk_chunks}

Respond in this format:
RISK_SCORE: [0-100]
RISK_LEVEL: [Low/Medium/High]
KEY_FACTORS:
- [Factor 1]
MITIGANTS:
- [Mitigant 1 or "None identified"]
ANALYSIS:
[Detailed risk analysis]
"""),
    ("human", "Question: {question}\n\nPlease provide a comprehensive risk assessment."),
])


async def risk_agent(state: AgentState) -> AgentState:
    """Agent 3: Assesses financial and operational risk."""
    start = time.time()
    log.info("Risk Agent started")

    try:
        risk_chunks = retriever.retrieve_policies("risk assessment credit scoring loan approval", k=4)
        chunks_text = "\n\n---\n\n".join([
            f"[Source: {c['source']}]\n{c['content']}"
            for c in risk_chunks
        ])

        llm = SimpleLLM(temperature=0.0)
        messages = RISK_PROMPT.format_messages(
            question=state["question"],
            research_output=state.get("research_output", ""),
            compliance_output=state.get("compliance_output", ""),
            risk_chunks=chunks_text or "No risk policy documents available.",
            low_threshold=settings.low_risk_threshold,
            high_threshold=settings.medium_risk_threshold,
        )
        response = await llm.ainvoke(messages)

        raw = response.content

        # Parse score and level
        score_str = _extract_field(raw, "RISK_SCORE")
        risk_score = float(score_str) if score_str.replace(".", "").isdigit() else 50.0
        risk_level = _extract_field(raw, "RISK_LEVEL") or _classify_risk(risk_score)
        key_factors = _extract_list(raw, "KEY_FACTORS")

        state["risk_output"] = raw
        state["risk_score"] = risk_score
        state["risk_level"] = risk_level
        state["risk_factors"] = {
            "key_factors": key_factors,
            "score": risk_score,
            "level": risk_level,
        }

        elapsed = (time.time() - start) * 1000
        state["execution_times"]["risk"] = round(elapsed, 1)
        state["token_usage"]["risk"] = {
            "input": response.usage_metadata.get("input_tokens", 0),
            "output": response.usage_metadata.get("output_tokens", 0),
        }

        log.info("Risk Agent completed", risk_score=risk_score, risk_level=risk_level)

    except Exception as e:
        log.error("Risk Agent failed", error=str(e))
        state["risk_output"] = f"Risk assessment could not be completed: {str(e)}"
        state["risk_score"] = 50.0
        state["risk_level"] = "Medium"
        state["risk_factors"] = {}

    return state


def _classify_risk(score: float) -> str:
    if score < settings.low_risk_threshold:
        return "Low"
    elif score < settings.medium_risk_threshold:
        return "Medium"
    return "High"


def _extract_field(text: str, field: str) -> str:
    match = re.search(rf"^{field}:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else ""


def _extract_list(text: str, field: str) -> list:
    match = re.search(rf"{field}:\n((?:- .+\n?)+)", text, re.MULTILINE | re.IGNORECASE)
    if not match:
        return []
    return [i.strip() for i in re.findall(r"- (.+)", match.group(1)) if i.strip().lower() != "none"]
