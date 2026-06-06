"""
LangGraph agent pipeline.

Graph structure:
  START → research → compliance → risk → recommendation → END
"""
from langgraph.graph import StateGraph, START, END
from .state import AgentState
from .research_agent import research_agent
from .compliance_agent import compliance_agent
from .risk_agent import risk_agent
from .recommendation_agent import recommendation_agent


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("research", research_agent)
    graph.add_node("compliance", compliance_agent)
    graph.add_node("risk", risk_agent)
    graph.add_node("recommendation", recommendation_agent)

    graph.add_edge(START, "research")
    graph.add_edge("research", "compliance")
    graph.add_edge("compliance", "risk")
    graph.add_edge("risk", "recommendation")
    graph.add_edge("recommendation", END)

    return graph.compile()


# Compiled graph — import and use directly
banking_graph = build_graph()


async def run_analysis(question: str, query_id: str) -> AgentState:
    """Run the full multi-agent analysis pipeline."""
    initial_state: AgentState = {
        "question": question,
        "research_output": "",
        "research_chunks": [],
        "compliance_output": "",
        "compliance_chunks": [],
        "compliance_status": "",
        "compliance_issues": [],
        "risk_output": "",
        "risk_score": 0.0,
        "risk_level": "",
        "risk_factors": {},
        "final_recommendation": "",
        "recommendation_action": "",
        "query_id": query_id,
        "execution_times": {},
        "token_usage": {},
        "error": None,
    }
    result = await banking_graph.ainvoke(initial_state)
    return result
