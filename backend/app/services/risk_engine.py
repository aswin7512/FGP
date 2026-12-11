"""
Risk Profiling and User Modelling
Financial Goal Planner

This module calculates:
1. Risk Tolerance Score
2. Risk Capacity Score
3. Final Risk Profile

Age, investment proportion and experience are
collected separately for user modelling.
"""


# --------------------------------------------------
# 1. RISK TOLERANCE
# --------------------------------------------------

def calculate_risk_tolerance(answers: list[int]) -> float:
    """
    Calculate risk tolerance based on 8 questionnaire answers.

    Each answer must be between 1 and 5.
    """

    if len(answers) != 8:
        raise ValueError("Exactly 8 answers are required.")

    if any(
        not isinstance(answer, int)
        or isinstance(answer, bool)
        or answer < 1
        or answer > 5
        for answer in answers
    ):
        raise ValueError("Each answer must be an integer between 1 and 5.")

    total_score = sum(answers)

    risk_tolerance = ((total_score - 8) / 32) * 100

    return round(risk_tolerance, 2)


# --------------------------------------------------
# 2. MONTHLY SAVINGS SCORE
# --------------------------------------------------

def calculate_savings_score(
    monthly_income: float,
    monthly_expenses: float,
    monthly_emi: float
) -> float:
    """
    Calculate savings-to-income score.

    Monthly expenses should exclude EMI payments.
    """

    if monthly_income <= 0:
        raise ValueError("Monthly income must be positive.")

    if monthly_expenses < 0 or monthly_emi < 0:
        raise ValueError("Expenses and EMI cannot be negative.")

    monthly_savings = (
        monthly_income - monthly_expenses - monthly_emi
    )

    savings_ratio = monthly_savings / monthly_income

    if savings_ratio <= 0:
        return 0

    elif savings_ratio < 0.10:
        return 25

    elif savings_ratio < 0.20:
        return 50

    elif savings_ratio < 0.30:
        return 75

    else:
        return 100


# --------------------------------------------------
# 3. EMERGENCY FUND SCORE
# --------------------------------------------------

def calculate_emergency_fund_score(
    monthly_expenses: float,
    monthly_emi: float,
    emergency_savings: float
) -> float:
    """
    Calculate emergency fund coverage score.

    Emergency fund coverage is measured in months.
    """

    if monthly_expenses < 0 or monthly_emi < 0:
        raise ValueError("Expenses and EMI cannot be negative.")

    if emergency_savings < 0:
        raise ValueError("Emergency savings cannot be negative.")

    monthly_commitments = monthly_expenses + monthly_emi

    if monthly_commitments == 0:
        emergency_months = 12

    else:
        emergency_months = (
            emergency_savings / monthly_commitments
        )

    if emergency_months < 1:
        return 0

    elif emergency_months < 3:
        return 25

    elif emergency_months < 6:
        return 50

    elif emergency_months < 9:
        return 75

    else:
        return 100


# --------------------------------------------------
# 4. GOAL HORIZON SCORE
# --------------------------------------------------

def calculate_horizon_score(
    goal_horizon_months: int
) -> float:
    """
    Calculate score based on investment goal duration.
    """

    if (
        not isinstance(goal_horizon_months, int)
        or isinstance(goal_horizon_months, bool)
        or goal_horizon_months <= 0
    ):
        raise ValueError("Goal horizon must be a positive integer.")

    if goal_horizon_months < 12:
        return 0

    elif goal_horizon_months < 36:
        return 25

    elif goal_horizon_months < 60:
        return 50

    elif goal_horizon_months < 120:
        return 75

    else:
        return 100


# --------------------------------------------------
# 5. RISK CAPACITY
# --------------------------------------------------

def calculate_risk_capacity(
    monthly_income: float,
    monthly_expenses: float,
    monthly_emi: float,
    emergency_savings: float,
    goal_horizon_months: int
) -> float:
    """
    Calculate risk capacity using three factors:

    Savings-to-Income Ratio : 40%
    Emergency Fund Coverage : 35%
    Goal Time Horizon       : 25%
    """

    savings_score = calculate_savings_score(
        monthly_income,
        monthly_expenses,
        monthly_emi
    )

    emergency_score = calculate_emergency_fund_score(
        monthly_expenses,
        monthly_emi,
        emergency_savings
    )

    horizon_score = calculate_horizon_score(
        goal_horizon_months
    )

    capacity_score = (
        savings_score * 0.40
        + emergency_score * 0.35
        + horizon_score * 0.25
    )

    return round(capacity_score, 2)


# --------------------------------------------------
# 6. FINAL RISK PROFILE CLASSIFICATION
# --------------------------------------------------

def classify_risk_profile(
    tolerance_score: float,
    capacity_score: float
) -> str:
    """
    Determine final risk profile.

    The lower of tolerance and capacity scores
    is used as the final score.
    """

    if not 0 <= tolerance_score <= 100:
        raise ValueError("Invalid risk tolerance score.")

    if not 0 <= capacity_score <= 100:
        raise ValueError("Invalid risk capacity score.")

    final_score = min(
        tolerance_score,
        capacity_score
    )

    if final_score < 20:
        return "Conservative"

    elif final_score < 40:
        return "Moderate"

    elif final_score < 60:
        return "Balanced"

    elif final_score < 80:
        return "Growth"

    else:
        return "Aggressive"


# --------------------------------------------------
# 7. COMPLETE RISK ASSESSMENT
# --------------------------------------------------

def assess_risk(
    answers: list[int],
    monthly_income: float,
    monthly_expenses: float,
    monthly_emi: float,
    emergency_savings: float,
    goal_horizon_months: int,
    age_band: str,
    investment_proportion: float,
    investment_experience: str
) -> dict:
    """
    Perform complete risk assessment.

    Age, investment proportion and experience
    are stored as user-modelling information.
    They do not directly affect risk scores.
    """

    if not isinstance(age_band, str) or not age_band.strip():
        raise ValueError("A valid age band is required.")

    if (
        not isinstance(investment_proportion, (int, float))
        or isinstance(investment_proportion, bool)
        or not 0 <= investment_proportion <= 100
    ):
        raise ValueError(
            "Investment proportion must be between 0 and 100."
        )

    if (
        not isinstance(investment_experience, str)
        or not investment_experience.strip()
    ):
        raise ValueError("Investment experience is required.")

    tolerance_score = calculate_risk_tolerance(answers)

    capacity_score = calculate_risk_capacity(
        monthly_income,
        monthly_expenses,
        monthly_emi,
        emergency_savings,
        goal_horizon_months
    )

    final_score = min(
        tolerance_score,
        capacity_score
    )

    risk_profile = classify_risk_profile(
        tolerance_score,
        capacity_score
    )

    return {
        "risk_tolerance_score": tolerance_score,
        "risk_capacity_score": capacity_score,
        "final_risk_score": round(final_score, 2),
        "risk_profile": risk_profile,

        "user_modelling": {
            "age_band": age_band,
            "investment_proportion": investment_proportion,
            "investment_experience": investment_experience
        }
    }