import pytest

from app.services.risk_engine import (
    calculate_risk_tolerance,
    calculate_savings_score,
    calculate_emergency_fund_score,
    calculate_horizon_score,
    calculate_risk_capacity,
    classify_risk_profile,
    assess_risk,
)


# 1. Risk Tolerance Tests

def test_risk_tolerance_normal():
    result = calculate_risk_tolerance([3, 4, 2, 3, 4, 3, 2, 4])
    assert result == 53.12


def test_risk_tolerance_minimum():
    result = calculate_risk_tolerance([1] * 8)
    assert result == 0.0


def test_risk_tolerance_maximum():
    result = calculate_risk_tolerance([5] * 8)
    assert result == 100.0


def test_risk_tolerance_invalid_count():
    with pytest.raises(ValueError):
        calculate_risk_tolerance([1, 2, 3])


def test_risk_tolerance_invalid_answer():
    with pytest.raises(ValueError):
        calculate_risk_tolerance([1, 2, 3, 4, 5, 1, 2, 6])


# 2. Savings Score Tests

def test_savings_score():
    result = calculate_savings_score(50000, 20000, 5000)
    assert result == 100


def test_savings_score_no_savings():
    result = calculate_savings_score(30000, 25000, 5000)
    assert result == 0


def test_savings_score_invalid_income():
    with pytest.raises(ValueError):
        calculate_savings_score(0, 10000, 2000)


# 3. Emergency Fund Tests

def test_emergency_fund_score():
    result = calculate_emergency_fund_score(20000, 5000, 150000)
    assert result == 75


def test_emergency_fund_score_invalid_savings():
    with pytest.raises(ValueError):
        calculate_emergency_fund_score(20000, 5000, -1000)


# 4. Goal Horizon Tests

def test_horizon_score():
    assert calculate_horizon_score(60) == 75


def test_horizon_score_short_term():
    assert calculate_horizon_score(6) == 0


def test_horizon_score_invalid():
    with pytest.raises(ValueError):
        calculate_horizon_score(0)


# 5. Risk Capacity Tests

def test_risk_capacity():
    result = calculate_risk_capacity(
        50000, 20000, 5000, 150000, 60
    )
    assert result == 85.0


# 6. Risk Profile Classification Tests

def test_conservative_profile():
    assert classify_risk_profile(10, 80) == "Conservative"


def test_moderate_profile():
    assert classify_risk_profile(30, 70) == "Moderate"


def test_balanced_profile():
    assert classify_risk_profile(53.12, 85) == "Balanced"


def test_growth_profile():
    assert classify_risk_profile(75, 90) == "Growth"


def test_aggressive_profile():
    assert classify_risk_profile(90, 85) == "Aggressive"


def test_invalid_profile_score():
    with pytest.raises(ValueError):
        classify_risk_profile(110, 80)


# 7. Complete Risk Assessment Test

def test_complete_risk_assessment():
    result = assess_risk(
        [3, 4, 2, 3, 4, 3, 2, 4],
        50000,
        20000,
        5000,
        150000,
        60,
        "25-35",
        30,
        "Intermediate"
    )

    assert result["risk_tolerance_score"] == 53.12
    assert result["risk_capacity_score"] == 85.0
    assert result["final_risk_score"] == 53.12
    assert result["risk_profile"] == "Balanced"
    assert result["user_modelling"]["age_band"] == "25-35"