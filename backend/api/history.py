from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query as FastAPIQuery
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from pydantic import BaseModel

from backend.database import get_db, Query, Feedback, CustomerProfile
import structlog

log = structlog.get_logger()
router = APIRouter(prefix="/history", tags=["history"])


class HistoryItem(BaseModel):
    query_id: str
    question: str
    status: str
    recommendation_action: str
    risk_level: str
    risk_score: float
    created_at: str
    completed_at: Optional[str]


class FeedbackRequest(BaseModel):
    query_id: str
    rating: int  # 1-5
    helpful: bool
    comment: Optional[str] = None


class CustomerRequest(BaseModel):
    customer_id: str
    name: str
    credit_score: int
    annual_income: float
    existing_loans: float = 0.0
    employment_type: str = "salaried"
    years_in_business: int = 0
    industry: str = ""
    kyc_status: str = "pending"
    aml_status: str = "clear"


@router.get("/", response_model=List[HistoryItem])
async def get_history(
    limit: int = FastAPIQuery(default=20, le=100),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Query)
        .order_by(desc(Query.created_at))
        .limit(limit)
        .offset(offset)
    )
    queries = result.scalars().all()
    return [
        HistoryItem(
            query_id=q.id,
            question=q.user_question,
            status=q.status,
            recommendation_action=(q.metadata_ or {}).get("recommendation_action", "Pending"),
            risk_level=(q.metadata_ or {}).get("risk_level", "Unknown"),
            risk_score=(q.metadata_ or {}).get("risk_score", 0.0),
            created_at=q.created_at.isoformat(),
            completed_at=q.completed_at.isoformat() if q.completed_at else None,
        )
        for q in queries
    ]


@router.post("/feedback")
async def submit_feedback(request: FeedbackRequest, db: AsyncSession = Depends(get_db)):
    if not 1 <= request.rating <= 5:
        raise HTTPException(status_code=400, detail="Rating must be 1-5")

    result = await db.execute(select(Query).where(Query.id == request.query_id))
    q = result.scalar_one_or_none()
    if not q:
        raise HTTPException(status_code=404, detail="Query not found")

    feedback = Feedback(
        query_id=request.query_id,
        rating=request.rating,
        helpful=request.helpful,
        comment=request.comment,
    )
    db.add(feedback)
    await db.commit()
    return {"message": "Feedback recorded", "query_id": request.query_id}


@router.get("/stats")
async def get_stats(db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count(Query.id)))
    completed = await db.scalar(
        select(func.count(Query.id)).where(Query.status == "completed")
    )
    return {
        "total_queries": total,
        "completed_queries": completed,
        "pending_queries": total - completed,
    }


# Customer profile endpoints
router2 = APIRouter(prefix="/customers", tags=["customers"])


@router2.post("/")
async def create_customer(request: CustomerRequest, db: AsyncSession = Depends(get_db)):
    profile = CustomerProfile(
        customer_id=request.customer_id,
        name=request.name,
        credit_score=request.credit_score,
        annual_income=request.annual_income,
        existing_loans=request.existing_loans,
        employment_type=request.employment_type,
        years_in_business=request.years_in_business,
        industry=request.industry,
        kyc_status=request.kyc_status,
        aml_status=request.aml_status,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return {"message": "Customer profile created", "id": profile.id}


@router2.get("/")
async def list_customers(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CustomerProfile).order_by(CustomerProfile.created_at.desc()))
    customers = result.scalars().all()
    return [
        {
            "id": c.id,
            "customer_id": c.customer_id,
            "name": c.name,
            "credit_score": c.credit_score,
            "annual_income": c.annual_income,
            "kyc_status": c.kyc_status,
            "aml_status": c.aml_status,
        }
        for c in customers
    ]
