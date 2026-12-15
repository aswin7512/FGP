
from app.services.glide_path import get_equity_cap


def adjust_allocation(weights, remaining_months):
    """
    Adjust portfolio allocation based on investment horizon.

    Asset categories:
    1. Direct Equity
    2. Equity Mutual Funds
    3. Debt Mutual Funds
    4. Debt Instruments
    """

    required_assets = {
        "equity",
        "equity_mutual_funds",
        "debt_mutual_funds",
        "debt_instruments"
    }

    if set(weights.keys()) != required_assets:
        raise ValueError("Invalid portfolio asset categories.")

    if remaining_months < 0:
        raise ValueError("Remaining months cannot be negative.")

    if any(
        isinstance(v, bool) or not isinstance(v, (int, float))
        for v in weights.values()
    ):
        raise ValueError("Weights must be numeric.")

    if any(v < 0 for v in weights.values()):
        raise ValueError("Weights cannot be negative.")

    total = sum(weights.values())

    if total <= 0:
        raise ValueError("Total portfolio weight must be positive.")

    # Normalize weights so their total equals 1.
    adjusted = {
        asset: value / total
        for asset, value in weights.items()
    }

    # Calculate the combined equity allocation.
    combined_equity = (
        adjusted["equity"] + adjusted["equity_mutual_funds"]
    )

    equity_cap = get_equity_cap(remaining_months)

    # Reduce equity if it exceeds the allowed cap.
    if combined_equity > equity_cap:

        excess = combined_equity - equity_cap

        # Reduce both equity categories proportionally.
        adjusted["equity"] *= equity_cap / combined_equity
        adjusted["equity_mutual_funds"] *= equity_cap / combined_equity

        # Redistribute excess to debt categories.
        debt_total = (
            adjusted["debt_mutual_funds"]
            + adjusted["debt_instruments"]
        )

        if debt_total > 0:
            adjusted["debt_mutual_funds"] += (
                excess * adjusted["debt_mutual_funds"] / debt_total
            )

            adjusted["debt_instruments"] += (
                excess * adjusted["debt_instruments"] / debt_total
            )
        else:
            adjusted["debt_instruments"] += excess

    # Debt mutual funds are unavailable above 36 months.
    if remaining_months > 36:
        adjusted["debt_instruments"] += adjusted["debt_mutual_funds"]
        adjusted["debt_mutual_funds"] = 0.0

    # Enforce exact 20:80 allocation at goal maturity.
    if remaining_months == 0:

        equity_total = (
            adjusted["equity"] +
            adjusted["equity_mutual_funds"]
        )

        debt_total = (
            adjusted["debt_mutual_funds"] +
            adjusted["debt_instruments"]
        )

        # Set combined equity allocation to exactly 20%.
        if equity_total > 0:
            adjusted["equity"] = (
                0.20 * adjusted["equity"] / equity_total
            )
            adjusted["equity_mutual_funds"] = (
                0.20 * adjusted["equity_mutual_funds"] / equity_total
            )
        else:
            adjusted["equity"] = 0.20
            adjusted["equity_mutual_funds"] = 0.0

        # Set combined debt allocation to exactly 80%.
        if debt_total > 0:
            adjusted["debt_mutual_funds"] = (
                0.80 * adjusted["debt_mutual_funds"] / debt_total
            )
            adjusted["debt_instruments"] = (
                0.80 * adjusted["debt_instruments"] / debt_total
            )
        else:
            adjusted["debt_mutual_funds"] = 0.0
            adjusted["debt_instruments"] = 0.80

    return {
        "weights": adjusted,
        "equity_cap": equity_cap,
        "debt_mutual_funds_eligible": remaining_months <= 36
    }

