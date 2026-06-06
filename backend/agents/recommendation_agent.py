import time
import re

import structlog
from langchain_core.prompts import ChatPromptTemplate

from backend.llm import SimpleLLM
from backend.config import settings
from .state import AgentState

log = structlog.get_logger()

RECOMMENDATION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are the Recommendation Agent — the final decision-making layer of an AI Banking
Risk & Compliance Analyst system. You synthesize findings from three specialist agents and produce
a clear, executive-level recommendation.

Your output must be:
1. A definitive recommendation: Approve / Reject / Escalate to Senior Management / Pending More Info
2. A clear rationale based on policy, compliance, and risk findings
3. Any conditions or requirements for approval (if applicable)
4. Next steps for the bank employee

Keep the tone professional, concise, and actionable.

=== SPECIALIST AGENT OUTPUTS ===

RESEARCH FINDINGS:
{research_output}

COMPLIANCE REVIEW:
{compliance_output}
Compliance Status: {compliance_status}
Compliance Issues: {compliance_issues}

RISK ASSESSMENT:
{risk_output}
Risk Score: {risk_score}/100
Risk Level: {risk_level}

=== DECISION CRITERIA ===
- Risk Score > {high_threshold} → Likely Reject or Escalate
- Compliance Status = Non-Compliant → Reject unless issues can be resolved
- Compliance Status = Requires Review → Escalate
- Low risk + Compliant → Approve with standard terms
- Medium risk + Compliant → Approve with enhanced monitoring

Respond in this exact format:
RECOMMENDATION: [Approve/Reject/Escalate/Pending]
RATIONALE:
[2-3 paragraph executive summary of why this recommendation is made]
CONDITIONS:
- [Condition 1 or "None"]
NEXT_STEPS:
- [Step 1]
RISK_SUMMARY: [One line risk summary]
COMPLIANCE_SUMMARY: [One line compliance summary]
"""),
    ("human", "Original Question: {question}\n\nPlease provide the final recommendation."),
])


async def recommendation_agent(state: AgentState) -> AgentState:
    """Agent 4: Synthesizes all findings into a final recommendation."""
    start = time.time()
    log.info("Recommendation Agent started")

    try:
        llm = SimpleLLM(temperature=0.1)
        issues_str = "\n".join(f"- {i}" for i in state.get("compliance_issues", [])) or "None identified"

        messages = RECOMMENDATION_PROMPT.format_messages(
            question=state["question"],
            research_output=state.get("research_output", "N/A"),
            compliance_output=state.get("compliance_output", "N/A"),
            compliance_status=state.get("compliance_status", "Unknown"),
            compliance_issues=issues_str,
            risk_output=state.get("risk_output", "N/A"),
            risk_score=state.get("risk_score", 50),
            risk_level=state.get("risk_level", "Medium"),
            high_threshold=settings.medium_risk_threshold,
        )
        response = await llm.ainvoke(messages)

        raw = response.content
        action = _extract_field(raw, "RECOMMENDATION") or _infer_action(state)

        state["final_recommendation"] = raw
        state["recommendation_action"] = action

        elapsed = (time.time() - start) * 1000
        state["execution_times"]["recommendation"] = round(elapsed, 1)
        state["token_usage"]["recommendation"] = {
            "input": response.usage_metadata.get("input_tokens", 0),
            "output": response.usage_metadata.get("output_tokens", 0),
        }

        log.info("Recommendation Agent completed", action=action)

    except Exception as e:
        log.error("Recommendation Agent failed", error=str(e))
        state["final_recommendation"] = f"Recommendation could not be generated: {str(e)}"
        state["recommendation_action"] = "Pending"

    return state


def _extract_field(text: str, field: str) -> str:
    match = re.search(rf"^{field}:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else ""


def _infer_action(state: AgentState) -> str:
    risk_score = state.get("risk_score", 50)
    compliance_status = state.get("compliance_status", "Requires Review")

    if compliance_status == "Non-Compliant":
        return "Reject"
    elif compliance_status == "Requires Review":
        return "Escalate"
    elif risk_score < settings.low_risk_threshold:
        return "Approve"
    elif risk_score < settings.medium_risk_threshold:
        return "Escalate"
    return "Reject"
