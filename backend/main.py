import os
from datetime import date, datetime
from typing import Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from supabase import Client, create_client

from app.services.financial_calc import FinancialCalculationService

load_dotenv()

app = FastAPI(title="Financial Goal Planner API", version="1.0.0")
calc_service = FinancialCalculationService()

# Optional: Connect to Supabase if .env is configured
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
supabase: Optional[Client] = (
    create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL and SUPABASE_KEY else None
)


class GoalPreviewRequest(BaseModel):
    goal_type: str = "Education"
    target_amount_today: float = Field(..., gt=0)
    target_date: date
    current_saved_amount: float = Field(default=0.0, ge=0)
    monthly_income: float = Field(..., ge=0)
    monthly_expenses: float = Field(..., ge=0)
    risk_class: str = "Balanced"
    custom_inflation_rate: Optional[float] = Field(default=None, ge=0, le=30)


class SaveGoalRequest(GoalPreviewRequest):
    user_id: str  # UUID from Supabase auth.users / user_profiles
    title: str


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "supabase_connected": supabase is not None,
    }


@app.post("/api/goals/preview-calculation")
async def preview_goal_calculation(req: GoalPreviewRequest):
    if req.target_date <= date.today():
        raise HTTPException(status_code=400, detail="Target date must be in the future.")

    return calc_service.run_full_goal_analysis(
        goal_type=req.goal_type,
        target_amount_today=req.target_amount_today,
        target_date=req.target_date,
        current_saved_amount=req.current_saved_amount,
        monthly_income=req.monthly_income,
        monthly_expenses=req.monthly_expenses,
        risk_class=req.risk_class,
        custom_inflation_rate=req.custom_inflation_rate,
    )


@app.get("/api/market/scheme/{scheme_code}")
async def test_mfapi_fetch(scheme_code: str):
    """Test live AMFI NAV fetching and CAGR/volatility calculation (e.g., 120716)."""
    try:
        return await calc_service.fetch_scheme_metrics(scheme_code)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"MFapi error: {str(e)}")


@app.post("/api/goals/save")
async def calculate_and_save_goal(req: SaveGoalRequest):
    """Runs calculation and inserts the goal directly into Supabase 'goals' table."""
    if not supabase:
        raise HTTPException(status_code=500, detail="Supabase credentials missing in .env")

    analysis = calc_service.run_full_goal_analysis(
        goal_type=req.goal_type,
        target_amount_today=req.target_amount_today,
        target_date=req.target_date,
        current_saved_amount=req.current_saved_amount,
        monthly_income=req.monthly_income,
        monthly_expenses=req.monthly_expenses,
        risk_class=req.risk_class,
        custom_inflation_rate=req.custom_inflation_rate,
    )

    row = {
        "user_id": req.user_id,
        "title": req.title,
        "goal_type": req.goal_type,
        "target_amount_today": req.target_amount_today,
        "inflation_rate": analysis["inflation_rate"],
        "future_target_amount": analysis["future_target_amount"],
        "target_date": req.target_date.isoformat(),
        "horizon_months": analysis["horizon_months"],
        "current_saved_amount": req.current_saved_amount,
        "required_monthly_sip": analysis["required_monthly_sip"],
        "expected_return_rate": analysis["expected_return_rate"],
        "feasibility": analysis["feasibility"],
        "feasibility_notes": analysis["feasibility_notes"],
    }

    res = supabase.table("goals").insert(row).execute()
    return {"saved_goal": res.data, "analysis": analysis}