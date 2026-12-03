"""
The "Can I afford this?" math.

    left over each month = income - monthly bills - other spending
    spare savings        = savings - savings floor - bills not paid yet this month
    emergency cushion    = one month of costs (bills + other spending)
    free to spend        = spare savings - emergency cushion

Answers:
    buy             - the price fits in "free to spend"
    wait            - you can save the rest in 12 months or less
    not_recommended - saving takes longer than that, or nothing is left over each month
"""

import math

MAX_MONTHS_TO_WAIT = 12
CUSHION_MONTHS = 1  # months of costs to keep after any purchase


def money(n):
    return f"${n:,.2f}"


def analyze_purchase(price, income, monthly_bills, monthly_other_spending,
                     liquid_savings, savings_floor=0, bills_left_this_month=0):
    price = float(price)
    monthly_costs = float(monthly_bills) + float(monthly_other_spending)
    leftover = float(income) - monthly_costs
    spare = max(float(liquid_savings) - float(savings_floor) - float(bills_left_this_month), 0)
    cushion = round(monthly_costs * CUSHION_MONTHS, 2)
    free_to_spend = max(spare - cushion, 0)

    result = {
        "monthly_leftover": round(leftover, 2),
        "spare_savings": round(spare, 2),
        "emergency_cushion": cushion,
        "free_to_spend": round(free_to_spend, 2),
        "savings_after": round(spare - price, 2),
        "months_to_save": None,
    }

    if price <= free_to_spend:
        text = f"You can afford this. After buying it you still have {money(spare - price)} of spare savings"
        if cushion > 0:
            text += f", including your {money(cushion)} emergency cushion,"
        text += " and your bills are covered."
        result["decision"] = "buy"
        result["explanation"] = text
        return result

    still_need = price - free_to_spend

    # They have the money, but buying would eat into the cushion. Say why.
    cushion_note = ""
    if price <= spare and cushion > 0:
        cushion_note = (f" You have the money, but buying now would use part of your "
                        f"{money(cushion)} emergency cushion (one month of costs).")

    if leftover <= 0:
        result["decision"] = "not_recommended"
        result["explanation"] = (
            f"You need {money(still_need)} more, but your bills and spending use all "
            f"of your income each month. Try to cut spending first." + cushion_note
        )
        return result

    # Round up to one decimal so a small gap never shows as "0.0 months".
    months = math.ceil(still_need / leftover * 10) / 10
    result["months_to_save"] = months

    if months > MAX_MONTHS_TO_WAIT:
        result["decision"] = "not_recommended"
        result["explanation"] = (
            f"You need {money(still_need)} more. Saving {money(leftover)} a month, "
            f"that takes about {months} months. That is a long time for one item." + cushion_note
        )
        return result

    result["decision"] = "wait"
    if months <= 1:
        result["explanation"] = (
            f"Wait a little. You need {money(still_need)} more. You will have it "
            f"within a month from your {money(leftover)} left over." + cushion_note
        )
    else:
        result["explanation"] = (
            f"Wait for now. You need {money(still_need)} more. If you save your "
            f"{money(leftover)} left over each month, you can buy it in about {months} months."
            + cushion_note
        )
    return result
