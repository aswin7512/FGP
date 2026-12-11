from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.risk_engine import assess_risk

router = APIRouter(
    prefix="/risk",
    tags=["Risk Profiling"]
)


class RiskAssessmentRequest(BaseModel):

    answers: list[
        Annotated[int, Field(strict=True, ge=1, le=5)]
    ] = Field(min_length=8, max_length=8)

    monthly_income: float = Field(gt=0, allow_inf_nan=False)

    monthly_expenses: float = Field(ge=0, allow_inf_nan=False)

    monthly_emi: float = Field(ge=0, allow_inf_nan=False)

    emergency_savings: float = Field(ge=0, allow_inf_nan=False)

    goal_horizon_months: int = Field(gt=0)

    age_band: str = Field(min_length=1, max_length=30)

    investment_proportion: float = Field(
        ge=0,
        le=100,
        allow_inf_nan=False
    )

    investment_experience: str = Field(
        min_length=1,
        max_length=30
    )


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