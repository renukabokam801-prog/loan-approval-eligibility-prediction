# ==================================================================
#  SmartLoan - Step 2 (full version)
#  Bank Catalogue + Engine 1 (Bank Rules) + Engine 3 (Affordability)
#  All 5 loan types | Real banks + Demo Bank | Type your own details
#
#  Run it in VS Code with:   python smartloan_catalogue.py
#  Keep smartloan_finance.py (Step 1) in the SAME folder.
# ==================================================================
#  PART 1  - The catalogue data (real banks + Demo Bank) - EDIT HERE
#  PART 2  - Questions asked for each loan type
#  PART 3  - Database (saves the catalogue into smartloan.db)
#  PART 4  - Engine 1: checks your answers against each product's rules
#  PART 5  - Engine 3: affordability numbers + realistic fixes
#  PART 6  - Printing the results
#  PART 7  - Asking you questions in the terminal
#  PART 8  - Sample people (for a quick demo)
#  PART 9  - Self-checks
#  PART 10 - The main menu
# ==================================================================

import sqlite3
from datetime import date, datetime

from smartloan_finance import calculate_emi, foir, ltv, dscr, funding_gap, max_loan_for_emi, rupees, rupees_short

DB_FILE = "smartloan.db"
TODAY = date.today()


# ==================================================================
# PART 1: THE CATALOGUE
# ==================================================================
# Each product is one dictionary. To add a bank, copy a block and edit it.
#
# GOLDEN RULES:
#   - Real banks: ONLY information from the bank's OFFICIAL website,
#     with the link (source_url) and the date you checked it (verified_on).
#   - Don't know something? Put None. The app will say "Not published".
#   - Never type a guess.
#
# "rules" format:  (what is checked, operator, value, who it applies to)
#     operators:  ">="  "<="  "in"  (in = must be one of a list)
#     applies to: "all", "salaried" or "self_employed"
#
# Real-bank details below were read from the banks' official pages on
# 29 Nov 2026. Rates change often - open the link and re-check before
# relying on them, and update verified_on when you do.

CATALOGUE = [
    # ---------------------------- REAL BANKS ----------------------------
    {
        "bank": "HDFC Bank", "bank_type": "private", "is_demo": False,
        "loan_type": "home", "name": "Home Loan (Adjustable Rate)",
        "min_amount": None, "max_amount": None, "min_tenure": None, "max_tenure": None,
        "rate_min": 7.75, "rate_max": 13.20, "rate_type": "floating (Repo 5.25% + 2.50% to 7.95%)",
        "rate_as_of": None, "processing_fee": None,
        "source_url": "https://homeloans.hdfc.bank.in/campaign/mobile",
        "verified_on": "2026-11-29", "visibility": "public",
        "rules": [], "documents": [],
    },
    {
        "bank": "SBI", "bank_type": "public", "is_demo": False,
        "loan_type": "education", "name": "Global Ed-Vantage (study abroad, with collateral)",
        "min_amount": 7_50_001, "max_amount": 3_00_00_000, "min_tenure": None, "max_tenure": None,
        "rate_min": 9.15, "rate_max": 9.15, "rate_type": "floating (linked to SBI's external benchmark)",
        "rate_as_of": "2025-06-15", "processing_fee": None,
        "source_url": "https://www.sbi.co.in/portal/web/interest-rates/education-loan-scheme",
        "verified_on": "2026-11-29", "visibility": "public",
        "rules": [("studying_abroad", "in", "yes", "all"),
                  ("collateral_available", "in", "yes", "all")],
        "documents": [],
    },
    {
        "bank": "Bank of Baroda", "bank_type": "public", "is_demo": False,
        "loan_type": "vehicle", "name": "Baroda Digital Car Loan (new car, fixed rate)",
        "min_amount": None, "max_amount": 2_00_00_000, "min_tenure": 12, "max_tenure": 84,
        "rate_min": 8.80, "rate_max": 9.65, "rate_type": "fixed",
        "rate_as_of": None,
        "processing_fee": "Rs 1,500 + GST (loan up to Rs 10 lakh); Rs 2,000 + GST (above Rs 10 lakh)",
        "source_url": "https://bankofbaroda.in/personal-banking/loans/vehicle-loan/baroda-digital-car-loan",
        "verified_on": "2026-11-29", "visibility": "public",
        "rules": [("credit_score", ">=", "701", "all"),       # bankofbaroda.in/car-loan.htm
                  ("vehicle_type", "in", "car", "all"),
                  ("vehicle_condition", "in", "new", "all")],
        "documents": [],
    },
    {
        "bank": "ICICI Bank", "bank_type": "private", "is_demo": False,
        "loan_type": "personal", "name": "Personal Loan",
        "min_amount": 50_000, "max_amount": 50_00_000, "min_tenure": 12, "max_tenure": 72,
        "rate_min": 9.99, "rate_max": 16.50, "rate_type": "fixed",
        "rate_as_of": "2026-07-01", "processing_fee": "Up to 2% of loan amount + taxes",
        "source_url": "https://www.icici.bank.in/personal-banking/loans/personal-loan/personal-loan-interest-rates.html",
        "verified_on": "2026-11-29", "visibility": "public",
        "rules": [("employment_type", "in", "salaried,self_employed", "all")],
        "documents": [("Identity/address proof: passport or driving licence (any one valid document)", "salaried")],
    },
    {
        "bank": "HDFC Bank", "bank_type": "private", "is_demo": False,
        "loan_type": "business", "name": "Business Loan",
        "min_amount": None, "max_amount": None, "min_tenure": 12, "max_tenure": 48,
        "rate_min": 10.75, "rate_max": 22.50, "rate_type": "fixed",
        "rate_as_of": "2026-09-01", "processing_fee": "Up to 2% of loan amount",
        "source_url": "https://www.hdfc.bank.in/business-loan/interest-rates-and-charges",
        "verified_on": "2026-11-29", "visibility": "public",
        "rules": [("business_age_months", ">=", "36", "all"),
                  ("annual_turnover", ">=", "4000000", "all"),
                  ("profitable_years", ">=", "2", "all")],
        "documents": [],
    },

    # ------------------- SMARTLOAN DEMO BANK (FICTIONAL) -------------------
    # Every number here is MADE UP for testing. Never show it as real.
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "home", "name": "Demo Home Saver",
        "min_amount": 5_00_000, "max_amount": 5_00_00_000, "min_tenure": 60, "max_tenure": 360,
        "rate_min": 8.4, "rate_max": 9.9, "rate_type": "floating", "rate_as_of": None,
        "processing_fee": "0.5% (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("age", ">=", "21", "all"), ("age_at_maturity", "<=", "70", "all"),
                  ("net_monthly_income", ">=", "25000", "salaried"),
                  ("net_monthly_income", ">=", "35000", "self_employed"),
                  ("work_experience_months", ">=", "24", "all"),
                  ("ltv", "<=", "80", "all"), ("foir", "<=", "50", "all"),
                  ("credit_score", ">=", "700", "all")],
        "documents": [("PAN card", "all"), ("Address proof", "all"),
                      ("Last 3 months' salary slips", "salaried"), ("Form 16", "salaried"),
                      ("Last 2 years' ITR", "self_employed"), ("Last 6 months' bank statements", "all"),
                      ("Property documents", "all")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "home", "name": "Demo Home First (first-time buyers)",
        "min_amount": 3_00_000, "max_amount": 75_00_000, "min_tenure": 60, "max_tenure": 300,
        "rate_min": 8.9, "rate_max": 10.4, "rate_type": "floating", "rate_as_of": None,
        "processing_fee": "Nil (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("age", ">=", "21", "all"), ("age_at_maturity", "<=", "65", "all"),
                  ("net_monthly_income", ">=", "20000", "all"),
                  ("work_experience_months", ">=", "12", "all"),
                  ("ltv", "<=", "90", "all"), ("foir", "<=", "55", "all")],
        "documents": [("PAN card", "all"), ("Address proof", "all"),
                      ("Last 3 months' salary slips", "salaried"), ("Last 2 years' ITR", "self_employed"),
                      ("Property documents", "all")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "education", "name": "Demo Study India",
        "min_amount": 50_000, "max_amount": 10_00_000, "min_tenure": 12, "max_tenure": 120,
        "rate_min": 9.5, "rate_max": 11.0, "rate_type": "floating", "rate_as_of": None,
        "processing_fee": "Nil (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("studying_abroad", "in", "no", "all"), ("admission_confirmed", "in", "yes", "all"),
                  ("co_applicant_income", ">=", "25000", "all"), ("co_applicant_foir", "<=", "50", "all")],
        "documents": [("Admission letter", "all"), ("Fee structure from the institution", "all"),
                      ("Marksheets (10th, 12th, graduation)", "all"), ("Student PAN and Aadhaar (masked)", "all"),
                      ("Co-applicant's income proof", "all")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "education", "name": "Demo Study Abroad",
        "min_amount": 10_00_000, "max_amount": 1_50_00_000, "min_tenure": 12, "max_tenure": 180,
        "rate_min": 10.0, "rate_max": 12.0, "rate_type": "floating", "rate_as_of": None,
        "processing_fee": "1% (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("studying_abroad", "in", "yes", "all"), ("admission_confirmed", "in", "yes", "all"),
                  ("co_applicant_income", ">=", "50000", "all"), ("collateral_available", "in", "yes", "all"),
                  ("co_applicant_foir", "<=", "50", "all")],
        "documents": [("Admission letter (I-20 / CAS / offer letter)", "all"), ("Cost of attendance from university", "all"),
                      ("Passport", "all"), ("Test scores (GRE/IELTS etc.)", "all"),
                      ("Co-applicant's income proof", "all"), ("Collateral property documents", "all")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "vehicle", "name": "Demo Car Drive",
        "min_amount": 1_00_000, "max_amount": 1_00_00_000, "min_tenure": 12, "max_tenure": 84,
        "rate_min": 8.7, "rate_max": 10.5, "rate_type": "fixed", "rate_as_of": None,
        "processing_fee": "Rs 2,000 (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("vehicle_type", "in", "car", "all"), ("funding_pct", "<=", "90", "all"),
                  ("net_monthly_income", ">=", "25000", "all"), ("foir", "<=", "55", "all"),
                  ("age_at_maturity", "<=", "65", "all"), ("credit_score", ">=", "700", "all")],
        "documents": [("PAN card", "all"), ("Address proof", "all"), ("Proforma invoice from dealer", "all"),
                      ("Last 3 months' salary slips", "salaried"), ("Last 2 years' ITR", "self_employed")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "vehicle", "name": "Demo Two-Wheeler Easy",
        "min_amount": 20_000, "max_amount": 5_00_000, "min_tenure": 12, "max_tenure": 48,
        "rate_min": 10.0, "rate_max": 14.0, "rate_type": "fixed", "rate_as_of": None,
        "processing_fee": "Rs 500 (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("vehicle_type", "in", "two_wheeler", "all"), ("funding_pct", "<=", "95", "all"),
                  ("net_monthly_income", ">=", "12000", "all"), ("foir", "<=", "60", "all")],
        "documents": [("PAN card", "all"), ("Address proof", "all"), ("Proforma invoice from dealer", "all"),
                      ("Income proof", "all")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "personal", "name": "Demo Personal Flex (salaried only)",
        "min_amount": 50_000, "max_amount": 25_00_000, "min_tenure": 12, "max_tenure": 60,
        "rate_min": 10.5, "rate_max": 16.0, "rate_type": "fixed", "rate_as_of": None,
        "processing_fee": "1% (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("age", ">=", "21", "all"), ("age_at_maturity", "<=", "60", "all"),
                  ("net_monthly_income", ">=", "20000", "all"), ("work_experience_months", ">=", "12", "all"),
                  ("foir", "<=", "55", "all"), ("employment_type", "in", "salaried", "all")],
        "documents": [("PAN card", "all"), ("Address proof", "all"),
                      ("Last 3 months' salary slips", "all"), ("Last 3 months' bank statements", "all")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "personal", "name": "Demo Personal Plus",
        "min_amount": 1_00_000, "max_amount": 15_00_000, "min_tenure": 12, "max_tenure": 48,
        "rate_min": 12.0, "rate_max": 18.0, "rate_type": "fixed", "rate_as_of": None,
        "processing_fee": "2% (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("age", ">=", "23", "all"), ("net_monthly_income", ">=", "30000", "all"),
                  ("work_experience_months", ">=", "24", "all"), ("foir", "<=", "50", "all"),
                  ("employment_type", "in", "salaried,self_employed", "all")],
        "documents": [("PAN card", "all"), ("Address proof", "all"), ("Last 3 months' salary slips", "salaried"),
                      ("Last 2 years' ITR", "self_employed"), ("Last 6 months' bank statements", "all")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "business", "name": "Demo Biz Growth",
        "min_amount": 5_00_000, "max_amount": 75_00_000, "min_tenure": 12, "max_tenure": 60,
        "rate_min": 14.0, "rate_max": 20.0, "rate_type": "fixed", "rate_as_of": None,
        "processing_fee": "2% (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("business_age_months", ">=", "36", "all"), ("annual_turnover", ">=", "3000000", "all"),
                  ("profitable_years", ">=", "2", "all"), ("dscr", ">=", "1.25", "all"),
                  ("gst_registered", "in", "yes", "all")],
        "documents": [("Business PAN", "all"), ("GST registration and last 12 months' returns", "all"),
                      ("Last 2 years' ITR with balance sheet and P&L", "all"),
                      ("Last 12 months' bank statements", "all"), ("Udyam certificate (if any)", "all")],
    },
    {
        "bank": "SmartLoan Demo Bank", "bank_type": "private", "is_demo": True,
        "loan_type": "business", "name": "Demo Biz Start (young businesses)",
        "min_amount": 1_00_000, "max_amount": 20_00_000, "min_tenure": 12, "max_tenure": 36,
        "rate_min": 16.0, "rate_max": 22.0, "rate_type": "fixed", "rate_as_of": None,
        "processing_fee": "2.5% (demo)", "source_url": "demo", "verified_on": None, "visibility": "demo",
        "rules": [("business_age_months", ">=", "12", "all"), ("annual_turnover", ">=", "1000000", "all"),
                  ("dscr", ">=", "1.5", "all"), ("gst_registered", "in", "yes", "all")],
        "documents": [("Business PAN", "all"), ("GST registration", "all"),
                      ("Last 12 months' bank statements", "all"), ("Owner's PAN and address proof", "all")],
    },
]


# ==================================================================
# PART 2: QUESTIONS FOR EACH LOAN TYPE
# ==================================================================
# Each question: (key, question text, kind, options)
#   kind: "money", "number", "choice"
# You can press Enter to skip any question - it becomes "missing".

COMMON_PERSON = [
    ("employment_type", "Are you salaried or self-employed?", "choice", ["salaried", "self_employed"]),
    ("age", "Your age (years)", "number", None),
    ("net_monthly_income", "Your monthly take-home income (Rs)", "money", None),
    ("existing_emis", "Total EMIs you already pay every month (Rs, 0 if none)", "money", None),
    ("work_experience_months", "Total work experience (months)", "number", None),
    ("credit_score", "Your CIBIL score, if you know it (Enter to skip)", "number", None),
]

QUESTIONS = {
    "home": COMMON_PERSON + [
        ("property_price", "Price of the property (Rs)", "money", None),
        ("loan_amount", "Loan amount you need (Rs)", "money", None),
        ("tenure_months", "Loan period (months, e.g. 240 = 20 years)", "number", None),
    ],
    "education": [
        ("age", "Student's age (years)", "number", None),
        ("studying_abroad", "Studying abroad?", "choice", ["yes", "no"]),
        ("admission_confirmed", "Admission confirmed?", "choice", ["yes", "no"]),
        ("total_course_cost", "Total cost: fees + living + travel (Rs)", "money", None),
        ("own_funds", "Scholarships + family savings available (Rs)", "money", None),
        ("co_applicant_income", "Co-applicant's (parent's) monthly take-home income (Rs)", "money", None),
        ("co_applicant_emis", "Co-applicant's existing EMIs per month (Rs, 0 if none)", "money", None),
        ("collateral_available", "Can you offer property as collateral?", "choice", ["yes", "no"]),
        ("loan_amount", "Loan amount you need (Rs, Enter = use the funding gap)", "money", None),
        ("tenure_months", "Repayment period after the course (months)", "number", None),
    ],
    "vehicle": COMMON_PERSON + [
        ("vehicle_type", "Car or two-wheeler?", "choice", ["car", "two_wheeler"]),
        ("vehicle_condition", "New or used?", "choice", ["new", "used"]),
        ("on_road_price", "On-road price (Rs)", "money", None),
        ("loan_amount", "Loan amount you need (Rs)", "money", None),
        ("tenure_months", "Loan period (months)", "number", None),
    ],
    "personal": COMMON_PERSON + [
        ("loan_amount", "Loan amount you need (Rs)", "money", None),
        ("tenure_months", "Loan period (months)", "number", None),
    ],
    "business": [
        ("age", "Owner's age (years)", "number", None),
        ("business_age_months", "How long has the business been running? (months)", "number", None),
        ("annual_turnover", "Yearly turnover (Rs)", "money", None),
        ("annual_profit", "Yearly net profit (Rs)", "money", None),
        ("profitable_years", "How many of the last years was it profitable? (number)", "number", None),
        ("gst_registered", "Is the business GST registered?", "choice", ["yes", "no"]),
        ("existing_annual_loan_payments", "Yearly payments on existing business loans (Rs, 0 if none)", "money", None),
        ("credit_score", "Owner's CIBIL score, if known (Enter to skip)", "number", None),
        ("loan_amount", "Loan amount you need (Rs)", "money", None),
        ("tenure_months", "Loan period (months)", "number", None),
    ],
}

# What each loan type is checked on, in plain words (Engine 1 goes through these)
CHECKS = {
    "home": ["age", "age_at_maturity", "employment_type", "net_monthly_income", "work_experience_months",
             "ltv", "foir", "credit_score"],
    "education": ["studying_abroad", "admission_confirmed", "co_applicant_income", "co_applicant_foir",
                  "collateral_available", "credit_score"],
    "vehicle": ["vehicle_type", "vehicle_condition", "age_at_maturity", "net_monthly_income",
                "funding_pct", "foir", "credit_score"],
    "personal": ["age", "age_at_maturity", "employment_type", "net_monthly_income",
                 "work_experience_months", "foir", "credit_score"],
    "business": ["business_age_months", "annual_turnover", "profitable_years", "gst_registered",
                 "dscr", "credit_score"],
}

LABELS = {
    "age": "Age", "age_at_maturity": "Age when the loan ends", "employment_type": "Type of employment",
    "net_monthly_income": "Monthly take-home income", "work_experience_months": "Work experience (months)",
    "ltv": "Loan as % of property price (LTV)", "foir": "Share of income going to EMIs (FOIR %)",
    "credit_score": "Credit score (CIBIL)", "studying_abroad": "Studying abroad",
    "admission_confirmed": "Admission confirmed", "co_applicant_income": "Co-applicant's monthly income",
    "co_applicant_foir": "Co-applicant's EMI share of income (%)", "collateral_available": "Collateral offered",
    "vehicle_type": "Vehicle type", "vehicle_condition": "New or used",
    "funding_pct": "Loan as % of on-road price", "business_age_months": "Business age (months)",
    "annual_turnover": "Yearly turnover", "profitable_years": "Profitable years",
    "gst_registered": "GST registered", "dscr": "Debt cover ratio (DSCR)",
}

LOAN_TYPES = ["home", "education", "vehicle", "personal", "business"]


# ==================================================================
# PART 3: DATABASE
# ==================================================================
# The catalogue above is saved into smartloan.db (a database in one file).
# Later, the app's admin screen will edit the database directly.

def create_database(db_file=DB_FILE):
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
    DROP TABLE IF EXISTS product_documents; DROP TABLE IF EXISTS criteria;
    DROP TABLE IF EXISTS products; DROP TABLE IF EXISTS banks;
    CREATE TABLE banks (id INTEGER PRIMARY KEY, name TEXT UNIQUE, bank_type TEXT, is_demo INTEGER);
    CREATE TABLE products (
        id INTEGER PRIMARY KEY, bank_id INTEGER REFERENCES banks(id), loan_type TEXT, name TEXT,
        min_amount REAL, max_amount REAL, min_tenure INTEGER, max_tenure INTEGER,
        rate_min REAL, rate_max REAL, rate_type TEXT, rate_as_of TEXT, processing_fee TEXT,
        source_url TEXT, verified_on TEXT, visibility TEXT);
    CREATE TABLE criteria (id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id),
        field TEXT, operator TEXT, value TEXT, applies_to TEXT);
    CREATE TABLE product_documents (id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products(id),
        document TEXT, applies_to TEXT);
    CREATE TABLE IF NOT EXISTS audit_log (id INTEGER PRIMARY KEY, happened_at TEXT, who TEXT,
        action TEXT, details TEXT);
    """)
    for item in CATALOGUE:
        conn.execute("INSERT OR IGNORE INTO banks (name, bank_type, is_demo) VALUES (?, ?, ?)",
                     (item["bank"], item["bank_type"], int(item["is_demo"])))
        bank_id = conn.execute("SELECT id FROM banks WHERE name = ?", (item["bank"],)).fetchone()["id"]
        cur = conn.execute("""INSERT INTO products (bank_id, loan_type, name, min_amount, max_amount,
            min_tenure, max_tenure, rate_min, rate_max, rate_type, rate_as_of, processing_fee,
            source_url, verified_on, visibility) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (bank_id, item["loan_type"], item["name"], item["min_amount"], item["max_amount"],
             item["min_tenure"], item["max_tenure"], item["rate_min"], item["rate_max"],
             item["rate_type"], item["rate_as_of"], item["processing_fee"],
             item["source_url"], item["verified_on"], item["visibility"]))
        for field, op, value, applies in item["rules"]:
            conn.execute("INSERT INTO criteria (product_id, field, operator, value, applies_to) VALUES (?,?,?,?,?)",
                         (cur.lastrowid, field, op, value, applies))
        for doc, applies in item["documents"]:
            conn.execute("INSERT INTO product_documents (product_id, document, applies_to) VALUES (?,?,?)",
                         (cur.lastrowid, doc, applies))
    conn.execute("INSERT INTO audit_log (happened_at, who, action, details) VALUES (?,?,?,?)",
                 (datetime.now().isoformat(timespec="seconds"), "setup-script", "load_catalogue",
                  f"Loaded {len(CATALOGUE)} products"))
    conn.commit()
    return conn


def get_products(conn, loan_type):
    """All products of one loan type, each with its rules and documents."""
    rows = conn.execute("""SELECT p.*, b.name AS bank, b.is_demo FROM products p
                           JOIN banks b ON b.id = p.bank_id WHERE p.loan_type = ?
                           ORDER BY b.is_demo, b.name""", (loan_type,)).fetchall()
    products = []
    for row in rows:
        p = dict(row)
        p["rules"] = [dict(r) for r in conn.execute("SELECT * FROM criteria WHERE product_id = ?", (p["id"],))]
        p["documents"] = [dict(d) for d in conn.execute("SELECT * FROM product_documents WHERE product_id = ?", (p["id"],))]
        products.append(p)
    return products


# ==================================================================
# PART 4: ENGINE 1 - BANK RULES CHECKER
# ==================================================================
MET, NOT_MET, MISSING, NOT_PUBLISHED = "MET", "NOT MET", "MISSING INFO", "NOT PUBLISHED"


def work_out_values(answers, product):
    """Turns your answers into the numbers banks check (age at loan end, FOIR, LTV...)."""
    v = dict(answers)
    months, loan, rate = answers.get("tenure_months"), answers.get("loan_amount"), product["rate_max"]

    if answers.get("age") is not None and months:
        v["age_at_maturity"] = answers["age"] + months / 12

    # New EMI - at the bank's HIGHEST published rate, to be on the safe side.
    # Education loans: interest that builds up during the course (simple interest,
    # "moratorium_years") is added to the amount repaid afterwards.
    if loan and months and rate:
        repay_amount = loan * (1 + rate / 100 * answers.get("moratorium_years", 0))
        v["new_emi"] = calculate_emi(repay_amount, rate, months)

    # FOIR uses the household income lenders usually consider: applicant + co-applicant
    if "new_emi" in v and answers.get("net_monthly_income"):
        household = answers["net_monthly_income"] + (answers.get("co_applicant_income") or 0)
        v["foir"] = foir(answers.get("existing_emis", 0) + v["new_emi"], household)
    if "new_emi" in v and answers.get("co_applicant_income"):
        v["co_applicant_foir"] = foir(answers.get("co_applicant_emis", 0) + v["new_emi"],
                                      answers["co_applicant_income"])
    if loan and answers.get("property_price"):
        v["ltv"] = ltv(loan, answers["property_price"])
    if loan and answers.get("on_road_price"):
        v["funding_pct"] = loan / answers["on_road_price"] * 100
    if "new_emi" in v and answers.get("annual_profit") is not None:
        v["dscr"] = dscr(answers["annual_profit"],
                         answers.get("existing_annual_loan_payments", 0) + v["new_emi"] * 12)
    return v


def passes(your_value, operator, rule_value):
    if operator == "in":
        return str(your_value) in rule_value.split(",")
    if operator == ">=":
        return float(your_value) >= float(rule_value)
    if operator == "<=":
        return float(your_value) <= float(rule_value)
    raise ValueError(f"Unknown operator {operator}")


def check_product(answers, product):
    """ENGINE 1 for one product. Returns a list of results + an overall label."""
    values = work_out_values(answers, product)
    who = answers.get("employment_type", "all")
    rules = [r for r in product["rules"] if r["applies_to"] in ("all", who)]
    results = []

    for field in CHECKS[product["loan_type"]]:
        field_rules = [r for r in rules if r["field"] == field]
        if not field_rules:
            results.append((field, NOT_PUBLISHED, "No published rule from this bank"))
            continue
        for rule in field_rules:
            mine = values.get(field)
            rule_text = f"{rule['operator']} {show(rule['value'])}"
            if mine is None:
                results.append((field, MISSING, f"Bank rule {rule_text} - answer needed"))
            else:
                ok = passes(mine, rule["operator"], rule["value"])
                results.append((field, MET if ok else NOT_MET, f"Yours {show(mine)} | bank rule {rule_text}"))

    # The product's own amount and tenure limits
    loan, months = answers.get("loan_amount"), answers.get("tenure_months")
    if loan:
        lo, hi = product["min_amount"], product["max_amount"]
        if lo is None and hi is None:
            results.append(("loan_amount", NOT_PUBLISHED, "Loan limits not published"))
        else:
            ok = (lo is None or loan >= lo) and (hi is None or loan <= hi)
            results.append(("loan_amount", MET if ok else NOT_MET,
                            f"Yours {rupees(loan)} | allowed {rupees(lo) if lo else '?'} to {rupees(hi) if hi else '?'}"))
    if months:
        lo, hi = product["min_tenure"], product["max_tenure"]
        if lo is None and hi is None:
            results.append(("tenure", NOT_PUBLISHED, "Tenure limits not published"))
        else:
            ok = (lo is None or months >= lo) and (hi is None or months <= hi)
            results.append(("tenure", MET if ok else NOT_MET, f"Yours {months} months | allowed {lo or '?'} to {hi or '?'}"))

    counts = {s: sum(1 for r in results if r[1] == s) for s in (MET, NOT_MET, MISSING, NOT_PUBLISHED)}
    if counts[NOT_MET]:
        overall = f"Doesn't match {counts[NOT_MET]} published rule(s)"
    elif counts[MISSING]:
        overall = "Need more answers"
    elif counts[MET] == 0:
        overall = "Not enough published information"
    else:
        overall = f"Seems to match its {counts[MET]} published rule(s)"
        if counts[NOT_PUBLISHED]:
            overall += f" ({counts[NOT_PUBLISHED]} not published)"
    return {"overall": overall, "results": results, "counts": counts, "values": values}


def show(value):
    """Makes numbers easy to read: money in Rs, small decimals with 2 places."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)                      # words like "salaried" or "yes"
    if number >= 10000:
        return rupees(number)
    if number != int(number) or 0 < number < 10:
        return f"{number:.2f}".rstrip("0").rstrip(".")
    return str(int(number))


# ==================================================================
# PART 5: ENGINE 3 - AFFORDABILITY + REALISTIC FIXES
# ==================================================================

def affordability(answers, product):
    """EMI at the bank's lowest and highest rates, total interest, and what it means."""
    loan, months = answers.get("loan_amount"), answers.get("tenure_months")
    if not (loan and months and product["rate_min"]):
        return None
    low = calculate_emi(loan, product["rate_min"], months)
    high = calculate_emi(loan, product["rate_max"], months)
    return {"emi_low": low, "emi_high": high,
            "interest_low": low * months - loan, "interest_high": high * months - loan}


def suggest_fixes(answers, product, check):
    """For rules not met, work out a concrete change that would meet them."""
    fixes = []
    months, rate = answers.get("tenure_months"), product["rate_max"]
    for field, status, _ in check["results"]:
        if status != NOT_MET:
            continue
        rule = next((r for r in product["rules"] if r["field"] == field), None)

        if field == "foir" and rule and months and answers.get("net_monthly_income"):
            room = float(rule["value"]) / 100 * answers["net_monthly_income"] - answers.get("existing_emis", 0)
            if room > 0:
                fixes.append(f"Borrow up to about {rupees_short(max_loan_for_emi(room, rate, months))} "
                             f"(instead of {rupees_short(answers['loan_amount'])}) to keep EMIs within "
                             f"{rule['value']}% of income - or close an existing loan, or add a co-applicant.")
            else:
                fixes.append("Your existing EMIs already use up the bank's limit. Closing a loan first would help most.")
        elif field == "ltv" and rule and answers.get("property_price"):
            max_loan = float(rule["value"]) / 100 * answers["property_price"]
            fixes.append(f"Increase your down payment so the loan is at most {rupees_short(max_loan)} "
                         f"({rule['value']}% of the property price).")
        elif field == "funding_pct" and rule and answers.get("on_road_price"):
            max_loan = float(rule["value"]) / 100 * answers["on_road_price"]
            fixes.append(f"Pay more upfront so the loan is at most {rupees_short(max_loan)}.")
        elif field == "age_at_maturity" and rule and answers.get("age") is not None:
            max_months = int((float(rule["value"]) - answers["age"]) * 12)
            if max_months > 0:
                fixes.append(f"Choose a loan period of at most {max_months} months, so it ends by age {rule['value']}.")
        elif field == "dscr" and rule and months:
            yearly_room = answers.get("annual_profit", 0) / float(rule["value"]) - answers.get("existing_annual_loan_payments", 0)
            if yearly_room > 0:
                fixes.append(f"A loan of about {rupees_short(max_loan_for_emi(yearly_room / 12, rate, months))} "
                             f"would keep profit at {rule['value']}x the loan payments.")
        elif field == "co_applicant_foir":
            fixes.append("Add a second co-applicant, reduce the loan, or choose a longer repayment period.")
        elif field == "credit_score":
            fixes.append("Improve your credit score: pay every EMI and card bill on time and keep card use low.")
        elif field == "loan_amount":
            fixes.append("Change the loan amount to fit this product's limits, or look at another product.")
        elif field == "tenure":
            fixes.append("Pick a loan period within this product's limits.")
    return fixes


# ==================================================================
# PART 6: PRINTING RESULTS
# ==================================================================

def stale_note(product):
    if product["rate_as_of"]:
        days = (TODAY - date.fromisoformat(product["rate_as_of"])).days
        if days > 180:
            return f"  ! Rate is from {product['rate_as_of']} - may be out of date"
    return ""


def print_catalogue(products):
    print(f"\n{'#':<3}{'Bank':<24}{'Product':<44}{'Rate % p.a.':<14}")
    print("-" * 85)
    for i, p in enumerate(products, 1):
        rate = f"{p['rate_min']}-{p['rate_max']}" if p["rate_min"] else "Not published"
        bank = p["bank"] + (" *" if p["is_demo"] else "")
        print(f"{i:<3}{bank[:23]:<24}{p['name'][:43]:<44}{rate:<14}")
    print("* = fictional Demo Bank (made-up rules for testing)")


def print_summary(answers, products):
    """'Show me all' view: every product of this loan type, checked at once."""
    print("\n" + "=" * 85)
    print("HOW YOUR PROFILE COMPARES WITH EACH PRODUCT'S PUBLISHED RULES")
    print("=" * 85)
    print(f"{'#':<3}{'Product':<46}{'Met':>4}{'Not':>5}{'Miss':>6}{'N/P':>5}   Result")
    for i, p in enumerate(products, 1):
        c = check_product(answers, p)
        n = c["counts"]
        name = f"{p['bank'][:14]} - {p['name']}"[:45]
        print(f"{i:<3}{name:<46}{n[MET]:>4}{n[NOT_MET]:>5}{n[MISSING]:>6}{n[NOT_PUBLISHED]:>5}   {c['overall']}")
    print("(Met / Not met / Missing info / Not published)")


def print_report(answers, product):
    check = check_product(answers, product)
    print("\n" + "=" * 85)
    print(f"{product['bank']} - {product['name']}")
    if product["is_demo"]:
        print("FICTIONAL DEMO BANK - these rules are made up for testing")
    else:
        print(f"Source: {product['source_url']}  (checked {product['verified_on']})")
    print("-" * 85)

    print(f"\n[ENGINE 1 - BANK RULES]  {check['overall']}")
    print("This is a preliminary check, NOT a bank decision.")
    for field, status, explain in check["results"]:
        label = LABELS.get(field, field.replace("_", " ").capitalize())
        print(f"  [{status:<13}] {label:<40} {explain}")
    if check["counts"][NOT_PUBLISHED]:
        print("  'Not published' = the bank may still check this. Ask the bank directly.")

    print("\n[ENGINE 3 - AFFORDABILITY]")
    a = affordability(answers, product)
    if a is None:
        print("  Need loan amount, loan period and a published rate to estimate EMI.")
    else:
        print(f"  Estimated EMI : {rupees(a['emi_low'])} to {rupees(a['emi_high'])} per month "
              f"(at {product['rate_min']}% to {product['rate_max']}%)")
        print(f"  Total interest: {rupees_short(a['interest_low'])} to {rupees_short(a['interest_high'])}")
        v = check["values"]
        if "foir" in v:
            print(f"  Your EMIs would take {v['foir']:.1f}% of your income "
                  f"(Rs {v['foir']:.0f} of every Rs 100 you earn).")
        if "co_applicant_foir" in v:
            print(f"  Co-applicant's EMIs would take {v['co_applicant_foir']:.1f}% of their income.")
        if "dscr" in v and v["dscr"]:
            print(f"  Business profit covers yearly loan payments {v['dscr']:.2f} times."
                  + ("  (Below 1 means profit doesn't fully cover the payments.)" if v["dscr"] < 1 else ""))
        print("  Rates shown are the bank's published range - your actual rate is set by the bank.")
    if product["processing_fee"]:
        print(f"  Processing fee: {product['processing_fee']}")
    if stale_note(product):
        print(stale_note(product))

    fixes = suggest_fixes(answers, product, check)
    if fixes:
        print("\n[WHAT COULD HELP]  (no guarantee of approval)")
        for f in fixes:
            print(f"  - {f}")

    print("\n[DOCUMENTS]")
    docs = [d["document"] for d in product["documents"]
            if d["applies_to"] in ("all", answers.get("employment_type", "all"))]
    if docs:
        for d in docs:
            print(f"  - {d}")
    else:
        print("  Not published here - check the bank's official website.")


# ==================================================================
# PART 7: ASKING QUESTIONS IN THE TERMINAL
# ==================================================================

def ask(question, kind, options):
    while True:
        if kind == "choice":
            text = input(f"  {question} ({' / '.join(options)}): ").strip().lower()
            if text == "":
                return None
            if text in options:
                return text
            print(f"    Please type one of: {', '.join(options)}")
        else:
            text = input(f"  {question}: ").strip().replace(",", "")
            if text == "":
                return None
            try:
                number = float(text)
                if number < 0:
                    raise ValueError
                return int(number) if number == int(number) else number
            except ValueError:
                print("    Please type a number (or press Enter to skip).")


def ask_all(loan_type):
    print(f"\nAnswer a few questions about your {loan_type} loan. Press Enter to skip any.\n")
    answers = {}
    for key, question, kind, options in QUESTIONS[loan_type]:
        if key == "loan_amount" and loan_type == "education" and answers.get("total_course_cost"):
            gap = funding_gap(answers["total_course_cost"], answers.get("own_funds") or 0)
            print(f"  (Your funding gap is {rupees(gap)})")
        value = ask(question, kind, options)
        if value is not None:
            answers[key] = value
    if loan_type == "education" and "loan_amount" not in answers and answers.get("total_course_cost"):
        answers["loan_amount"] = funding_gap(answers["total_course_cost"], answers.get("own_funds") or 0)
    return answers


# ==================================================================
# PART 8: SAMPLE PEOPLE (quick demo without typing)
# ==================================================================
SAMPLES = {
    "home": {"employment_type": "salaried", "age": 32, "net_monthly_income": 95_000, "existing_emis": 6_000,
             "work_experience_months": 60, "property_price": 60_00_000, "loan_amount": 45_00_000,
             "tenure_months": 240},
    "education": {"age": 22, "studying_abroad": "yes", "admission_confirmed": "yes",
                  "total_course_cost": 45_00_000, "own_funds": 10_00_000, "co_applicant_income": 1_20_000,
                  "co_applicant_emis": 15_000, "collateral_available": "yes", "loan_amount": 35_00_000,
                  "tenure_months": 120},
    "vehicle": {"employment_type": "salaried", "age": 28, "net_monthly_income": 60_000, "existing_emis": 0,
                "credit_score": 760, "vehicle_type": "car", "vehicle_condition": "new",
                "on_road_price": 9_00_000, "loan_amount": 8_50_000, "tenure_months": 60},
    "personal": {"employment_type": "self_employed", "age": 52, "net_monthly_income": 40_000,
                 "existing_emis": 12_000, "loan_amount": 5_00_000, "tenure_months": 60},
    "business": {"age": 41, "business_age_months": 30, "annual_turnover": 55_00_000, "annual_profit": 6_00_000,
                 "profitable_years": 2, "gst_registered": "yes", "existing_annual_loan_payments": 1_20_000,
                 "loan_amount": 15_00_000, "tenure_months": 36},
}


# ==================================================================
# PART 9: SELF-CHECKS
# ==================================================================

def run_checks():
    conn = create_database(":memory:")
    for t in LOAN_TYPES:
        assert len(get_products(conn, t)) >= 2, f"Need at least 2 {t} products"

    demo_home = next(p for p in get_products(conn, "home") if p["name"] == "Demo Home Saver")
    good = {"employment_type": "salaried", "age": 30, "net_monthly_income": 1_50_000, "existing_emis": 0,
            "work_experience_months": 36, "credit_score": 780, "property_price": 50_00_000,
            "loan_amount": 30_00_000, "tenure_months": 240}
    assert check_product(good, demo_home)["overall"].startswith("Seems to match")
    assert "Doesn't match" in check_product(dict(good, age=55), demo_home)["overall"], "Age-at-end rule failed"
    assert "Doesn't match" in check_product(dict(good, loan_amount=45_00_000), demo_home)["overall"], "LTV rule failed"
    no_score = dict(good)
    del no_score["credit_score"]
    assert check_product(no_score, demo_home)["overall"] == "Need more answers", "Missing info failed"

    # A real bank with no published rules must NOT say "matches"
    hdfc_home = next(p for p in get_products(conn, "home") if p["bank"] == "HDFC Bank")
    assert check_product(good, hdfc_home)["overall"] == "Not enough published information"

    # The FOIR fix should actually bring FOIR within the limit
    tight = dict(good, net_monthly_income=50_000)
    check = check_product(tight, demo_home)
    assert any("Borrow up to" in f for f in suggest_fixes(tight, demo_home, check)), "FOIR fix missing"
    room = 0.50 * 50_000
    assert abs(calculate_emi(max_loan_for_emi(room, 9.9, 240), 9.9, 240) - room) < 0.01

    # Business DSCR and education co-applicant FOIR get calculated
    biz = next(p for p in get_products(conn, "business") if p["name"] == "Demo Biz Growth")
    assert "dscr" in check_product(SAMPLES["business"], biz)["values"]
    edu = next(p for p in get_products(conn, "education") if p["name"] == "Demo Study Abroad")
    assert "co_applicant_foir" in check_product(SAMPLES["education"], edu)["values"]

    # Self-employed don't get salaried-only documents
    docs = [d["document"] for d in demo_home["documents"] if d["applies_to"] in ("all", "self_employed")]
    assert "Form 16" not in docs
    conn.close()
    print("All checks passed - catalogue, rules checker and affordability work.")


# ==================================================================
# PART 10: MAIN MENU
# ==================================================================

def run_check(conn, loan_type, answers):
    products = get_products(conn, loan_type)
    print_summary(answers, products)
    choice = input("\nType a product number for the full report (Enter = all): ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(products):
        print_report(answers, products[int(choice) - 1])
    else:
        for p in products:
            print_report(answers, p)


def main():
    run_checks()
    conn = create_database()
    print("\n" + "=" * 85)
    print("SMARTLOAN - Your Loan Journey, Made Smarter")
    print("Preliminary checks only. SmartLoan is not a bank and cannot guarantee approval.")
    print("=" * 85)

    while True:
        print("\nWhat would you like to do?")
        for i, t in enumerate(LOAN_TYPES, 1):
            print(f"  {i}. Check {'an' if t == 'education' else 'a'} {t} loan")
        print("  6. See all products in the catalogue")
        print("  7. Quick demo with a sample person")
        print("  0. Exit")
        pick = input("Your choice: ").strip()

        if pick == "0":
            print("Goodbye!")
            break
        elif pick in ("1", "2", "3", "4", "5"):
            loan_type = LOAN_TYPES[int(pick) - 1]
            print_catalogue(get_products(conn, loan_type))
            run_check(conn, loan_type, ask_all(loan_type))
        elif pick == "6":
            for t in LOAN_TYPES:
                print(f"\n--- {t.upper()} LOANS ---")
                print_catalogue(get_products(conn, t))
        elif pick == "7":
            t = input("Which loan type? (home/education/vehicle/personal/business): ").strip().lower()
            if t in SAMPLES:
                print(f"\nSample person: {SAMPLES[t]}")
                run_check(conn, t, SAMPLES[t])
            else:
                print("Please type one of the five loan types.")
        else:
            print("Please type a number from the menu.")
    conn.close()


if __name__ == "__main__":
    main()
