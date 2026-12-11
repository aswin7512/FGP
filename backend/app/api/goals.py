from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.services.financial_calc import FinancialCalculationService

router = APIRouter(prefix="/goals", tags=["Financial Calculation & Goals"])
calc_service = FinancialCalculationService()


class GoalPreviewRequest(BaseModel):
    goal_type: str = "Custom"
    target_amount_today: float = Field(..., gt=0)
    target_date: date
    current_saved_amount: float = Field(default=0.0, ge=0)
    monthly_income: float = Field(..., ge=0)
    monthly_expenses: float = Field(..., ge=0)
    risk_class: str = "Balanced"
    custom_inflation_rate: Optional[float] = Field(default=None, ge=0, le=30)


@router.post("/preview-calculation")
async def preview_goal_calculation(req: GoalPreviewRequest):
    if req.target_date <= date.today():
        raise HTTPException(status_code=400, detail="Target date must be in the future.")

    result = calc_service.run_full_goal_analysis(
        goal_type=req.goal_type,
        target_amount_today=req.target_amount_today,
        target_date=req.target_date,
        current_saved_amount=req.current_saved_amount,
        monthly_income=req.monthly_income,
        monthly_expenses=req.monthly_expenses,
        risk_class=req.risk_class,
        custom_inflation_rate=req.custom_inflation_rate,
    )
    return result


@router.post("/refresh-market-cache")
async def refresh_amfi_nav_cache(supabase_client):
    """Fetches latest NAV metrics for seeded AMFI schemes and updates Supabase."""
    scheme_codes = ["120716", "118989", "119062", "119551", "120503"]
    updated = []
    for code in scheme_codes:
        metrics = await calc_service.fetch_scheme_metrics(code)
        supabase_client.table("market_nav_cache").upsert({
            "scheme_code": metrics["scheme_code"],
            "scheme_name": metrics["scheme_name"],
            "latest_nav": metrics["latest_nav"],
            "annualized_return": metrics["annualized_return"],
            "volatility": metrics["volatility"],
            "last_fetched": datetime.utcnow().isoformat(),
        }).execute()
        updated.append(metrics)
    return {"updated_schemes": updated}