from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.risk_engine import assess_risk

router = APIRouter(
    prefix="/risk",
    tags=["Risk Profiling"]
)


class RiskAssessmentRequest(BaseModel):
    answers: list[int] = Field(min_length=8, max_length=8)
    monthly_income: float
    monthly_expenses: float
    monthly_emi: float
    emergency_savings: float
    goal_horizon_months: int
    age_band: str
    investment_proportion: float
    investment_experience: str


@router.post("/assess")
def assess_user_risk(data: RiskAssessmentRequest):

    try:
        result = assess_risk(
            answers=data.answers,
            monthly_income=data.monthly_income,
            monthly_expenses=data.monthly_expenses,
            monthly_emi=data.monthly_emi,
            emergency_savings=data.emergency_savings,
            goal_horizon_months=data.goal_horizon_months,
            age_band=data.age_band,
            investment_proportion=data.investment_proportion,
            investment_experience=data.investment_experience
        )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )