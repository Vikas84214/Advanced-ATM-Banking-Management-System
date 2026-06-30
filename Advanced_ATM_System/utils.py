import hashlib
import random
import string
import re
from datetime import datetime
import math


def hash_pin(pin: str) -> str:
    return hashlib.sha256(pin.encode()).hexdigest()


def verify_pin(pin: str, hashed: str) -> bool:
    return hash_pin(pin) == hashed


def generate_account_number() -> str:
    return "".join([str(random.randint(0, 9)) for _ in range(12)])


def generate_otp() -> str:
    return "".join([str(random.randint(0, 9)) for _ in range(6)])


def generate_transaction_id() -> str:
    chars = string.ascii_uppercase + string.digits
    return "TXN" + "".join(random.choices(chars, k=10))


def check_password_strength(pin: str) -> tuple:
    if len(pin) < 4:
        return False, "PIN must be at least 4 digits"
    if not pin.isdigit():
        return False, "PIN must contain only digits"
    if len(set(pin)) == 1:
        return False, "PIN cannot have all same digits"
    sequential = "0123456789"
    for i in range(len(sequential) - len(pin) + 1):
        if sequential[i:i+len(pin)] == pin:
            return False, "PIN cannot be sequential digits"
    return True, "PIN is strong"


def validate_mobile(mobile: str) -> bool:
    pattern = r"^[6-9]\d{9}$"
    return bool(re.match(pattern, mobile))


def validate_email(email: str) -> bool:
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return bool(re.match(pattern, email))


def calculate_emi(principal: float, rate: float, months: int) -> float:
    monthly_rate = rate / (12 * 100)
    if monthly_rate == 0:
        return principal / months
    emi = principal * monthly_rate * math.pow(1 + monthly_rate, months)
    emi /= (math.pow(1 + monthly_rate, months) - 1)
    return round(emi, 2)


def calculate_simple_interest(principal: float, rate: float, years: float) -> float:
    return round((principal * rate * years) / 100, 2)


def calculate_compound_interest(principal: float, rate: float, years: float, n: int = 4) -> float:
    amount = principal * math.pow((1 + rate / (n * 100)), n * years)
    return round(amount - principal, 2)


def calculate_fd_maturity(principal: float, rate: float, years: float) -> float:
    amount = principal * math.pow((1 + rate / 400), 4 * years)
    return round(amount, 2)


def check_loan_eligibility(monthly_income: float, existing_emi: float, loan_amount: float, tenure_months: int, rate: float) -> dict:
    emi = calculate_emi(loan_amount, rate, tenure_months)
    max_emi = monthly_income * 0.5 - existing_emi
    eligible = emi <= max_emi
    return {
        "eligible": eligible,
        "emi": emi,
        "max_emi": max_emi,
        "message": "Eligible for loan" if eligible else "Not eligible — EMI exceeds 50% of income"
    }


def format_currency(amount: float) -> str:
    return f"₹{amount:,.2f}"


def get_current_datetime() -> str:
    return datetime.now().strftime("%d-%m-%Y %H:%M:%S")


def get_current_date() -> str:
    return datetime.now().strftime("%d-%m-%Y")


def convert_currency(amount: float, from_cur: str, to_cur: str) -> float:
    rates = {
        "INR": 1.0,
        "USD": 0.012,
        "EUR": 0.011,
        "GBP": 0.0094,
        "JPY": 1.78,
        "AED": 0.044,
    }
    if from_cur not in rates or to_cur not in rates:
        return amount
    in_inr = amount / rates[from_cur]
    return round(in_inr * rates[to_cur], 4)
