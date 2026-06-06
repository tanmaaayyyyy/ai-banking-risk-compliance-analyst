"""Approval Simulator endpoint — quick ML-style risk prediction without running all agents."""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

from backend.config import settings

router = APIRouter(prefix="/simulator", tags=["simulator"])


class SimulatorRequest(BaseModel):
    credit_score: int
    annual_income_lakhs: float
    loan_amount_lakhs: float
    existing_debt_lakhs: float = 0.0
    employment_type: str = "salaried"
    years_in_business: int = 0
    kyc_status: str = "complete"
    aml_status: str = "clear"
    loan_type: str = "business"


class SimulatorResponse(BaseModel):
    approval_probability_pct: float
    risk_score: float
    risk_level: str
    recommendation: str
    key_factors: List[str]
    conditions: List[str]


@router.post("/predict", response_model=SimulatorResponse)
async def predict_approval(req: SimulatorRequest):
    risk_score = 50.0
    key_factors = []
    conditions = []

    # Credit score
    if req.credit_score >= 800:
        risk_score -= 25
        key_factors.append(f"Excellent credit score ({req.credit_score})")
    elif req.credit_score >= 750:
        risk_score -= 15
        key_factors.append(f"Good credit score ({req.credit_score})")
    elif req.credit_score >= 700:
        risk_score -= 5
        key_factors.append(f"Satisfactory credit score ({req.credit_score})")
    elif req.credit_score >= 650:
        risk_score += 10
        key_factors.append(f"Below-average credit score ({req.credit_score})")
        conditions.append("Credit improvement plan required")
    else:
        risk_score += 25
        key_factors.append(f"Poor credit score ({req.credit_score}) — high default risk")
        conditions.append("Collateral required for any approval")

    # DTI
    total_obligation = req.existing_debt_lakhs + req.loan_amount_lakhs * 0.1
    dti = total_obligation / max(req.annual_income_lakhs, 0.1)
    if dti < 0.3:
        risk_score -= 10
        key_factors.append(f"Healthy DTI ratio ({dti:.1%})")
    elif dti < 0.5:
        risk_score += 5
        key_factors.append(f"Moderate DTI ratio ({dti:.1%})")
    elif dti < 0.7:
        risk_score += 15
        key_factors.append(f"High DTI ratio ({dti:.1%})")
        conditions.append("Reduce existing debt before approval")
    else:
        risk_score += 25
        key_factors.append(f"Very high DTI ratio ({dti:.1%}) — over-leveraged")
        conditions.append("Significant debt reduction required")

    # LTI
    lti = req.loan_amount_lakhs / max(req.annual_income_lakhs, 0.1)
    if lti <= 3:
        risk_score -= 5
    elif lti <= 5:
        risk_score += 5
        key_factors.append(f"Loan-to-income ratio {lti:.1f}x")
    elif lti <= 8:
        risk_score += 15
        key_factors.append(f"High loan-to-income ratio {lti:.1f}x")
        conditions.append("Guarantor or collateral required")
    else:
        risk_score += 25
        key_factors.append(f"Very high loan-to-income ratio {lti:.1f}x")

    # Employment
    if req.employment_type == "salaried":
        risk_score -= 5
    elif req.employment_type == "business":
        if req.years_in_business >= 5:
            risk_score -= 8
            key_factors.append(f"Established business ({req.years_in_business} years)")
        elif req.years_in_business >= 3:
            risk_score -= 3
        elif req.years_in_business < 1:
            risk_score += 15
            key_factors.append("New business — insufficient track record")
            conditions.append("3 years of ITR and audited financials required")

    # KYC/AML
    if req.kyc_status != "complete":
        risk_score += 20
        key_factors.append("Incomplete KYC")
        conditions.append("Complete KYC verification before processing")
    if req.aml_status != "clear":
        risk_score += 30
        key_factors.append("AML flag detected")
        conditions.append("AML investigation required — escalate to compliance team")

    risk_score = max(0, min(100, risk_score))

    if risk_score < settings.low_risk_threshold:
        risk_level = "Low"
        recommendation = "Approve — meets all standard criteria"
    elif risk_score < settings.medium_risk_threshold:
        risk_level = "Medium"
        recommendation = "Escalate to Senior RM — requires enhanced due diligence"
    else:
        risk_level = "High"
        recommendation = "Reject — risk exceeds acceptable thresholds"

    return SimulatorResponse(
        approval_probability_pct=round(max(0, 100 - risk_score), 1),
        risk_score=round(risk_score, 1),
        risk_level=risk_level,
        recommendation=recommendation,
        key_factors=key_factors,
        conditions=conditions,
    )
