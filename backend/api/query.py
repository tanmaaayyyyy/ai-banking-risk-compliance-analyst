import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from backend.config import settings
from backend.database import get_db, Query, AgentResult
from backend.agents.graph import run_analysis
import structlog

log = structlog.get_logger()
router = APIRouter(prefix="/query", tags=["query"])


class QueryRequest(BaseModel):
    question: str
    session_id: Optional[str] = None


class QueryResponse(BaseModel):
    query_id: str
    status: str
    message: str


class AnalysisResult(BaseModel):
    query_id: str
    question: str
    status: str
    recommendation_action: str
    compliance_status: str
    risk_level: str
    risk_score: float
    final_recommendation: str
    research_summary: str
    compliance_summary: str
    risk_summary: str
    execution_times: dict
    token_usage: dict
    agent_trace: list
    created_at: str
    completed_at: Optional[str]


@router.post("/analyze", response_model=QueryResponse)
async def analyze(
    request: QueryRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    query_id = str(uuid.uuid4())
    q = Query(
        id=query_id,
        user_question=request.question,
        session_id=request.session_id or str(uuid.uuid4()),
        status="processing",
    )
    db.add(q)
    await db.commit()

    background_tasks.add_task(_run_analysis_background, query_id, request.question)

    return QueryResponse(
        query_id=query_id,
        status="processing",
        message="Analysis started. Poll /query/{query_id} for results.",
    )


@router.get("/{query_id}", response_model=AnalysisResult)
async def get_analysis(query_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Query).where(Query.id == query_id)
    )
    q = result.scalar_one_or_none()
    if not q:
        raise HTTPException(status_code=404, detail="Query not found")

    agent_results = await db.execute(
        select(AgentResult).where(AgentResult.query_id == query_id).order_by(AgentResult.created_at)
    )
    agents = agent_results.scalars().all()

    agent_trace = [
        {
            "agent": a.agent_name,
            "output": a.agent_output,
            "execution_time_ms": a.execution_time_ms,
            "token_usage": a.token_usage,
            "retrieved_chunks": a.retrieved_chunks,
        }
        for a in agents
    ]

    # Extract summaries from agent outputs
    research_summary = next((a.agent_output for a in agents if a.agent_name == "Research Agent"), "")
    compliance_summary = next((a.agent_output for a in agents if a.agent_name == "Compliance Agent"), "")
    risk_summary = next((a.agent_output for a in agents if a.agent_name == "Risk Agent"), "")
    recommendation = next((a.agent_output for a in agents if a.agent_name == "Recommendation Agent"), "")

    # Metadata stored in the query record
    meta = q.metadata_ or {}

    return AnalysisResult(
        query_id=q.id,
        question=q.user_question,
        status=q.status,
        recommendation_action=meta.get("recommendation_action", "Pending"),
        compliance_status=meta.get("compliance_status", "Unknown"),
        risk_level=meta.get("risk_level", "Unknown"),
        risk_score=meta.get("risk_score", 0.0),
        final_recommendation=recommendation,
        research_summary=research_summary,
        compliance_summary=compliance_summary,
        risk_summary=risk_summary,
        execution_times=meta.get("execution_times", {}),
        token_usage=meta.get("token_usage", {}),
        agent_trace=agent_trace,
        created_at=q.created_at.isoformat(),
        completed_at=q.completed_at.isoformat() if q.completed_at else None,
    )


async def _run_analysis_background(query_id: str, question: str):
    from backend.database.connection import AsyncSessionLocal
    from backend.database.models import Query, AgentResult
    from sqlalchemy import select, update

    async with AsyncSessionLocal() as session:
        try:
            state = await run_analysis(question, query_id)

            # Save individual agent results
            agent_map = [
                ("Research Agent", state["research_output"], state["research_chunks"],
                 state["execution_times"].get("research", 0), state["token_usage"].get("research", {})),
                ("Compliance Agent", state["compliance_output"], state["compliance_chunks"],
                 state["execution_times"].get("compliance", 0), state["token_usage"].get("compliance", {})),
                ("Risk Agent", state["risk_output"], [],
                 state["execution_times"].get("risk", 0), state["token_usage"].get("risk", {})),
                ("Recommendation Agent", state["final_recommendation"], [],
                 state["execution_times"].get("recommendation", 0), state["token_usage"].get("recommendation", {})),
            ]

            for name, output, chunks, elapsed, tokens in agent_map:
                ar = AgentResult(
                    query_id=query_id,
                    agent_name=name,
                    agent_output=output,
                    retrieved_chunks=chunks,
                    execution_time_ms=elapsed,
                    token_usage=tokens,
                )
                session.add(ar)

            # Update query record
            result = await session.execute(select(Query).where(Query.id == query_id))
            q = result.scalar_one_or_none()
            if q:
                q.status = "completed"
                q.completed_at = datetime.utcnow()
                q.metadata_ = {
                    "recommendation_action": state["recommendation_action"],
                    "compliance_status": state["compliance_status"],
                    "risk_level": state["risk_level"],
                    "risk_score": state["risk_score"],
                    "execution_times": state["execution_times"],
                    "token_usage": state["token_usage"],
                }

            await session.commit()
            log.info("Analysis completed", query_id=query_id, action=state["recommendation_action"])

        except Exception as e:
            log.error("Analysis failed", query_id=query_id, error=str(e))
            result = await session.execute(select(Query).where(Query.id == query_id))
            q = result.scalar_one_or_none()
            if q:
                q.status = "failed"
                await session.commit()
