"""
MCP-compatible Tools Layer
--------------------------
Exposes banking domain tools as a FastAPI router at /api/v1/mcp/
Each tool follows the MCP tool-call schema so it can be adapted to
a real MCP server (e.g. with the mcp SDK on Python 3.10+) without
changing the business logic.

Tools:
  POST /mcp/call  { "tool": "<name>", "arguments": {...} }
  GET  /mcp/tools  — list available tools with schemas
"""
import json
from typing import Any, Dict, List

from fastapi import APIRouter
from pydantic import BaseModel

from backend.config import settings

router = APIRouter(prefix="/mcp", tags=["mcp"])

# ── Tool registry ──────────────────────────────────────────────────────────────

TOOL_SCHEMAS = [
    {
        "name": "search_policy",
        "description": (
            "Search internal banking policies, loan guidelines, and procedures. "
            "Returns relevant document chunks with relevance scores."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Policy search query"},
                "limit": {"type": "integer", "default": 4},
            },
            "required": ["query"],
        },
    },
    {
        "name": "search_regulation",
        "description": (
            "Search RBI circulars, AML regulations, KYC guidelines, and compliance rules."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Regulation search query"},
                "limit": {"type": "integer", "default": 4},
            },
            "required": ["query"],
        },
    },
    {
        "name": "lookup_customer",
        "description": "Look up a customer profile by customer ID or name.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {"type": "string", "description": "Customer ID or name"},
            },
            "required": ["customer_id"],
        },
    },
    {
        "name": "calculate_risk",
        "description": (
            "Calculate a risk score (0-100) and risk level (Low/Medium/High) "
            "for a loan application."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "credit_score": {"type": "integer"},
                "annual_income": {"type": "number", "description": "Annual income in INR lakhs"},
                "loan_amount": {"type": "number", "description": "Loan amount in INR lakhs"},
                "existing_debt": {"type": "number", "default": 0},
                "employment_type": {"type": "string", "default": "salaried"},
                "years_in_business": {"type": "integer", "default": 0},
            },
            "required": ["credit_score", "annual_income", "loan_amount"],
        },
    },
    {
        "name": "search_documents",
        "description": "Search across all uploaded documents.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "default": 6},
            },
            "required": ["query"],
        },
    },
]


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("/tools")
async def list_tools():
    """Return all available MCP tools and their schemas."""
    return {"tools": TOOL_SCHEMAS}


class ToolCallRequest(BaseModel):
    tool: str
    arguments: Dict[str, Any] = {}


@router.post("/call")
async def call_tool(request: ToolCallRequest):
    """Call a banking tool by name with the provided arguments."""
    name = request.tool
    args = request.arguments

    if name == "search_policy":
        result = await _search_policy(args)
    elif name == "search_regulation":
        result = await _search_regulation(args)
    elif name == "lookup_customer":
        result = await _lookup_customer(args)
    elif name == "calculate_risk":
        result = await _calculate_risk(args)
    elif name == "search_documents":
        result = await _search_documents(args)
    else:
        return {"error": f"Unknown tool: {name}", "available": [t["name"] for t in TOOL_SCHEMAS]}

    return {"tool": name, "result": result}


# ── Tool implementations ───────────────────────────────────────────────────────

async def _search_policy(args: Dict[str, Any]) -> Dict:
    from backend.rag.retriever import retriever
    query = args["query"]
    limit = args.get("limit", 4)
    chunks = retriever.retrieve_policies(query, k=limit)
    if not chunks:
        chunks = retriever.retrieve_all(query, k=limit)
    return {"query": query, "results": chunks, "count": len(chunks)}


async def _search_regulation(args: Dict[str, Any]) -> Dict:
    from backend.rag.retriever import retriever
    query = args["query"]
    limit = args.get("limit", 4)
    chunks = retriever.retrieve_regulations(query, k=limit)
    if not chunks:
        chunks = retriever.retrieve_all(query, k=limit)
    return {"query": query, "results": chunks, "count": len(chunks)}


async def _lookup_customer(args: Dict[str, Any]) -> Dict:
    from backend.database.connection import AsyncSessionLocal
    from backend.database.models import CustomerProfile
    from sqlalchemy import select, or_

    customer_id = args["customer_id"]
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(CustomerProfile).where(
                or_(
                    CustomerProfile.customer_id == customer_id,
                    CustomerProfile.name.ilike(f"%{customer_id}%"),
                )
            )
        )
        profile = result.scalar_one_or_none()

    if profile:
        return {
            "found": True,
            "customer_id": profile.customer_id,
            "name": profile.name,
            "credit_score": profile.credit_score,
            "annual_income_lakhs": profile.annual_income,
            "existing_loans_lakhs": profile.existing_loans,
            "employment_type": profile.employment_type,
            "years_in_business": profile.years_in_business,
            "industry": profile.industry,
            "kyc_status": profile.kyc_status,
            "aml_status": profile.aml_status,
        }
    return {"found": False, "error": f"Customer '{customer_id}' not found"}


async def _calculate_risk(args: Dict[str, Any]) -> Dict:
    credit_score = args["credit_score"]
    annual_income = args["annual_income"]
    loan_amount = args["loan_amount"]
    existing_debt = args.get("existing_debt", 0)
    employment_type = args.get("employment_type", "salaried")
    years_in_business = args.get("years_in_business", 0)

    risk_score = 50.0

    # Credit score
    if credit_score >= 800:   risk_score -= 25
    elif credit_score >= 750: risk_score -= 15
    elif credit_score >= 700: risk_score -= 5
    elif credit_score >= 650: risk_score += 10
    elif credit_score >= 600: risk_score += 20
    else:                     risk_score += 30

    # DTI
    dti = (existing_debt + loan_amount * 0.1) / max(annual_income, 0.1)
    if dti < 0.3:   risk_score -= 10
    elif dti < 0.5: risk_score += 5
    elif dti < 0.7: risk_score += 15
    else:           risk_score += 25

    # LTI
    lti = loan_amount / max(annual_income, 0.1)
    if lti <= 3:   risk_score -= 5
    elif lti <= 5: risk_score += 5
    elif lti <= 8: risk_score += 15
    else:          risk_score += 25

    # Employment
    risk_score += {"salaried": -5, "self-employed": 5, "business": 0}.get(employment_type, 0)
    if employment_type == "business":
        if years_in_business >= 5:   risk_score -= 10
        elif years_in_business >= 3: risk_score -= 5
        elif years_in_business < 1:  risk_score += 15

    risk_score = max(0, min(100, risk_score))

    if risk_score < settings.low_risk_threshold:
        level, rec = "Low", "Eligible for standard processing"
    elif risk_score < settings.medium_risk_threshold:
        level, rec = "Medium", "Requires senior approval and additional documentation"
    else:
        level, rec = "High", "High risk — detailed due diligence required"

    return {
        "risk_score": round(risk_score, 1),
        "risk_level": level,
        "recommendation": rec,
        "factors": {"credit_score": credit_score, "dti_ratio": round(dti, 3), "lti_ratio": round(lti, 3)},
        "approval_probability_pct": round(max(0, 100 - risk_score), 1),
    }


async def _search_documents(args: Dict[str, Any]) -> Dict:
    from backend.rag.retriever import retriever
    query = args["query"]
    limit = args.get("limit", 6)
    chunks = retriever.retrieve_all(query, k=limit)
    return {"query": query, "results": chunks, "count": len(chunks)}
