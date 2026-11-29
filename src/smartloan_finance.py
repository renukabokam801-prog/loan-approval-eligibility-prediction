# ============================================================
#  SmartLoan - Finance Calculator (Step 1)
#  Run it in VS Code with:   python smartloan_finance.py
# ============================================================

# ------------------------------------------------------------
# PART 1: EMI - the monthly payment
# ------------------------------------------------------------
# EMI = P x r x (1+r)^n / ((1+r)^n - 1)
#   P = loan amount, r = yearly rate / 12 / 100, n = months

def calculate_emi(loan_amount, yearly_rate, months):
    if loan_amount < 0 or yearly_rate < 0 or months <= 0:
        raise ValueError("Loan amount and rate can't be negative, and months must be more than 0.")
    if loan_amount == 0:
        return 0.0
    r = yearly_rate / 12 / 100
    if r == 0:
        return loan_amount / months
    growth = (1 + r) ** months
    return loan_amount * r * growth / (growth - 1)


def loan_summary(loan_amount, yearly_rate, months):
    emi = calculate_emi(loan_amount, yearly_rate, months)
    total_paid = emi * months
    return {"emi": emi, "total_paid": total_paid, "total_interest": total_paid - loan_amount}


# ------------------------------------------------------------
# PART 2: Month-by-month table
# ------------------------------------------------------------
def payment_table(loan_amount, yearly_rate, months):
    emi = calculate_emi(loan_amount, yearly_rate, months)
    r = yearly_rate / 12 / 100
    balance = loan_amount
    table = []
    for month in range(1, months + 1):
        interest = balance * r
        principal = emi - interest
        if month == months:
            principal = balance
        balance = balance - principal
        table.append({"month": month, "interest": interest, "principal": principal,
                      "balance_left": max(balance, 0)})
    return table


# ------------------------------------------------------------
# PART 3: Reverse EMI - "How much can I borrow?"
# ------------------------------------------------------------
def max_loan_for_emi(emi_you_can_pay, yearly_rate, months):
    if emi_you_can_pay < 0 or yearly_rate < 0 or months <= 0:
        raise ValueError("Please enter valid numbers.")
    r = yearly_rate / 12 / 100
    if r == 0:
        return emi_you_can_pay * months
    growth = (1 + r) ** months
    return emi_you_can_pay * (growth - 1) / (r * growth)


# ------------------------------------------------------------
# PART 4: Ratios banks look at
# ------------------------------------------------------------
def foir(all_monthly_emis, monthly_income):
    """% of income going to EMIs."""
    if monthly_income == 0:
        return None
    return all_monthly_emis / monthly_income * 100


def ltv(loan_amount, property_price):
    """% of the property price the bank lends."""
    if property_price == 0:
        return None
    return loan_amount / property_price * 100


def dscr(yearly_cash_for_repaying, yearly_loan_payments):
    """How many times a business can cover its loan payments."""
    if yearly_loan_payments == 0:
        return None
    return yearly_cash_for_repaying / yearly_loan_payments


def funding_gap(total_cost, money_you_have):
    return max(total_cost - money_you_have, 0)


# ------------------------------------------------------------
# PART 5: Indian money format (Rs 12,50,000 and Rs 12.5 lakh)
# ------------------------------------------------------------
def rupees(amount, decimals=0):
    sign = "-" if amount < 0 else ""
    text = f"{abs(amount):.{decimals}f}"
    whole, _, paise = text.partition(".")
    if len(whole) > 3:
        last3, rest = whole[-3:], whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        whole = ",".join(groups + [last3])
    result = f"{sign}Rs {whole}"
    return f"{result}.{paise}" if paise else result


def rupees_short(amount):
    value = abs(amount)
    sign = "-" if amount < 0 else ""
    if value >= 1_00_00_000:
        number, unit = value / 1_00_00_000, " crore"
    elif value >= 1_00_000:
        number, unit = value / 1_00_000, " lakh"
    else:
        return rupees(amount)
    text = f"{number:.2f}".rstrip("0").rstrip(".")
    return f"{sign}Rs {text}{unit}"


# ------------------------------------------------------------
# Self-check: runs only when you run THIS file directly
# ------------------------------------------------------------
if __name__ == "__main__":
    assert abs(calculate_emi(10_00_000, 9, 240) - 8997.26) < 0.01
    assert rupees(12_50_000) == "Rs 12,50,000"
    assert rupees_short(12_50_000) == "Rs 12.5 lakh"
    print("All checks passed - the maths is correct.")