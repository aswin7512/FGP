
import pytest

from app.services.dynamic_allocation import adjust_allocation


def sample_weights():
    return {
        "equity": 0.30,
        "equity_mutual_funds": 0.30,
        "debt_mutual_funds": 0.20,
        "debt_instruments": 0.20
    }


def test_long_term_allocation():
    result = adjust_allocation(sample_weights(), 48)

    assert result["equity_cap"] >= 0
    assert result["debt_mutual_funds_eligible"] is False
    assert result["weights"]["debt_mutual_funds"] == 0


def test_debt_mutual_fund_eligibility():
    result = adjust_allocation(sample_weights(), 36)

    assert result["debt_mutual_funds_eligible"] is True


def test_maturity_allocation():
    result = adjust_allocation(sample_weights(), 0)

    total_equity = (
        result["weights"]["equity"]
        + result["weights"]["equity_mutual_funds"]
    )

    assert total_equity == pytest.approx(0.20)


def test_negative_months():
    with pytest.raises(ValueError):
        adjust_allocation(sample_weights(), -1)


def test_negative_weights():
    weights = sample_weights()
    weights["equity"] = -0.10

    with pytest.raises(ValueError):
        adjust_allocation(weights, 12)


def test_invalid_asset_categories():
    with pytest.raises(ValueError):
        adjust_allocation({"equity": 0.5, "debt": 0.5}, 12)


def test_zero_total_weight():
    weights = {
        "equity": 0,
        "equity_mutual_funds": 0,
        "debt_mutual_funds": 0,
        "debt_instruments": 0
    }

    with pytest.raises(ValueError):
        adjust_allocation(weights, 12)
