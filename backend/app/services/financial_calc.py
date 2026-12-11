import math
from datetime import date, datetime
from typing import Dict, List, Optional
import httpx
import numpy as np
import pandas as pd

# Default Indian inflation rates by goal category (%)
DEFAULT_INFLATION_RATES = {
    "Education": 8.5,
    "Retirement": 7.0,
    "Home": 6.5,
    "Vehicle": 6.0,
    "Emergency Fund": 6.0,
    "Custom": 6.0,
}

# Fallback expected annual returns (%) by risk class if MFapi is unreachable
FALLBACK_EXPECTED_RETURNS = {
    "Conservative": 7.5,
    "Moderate": 9.5,
    "Balanced": 11.0,
    "Growth": 12.5,
    "Aggressive": 14.0,
}


class FinancialCalculationService:
    MFAPI_BASE_URL = "https://api.mfapi.in/mf"

    @staticmethod
    def calculate_horizon_months(target_date: date, start_date: Optional[date] = None) -> int:
        start = start_date or date.today()
        months = (target_date.year - start.year) * 12 + (target_date.month - start.month)
        return max(1, months)

    @staticmethod
    def get_inflation_rate(goal_type: str, custom_inflation: Optional[float] = None) -> float:
        if custom_inflation is not None and custom_inflation >= 0:
            return float(custom_inflation)
        return DEFAULT_INFLATION_RATES.get(goal_type, 6.0)

    @staticmethod
    def calculate_inflation_adjusted_amount(
        present_value: float, inflation_rate_pct: float, horizon_months: int
    ) -> float:
        """Process 2.1: FV = PV * (1 + i)^t"""
        years = horizon_months / 12.0
        i = inflation_rate_pct / 100.0
        future_value = present_value * ((1 + i) ** years)
        return round(future_value, 2)

    async def fetch_scheme_metrics(self, scheme_code: str) -> Dict[str, float]:
        """Process 2.2: Fetch AMFI NAV history via MFapi.in & compute CAGR + Volatility."""
        url = f"{self.MFAPI_BASE_URL}/{scheme_code}"
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            payload = resp.json()

        nav_data = payload.get("data", [])
        if len(nav_data) < 30:
            raise ValueError(f"Insufficient NAV history for scheme {scheme_code}")

        df = pd.DataFrame(nav_data)
        df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
        df["nav"] = df["nav"].astype(float)
        df = df.sort_values("date").reset_index(drop=True)

        # Restrict to trailing 3 years (~756 trading days) for relevant return/volatility
        df = df.tail(756).reset_index(drop=True)
        df["daily_return"] = df["nav"].pct_change().dropna()

        # Annualized Volatility (252 trading days)
        annual_volatility = float(df["daily_return"].std() * np.sqrt(252) * 100)

        # CAGR over available window
        days_elapsed = (df["date"].iloc[-1] - df["date"].iloc[0]).days
        years = max(days_elapsed / 365.25, 0.1)
        cagr = ((df["nav"].iloc[-1] / df["nav"].iloc[0]) ** (1 / years) - 1) * 100

        return {
            "scheme_code": scheme_code,
            "scheme_name": payload.get("meta", {}).get("scheme_name", ""),
            "latest_nav": round(float(df["nav"].iloc[-1]), 4),
            "annualized_return": round(float(cagr), 2),
            "volatility": round(annual_volatility, 2),
        }

    @staticmethod
    def calculate_required_sip(
        future_target: float,
        current_saved: float,
        annual_return_pct: float,
        horizon_months: int,
    ) -> float:
        """Process 2.3: Monthly SIP required to reach inflation-adjusted target."""
        r_m = (annual_return_pct / 100.0) / 12.0

        if r_m == 0:
            net_needed = max(0.0, future_target - current_saved)
            return round(net_needed / horizon_months, 2)

        fv_existing = current_saved * ((1 + r_m) ** horizon_months)
        net_shortfall = max(0.0, future_target - fv_existing)

        if net_shortfall == 0:
            return 0.0

        # Annuity due factor (SIP invested at start of each month)
        annuity_factor = (((1 + r_m) ** horizon_months - 1) / r_m) * (1 + r_m)
        sip = net_shortfall / annuity_factor
        return round(sip, 2)

    @staticmethod
    def generate_growth_projection(
        current_saved: float,
        monthly_sip: float,
        annual_return_pct: float,
        horizon_months: int,
    ) -> List[Dict[str, float]]:
        """Process 2.4: Yearly/Milestone projection series for Flutter charts."""
        r_m = (annual_return_pct / 100.0) / 12.0
        projections = []

        for month in range(0, horizon_months + 1):
            # Record every 12 months plus the final target month
            if month % 12 == 0 or month == horizon_months:
                if r_m == 0:
                    corpus = current_saved + (monthly_sip * month)
                else:
                    fv_lump = current_saved * ((1 + r_m) ** month)
                    fv_sip = (
                        monthly_sip * (((1 + r_m) ** month - 1) / r_m) * (1 + r_m)
                        if month > 0
                        else 0.0
                    )
                    corpus = fv_lump + fv_sip

                invested = current_saved + (monthly_sip * month)
                projections.append(
                    {
                        "month": month,
                        "year": round(month / 12.0, 1),
                        "total_invested": round(invested, 2),
                        "projected_value": round(corpus, 2),
                    }
                )
        return projections

    @staticmethod
    def evaluate_feasibility(
        required_sip: float,
        monthly_income: float,
        monthly_expenses: float,
        future_target: float,
        current_saved: float,
        annual_return_pct: float,
        horizon_months: int,
    ) -> Dict[str, object]:
        """Process 2.5: Safety & Feasibility Calculator."""
        monthly_surplus = max(0.0, monthly_income - monthly_expenses)

        if monthly_surplus <= 0:
            return {
                "feasibility": "Unfeasible",
                "monthly_surplus": 0.0,
                "sip_to_surplus_ratio": None,
                "feasibility_notes": "Monthly expenses equal or exceed income. Reduce expenses before starting a SIP.",
            }

        ratio = required_sip / monthly_surplus

        if ratio <= 0.50:
            status = "Feasible"
            note = f"Comfortable plan: uses {ratio*100:.1f}% of your ₹{monthly_surplus:,.0f} monthly surplus."
        elif ratio <= 0.80:
            status = "Stretch"
            note = f"Tight budget: requires {ratio*100:.1f}% of your monthly surplus. Consider extending the goal by 6–12 months."
        else:
            status = "Unfeasible"
            # Estimate realistic horizon using 50% of user's monthly surplus
            safe_sip = monthly_surplus * 0.50
            r_m = (annual_return_pct / 100.0) / 12.0
            suggested_months = horizon_months
            for m in range(horizon_months + 1, 601):
                fv_test = current_saved * ((1 + r_m) ** m) + safe_sip * (
                    (((1 + r_m) ** m - 1) / r_m) * (1 + r_m)
                )
                if fv_test >= future_target:
                    suggested_months = m
                    break
            extra_years = round((suggested_months - horizon_months) / 12.0, 1)
            note = (
                f"Required SIP (₹{required_sip:,.0f}) exceeds 80% of your ₹{monthly_surplus:,.0f} surplus. "
                f"Extending the timeline by ~{extra_years} years brings SIP to ₹{safe_sip:,.0f}/mo."
            )

        return {
            "feasibility": status,
            "monthly_surplus": round(monthly_surplus, 2),
            "sip_to_surplus_ratio": round(ratio * 100, 2),
            "feasibility_notes": note,
        }

    def run_full_goal_analysis(
        self,
        goal_type: str,
        target_amount_today: float,
        target_date: date,
        current_saved_amount: float,
        monthly_income: float,
        monthly_expenses: float,
        risk_class: str = "Balanced",
        custom_inflation_rate: Optional[float] = None,
        expected_return_rate: Optional[float] = None,
    ) -> Dict[str, object]:
        """Orchestrates Processes 2.1 through 2.5 in one call."""
        horizon_months = self.calculate_horizon_months(target_date)
        inflation_rate = self.get_inflation_rate(goal_type, custom_inflation_rate)
        annual_return = (
            expected_return_rate
            if expected_return_rate is not None
            else FALLBACK_EXPECTED_RETURNS.get(risk_class, 11.0)
        )

        future_target = self.calculate_inflation_adjusted_amount(
            target_amount_today, inflation_rate, horizon_months
        )
        required_sip = self.calculate_required_sip(
            future_target, current_saved_amount, annual_return, horizon_months
        )
        projections = self.generate_growth_projection(
            current_saved_amount, required_sip, annual_return, horizon_months
        )
        feasibility_result = self.evaluate_feasibility(
            required_sip=required_sip,
            monthly_income=monthly_income,
            monthly_expenses=monthly_expenses,
            future_target=future_target,
            current_saved=current_saved_amount,
            annual_return_pct=annual_return,
            horizon_months=horizon_months,
        )

        return {
            "horizon_months": horizon_months,
            "inflation_rate": inflation_rate,
            "expected_return_rate": annual_return,
            "future_target_amount": future_target,
            "required_monthly_sip": required_sip,
            "growth_projection": projections,
            **feasibility_result,
        }