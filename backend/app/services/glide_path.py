
def get_equity_cap(remaining_months):
    """
    Return the maximum permitted combined equity allocation.
    """

    if remaining_months < 0:
        raise ValueError("Remaining months cannot be negative.")

    if remaining_months == 0:
        return 0.20
    elif remaining_months >= 36:
        return 0.70
    elif remaining_months >= 24:
        return 0.55
    elif remaining_months >= 12:
        return 0.35
    elif remaining_months >= 6:
        return 0.20
    else:
        return 0.10
