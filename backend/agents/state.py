from typing import TypedDict, List, Dict, Any, Optional, Annotated
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Shared state flowing through the LangGraph agent pipeline."""
    # The original user question
    question: str

    # Context gathered at each stage
    research_output: str
    research_chunks: List[Dict[str, Any]]

    compliance_output: str
    compliance_chunks: List[Dict[str, Any]]
    compliance_status: str          # "Compliant" | "Non-Compliant" | "Requires Review"
    compliance_issues: List[str]

    risk_output: str
    risk_score: float
    risk_level: str                 # "Low" | "Medium" | "High"
    risk_factors: Dict[str, Any]

    final_recommendation: str
    recommendation_action: str     # "Approve" | "Reject" | "Escalate" | "Pending"

    # Metadata
    query_id: str
    execution_times: Dict[str, float]
    token_usage: Dict[str, Dict[str, int]]
    error: Optional[str]
