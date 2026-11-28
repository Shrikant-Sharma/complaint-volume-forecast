"""Shared paths, the product lines, and week arithmetic."""
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RESULTS = os.path.join(HERE, "results")
RAW = os.path.join(DATA, "weekly_raw.csv")          # week, product name as published, count, date fetched
API = "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"
SOURCE_PAGE = "https://www.consumerfinance.gov/data-research/consumer-complaints/"
FIRST_WEEK = dt.date(2018, 1, 1)                     # a Monday

# The CFPB renamed several products in 2023. Each published name maps to one line that is stable across the change.
LINES = {
    "Credit reporting": ["Credit reporting, credit repair services, or other personal consumer reports",
                         "Credit reporting or other personal consumer reports", "Credit reporting"],
    "Debt collection": ["Debt collection"],
    "Credit card or prepaid card": ["Credit card or prepaid card", "Credit card", "Prepaid card"],
    "Checking or savings account": ["Checking or savings account", "Bank account or service"],
    "Mortgage": ["Mortgage"],
    "Money transfer or virtual currency": ["Money transfer, virtual currency, or money service", "Money transfers",
                                           "Virtual currency"],
    "Vehicle loan or lease": ["Vehicle loan or lease"],
    "Personal or payday loan": ["Payday loan, title loan, or personal loan",
                                "Payday loan, title loan, personal loan, or advance loan", "Payday loan",
                                "Consumer Loan"],
    "Student loan": ["Student loan"],
}
LINE_OF = {name: line for line, names in LINES.items() for name in names}
OTHER = "Other"


def monday(day):
    return day - dt.timedelta(days=day.weekday())


def settings():
    with open(os.path.join(HERE, "settings.json"), encoding="utf-8") as f:
        return json.load(f)
