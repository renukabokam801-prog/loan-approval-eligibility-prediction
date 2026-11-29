# =====================================================================
#  SmartLoan  -  Your financial goals deserve a smarter beginning.
#  Main Streamlit application (one file)
#
#  Start it with:   python run_smartloan.py
#  (or:             python -m streamlit run src/streamlit_app.py)
#
#  Uses, from the same src/ folder:
#    app.py                -> lender catalogue + rules checker (Engine 1)
#    smartloan_finance.py  -> EMI and ratio maths
#  Uses, from your project (read-only, never changed):
#    models/baseline_logistic_regression.pkl   -> your trained model
#    data/*.csv                                -> your loan dataset (for the model check)
# =====================================================================

import json
import math
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

import app as engine
from smartloan_finance import calculate_emi, foir, payment_table, rupees, rupees_short

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
MODEL_FILE = ROOT / "models" / "baseline_logistic_regression.pkl"
DATA_DIR = ROOT / "data"
REPORTS_DB = ROOT / "smartloan_reports.db"

st.set_page_config(page_title="SmartLoan", page_icon="🌿", layout="wide")


# =====================================================================
# 1. DESIGN  (white + deep forest green + emerald)
# =====================================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@600;700;800&family=Inter:wght@400;500;600&display=swap');
:root { --forest:#0B3B2C; --emerald:#0F8A5F; --mint:#E7F4EC; --ink:#10221B; --muted:#5E7268; --line:#DCE8E1;
        --amber:#B7791F; --rose:#B4424C; }
html, body, .stMarkdown, p, li, label, input, textarea, button { font-family:'Inter',sans-serif; }
h1,h2,h3,h4 { font-family:'Manrope',sans-serif !important; color:var(--ink); letter-spacing:-0.015em; }
.stApp { background:#FFFFFF; }
#MainMenu, footer, header [data-testid="stToolbar"] { visibility:hidden; }
.block-container { padding-top:1.4rem; max-width:1180px; }
section[data-testid="stSidebar"] { background:var(--forest); }
section[data-testid="stSidebar"] * { color:#E9F3EE !important; }
section[data-testid="stSidebar"] [role="radiogroup"] label { padding:6px 4px; }

.hero { position:relative; border-radius:22px; overflow:hidden; min-height:420px; display:flex; align-items:center;
        background:linear-gradient(115deg,#082A1F 0%,#0B3B2C 55%,#0F5A40 100%); margin-bottom:26px; }
.hero svg.scene { position:absolute; right:0; bottom:0; height:100%; width:62%; opacity:.9; }
.hero .copy { position:relative; z-index:2; padding:56px 48px; max-width:600px; }
.hero h1 { color:#fff !important; font-size:46px; line-height:1.06; margin:0 0 16px 0; }
.hero p { color:#CFE6DA; font-size:18px; line-height:1.55; margin:0 0 8px 0; }
.hero .pill { display:inline-block; background:rgba(255,255,255,.1); color:#9FE3C4; border:1px solid rgba(159,227,196,.35);
              padding:5px 12px; border-radius:999px; font-size:13px; font-weight:600; margin-bottom:18px; }

.journey { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin:6px 0 22px 0; }
.journey span { background:var(--mint); color:var(--forest); padding:8px 14px; border-radius:999px; font-weight:600; font-size:14px; }
.journey b { color:#9DB5A9; }

.card { background:#fff; border:1px solid var(--line); border-radius:16px; padding:22px; height:100%;
        transition:box-shadow .2s, transform .2s; }
.card:hover { box-shadow:0 10px 28px rgba(11,59,44,.08); transform:translateY(-2px); }
.card h4 { margin:10px 0 6px 0; font-size:18px; }
.card p { color:var(--muted); font-size:14.5px; margin:0; line-height:1.5; }
.icon { width:46px; height:46px; border-radius:12px; background:var(--mint); display:flex; align-items:center; justify-content:center; }
.muted { color:var(--muted); font-size:13.5px; }
.section-title { font-family:'Manrope',sans-serif; font-weight:700; font-size:13px; color:var(--emerald);
                 text-transform:none; margin:18px 0 6px 0; }

.badge { display:inline-block; padding:3px 10px; border-radius:999px; font-size:12.5px; font-weight:600; white-space:nowrap; }
.b-good { background:#E3F4EA; color:#0B6B47; } .b-bad { background:#FBEAEC; color:#9B2F39; }
.b-warn { background:#FFF4E2; color:#8A5A12; } .b-info { background:#EEF2F0; color:#4F6359; }

.row { display:flex; justify-content:space-between; align-items:center; gap:12px; padding:11px 2px; border-bottom:1px solid #EEF4F0; }
.row:last-child { border-bottom:none; }
.row .name { font-weight:500; color:var(--ink); } .row .sub { color:var(--muted); font-size:13px; }

.note { background:#F6FAF8; border-left:4px solid var(--emerald); padding:12px 16px; border-radius:10px; color:#33463D; font-size:14.5px; margin:10px 0; }
.warnbox { background:#FFF8EC; border-left:4px solid var(--amber); padding:12px 16px; border-radius:10px; color:#5C4413; font-size:14.5px; margin:10px 0; }

.ring { width:132px; height:132px; border-radius:50%; display:flex; align-items:center; justify-content:center; margin:0 auto; }
.ring .inner { width:104px; height:104px; border-radius:50%; background:#fff; display:flex; flex-direction:column; align-items:center; justify-content:center; }
.ring .num { font-family:'Manrope',sans-serif; font-size:30px; font-weight:800; color:var(--ink); line-height:1; }
.ring .lbl { font-size:12px; color:var(--muted); margin-top:4px; }
.ring-title { text-align:center; font-weight:600; margin-top:10px; color:var(--ink); }
.ring-sub { text-align:center; font-size:13px; color:var(--muted); }

.report-head { background:linear-gradient(115deg,#0B3B2C,#0F5A40); color:#fff; border-radius:18px; padding:28px 30px; margin-bottom:18px; }
.report-head h2 { color:#fff !important; margin:4px 0 6px 0; }
.report-head p { color:#CFE6DA; margin:0; }

.steps { display:flex; gap:6px; margin:4px 0 18px 0; flex-wrap:wrap; }
.steps div { flex:1; min-width:90px; padding:9px 10px; border-radius:10px; font-size:13px; font-weight:600; text-align:center;
             background:#F1F6F3; color:#7D9187; }
.steps div.done { background:var(--mint); color:var(--forest); }
.steps div.now { background:var(--forest); color:#fff; }

div[data-testid="stMetricValue"] { font-family:'Manrope',sans-serif; color:var(--ink); }
.stButton > button, .stFormSubmitButton > button { border-radius:10px; font-weight:600; border:1px solid var(--line); }
.stButton > button[kind="primary"] { background:var(--emerald); border:none; color:#fff; }
.stButton > button[kind="primary"]:hover { background:#0B7550; color:#fff; }
</style>
""", unsafe_allow_html=True)

ICONS = {
    "home": '<path d="M4 11 12 4l8 7v9h-5v-6H9v6H4z"/>',
    "education": '<path d="M2 9 12 4l10 5-10 5zM6 11v5c3 2.5 9 2.5 12 0v-5"/>',
    "vehicle": '<path d="M3 14l2-5h14l2 5v4h-2a2 2 0 0 1-4 0H9a2 2 0 0 1-4 0H3zM6 14h12"/>',
    "personal": '<path d="M3 7h18v12H3zM3 11h18M16 15h2"/>',
    "business": '<path d="M4 20V9h16v11zM9 9V5h6v4M4 14h16"/>',
}


def icon(name, size=24):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="#0B3B2C" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


HERO_SCENE = """
<svg class="scene" viewBox="0 0 600 420" preserveAspectRatio="xMaxYMax slice" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0F5A40" stop-opacity="0"/><stop offset="1" stop-color="#062419" stop-opacity=".6"/></linearGradient>
    <linearGradient id="stone" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#D9EDE3"/><stop offset="1" stop-color="#A8CDBB"/></linearGradient>
  </defs>
  <g opacity=".35" fill="#1C6B4E">
    <rect x="20" y="150" width="60" height="270"/><rect x="90" y="110" width="44" height="310"/>
    <rect x="520" y="130" width="70" height="290"/><rect x="470" y="190" width="40" height="230"/>
  </g>
  <g fill="#9FE3C4" opacity=".25">
    <rect x="32" y="170" width="8" height="10"/><rect x="52" y="170" width="8" height="10"/><rect x="32" y="200" width="8" height="10"/>
    <rect x="100" y="130" width="7" height="9"/><rect x="118" y="130" width="7" height="9"/><rect x="100" y="160" width="7" height="9"/>
    <rect x="532" y="150" width="8" height="10"/><rect x="556" y="150" width="8" height="10"/><rect x="532" y="180" width="8" height="10"/>
  </g>
  <polygon points="150,170 330,92 510,170" fill="url(#stone)"/>
  <polygon points="190,160 330,104 470,160" fill="#0B3B2C" opacity=".18"/>
  <rect x="160" y="170" width="340" height="18" fill="#E6F3EC"/>
  <g fill="url(#stone)">
    <rect x="180" y="190" width="22" height="168"/><rect x="226" y="190" width="22" height="168"/>
    <rect x="272" y="190" width="22" height="168"/><rect x="366" y="190" width="22" height="168"/>
    <rect x="412" y="190" width="22" height="168"/><rect x="458" y="190" width="22" height="168"/>
  </g>
  <rect x="306" y="250" width="48" height="108" rx="24" fill="#0B3B2C" opacity=".55"/>
  <rect x="150" y="358" width="360" height="14" fill="#CFE6DA"/>
  <rect x="136" y="372" width="388" height="14" fill="#B7D8C8"/>
  <rect x="120" y="386" width="420" height="34" fill="#9CC8B3"/>
  <rect width="600" height="420" fill="url(#sky)"/>
</svg>"""


# =====================================================================
# 2. LOAN GUIDANCE CONTENT  (common guidance, NOT bank rules)
# =====================================================================
LOANS = {
    "home": {
        "title": "Home loan", "short": "Buy, build or renovate a home.",
        "purpose": "Helps you buy a ready or under-construction home, build on a plot, or renovate. The property usually acts as security for the loan.",
        "eligibility": ["Lenders commonly look at your age, steady income, work history and credit record.",
                        "Many lenders lend only a part of the property price; you pay the rest as a down payment.",
                        "A co-applicant's income (for example, a spouse) can increase how much you can borrow."],
        "age_income": "Lenders usually want the loan to end before a certain age and want your EMIs to stay a manageable share of your income. Exact limits differ by lender.",
        "money": ["Home loans run long (often 15-30 years), so the total interest can be larger than the loan itself.",
                  "Budget for stamp duty, registration and interiors - these are usually not funded by the loan.",
                  "Floating rates can change during the loan, which changes your EMI or tenure."],
        "documents": ["Identity proof (PAN)", "Address proof", "Income proof (salary slips or ITR)",
                      "Last 6 months' bank statements", "Property documents and sale agreement"],
        "know": ["Compare the total cost, not just the EMI.", "Check prepayment terms if you plan to repay early.",
                 "Ask for the Key Facts Statement before signing."],
    },
    "education": {
        "title": "Education loan", "short": "Study in India or abroad.",
        "purpose": "Pays for tuition and often living, travel and study costs. The student is the borrower and a parent or guardian is usually a co-applicant.",
        "eligibility": ["Lenders commonly ask for confirmed admission to a recognised course.",
                        "The co-applicant's income and existing loans matter a lot.",
                        "Larger loans often need collateral such as property."],
        "age_income": "The student's own income is usually not required; the co-applicant's income is what lenders typically assess.",
        "money": ["Interest often builds up while you study (the moratorium period).",
                  "Scholarships and family savings reduce how much you need to borrow.",
                  "Plan the EMI against a realistic starting salary after the course."],
        "documents": ["Admission letter", "Fee structure from the institution", "Student's marksheets",
                      "Student's identity and address proof", "Co-applicant's income proof",
                      "Co-applicant's bank statements", "Collateral documents (if offering collateral)"],
        "know": ["Ask how interest during study is charged.", "Check if the course or institution is covered.",
                 "Interest paid on education loans may have tax benefits - check current rules."],
    },
    "vehicle": {
        "title": "Vehicle loan", "short": "New or used car or two-wheeler.",
        "purpose": "Helps you buy a car or two-wheeler. The vehicle is usually the security until the loan is repaid.",
        "eligibility": ["Lenders commonly look at income, existing EMIs and credit record.",
                        "Many lenders fund only part of the on-road price.",
                        "Used vehicles may have shorter tenures and different rates."],
        "age_income": "Lenders usually set a minimum income and want the loan to end before a certain age. Limits vary.",
        "money": ["Shorter tenures mean higher EMIs but much less interest.",
                  "Remember insurance, fuel or charging and maintenance on top of the EMI.",
                  "A bigger down payment lowers both the EMI and total interest."],
        "documents": ["Identity proof (PAN)", "Address proof", "Income proof (salary slips or ITR)",
                      "Last 3-6 months' bank statements", "Vehicle quotation / proforma invoice"],
        "know": ["Compare the dealer's financing with banks directly.", "Check foreclosure charges.",
                 "Look at the total cost over the full tenure."],
    },
    "personal": {
        "title": "Personal loan", "short": "Medical, wedding, travel and more.",
        "purpose": "An unsecured loan you can use for most personal needs. No collateral, so rates are usually higher than secured loans.",
        "eligibility": ["Lenders commonly look at income, job stability, employer and credit record.",
                        "Your existing EMIs affect how much you can borrow.",
                        "Some lenders treat salaried and self-employed applicants differently."],
        "age_income": "Lenders usually set minimum income and age limits, which vary by lender and employer type.",
        "money": ["Higher rates make the total interest add up quickly - borrow only what you need.",
                  "Processing fees increase the real cost (look at the APR).",
                  "Shorter tenures save interest."],
        "documents": ["Identity proof (PAN)", "Address proof", "Income proof (salary slips or ITR)",
                      "Last 3-6 months' bank statements"],
        "know": ["Consider cheaper options first (e.g. loan against savings).", "Avoid taking several loans at once.",
                 "Check prepayment and foreclosure charges."],
    },
    "business": {
        "title": "Business loan", "short": "Working capital or growth.",
        "purpose": "Funds business needs such as stock, equipment, expansion or day-to-day cash flow.",
        "eligibility": ["Lenders commonly look at how long the business has run, its turnover and profit.",
                        "Tax returns, GST filings and bank statements show the business's track record.",
                        "Existing business loans affect how much more the business can take on."],
        "age_income": "Lenders usually check the owner's age and the business's age and profitability. Thresholds differ by lender.",
        "money": ["Profit, not just revenue, decides whether repayments are comfortable.",
                  "Seasonal businesses should plan EMIs for slow months.",
                  "Government credit-guarantee schemes may help small businesses - check official sources."],
        "documents": ["Business PAN and owner's KYC", "GST registration and returns", "Last 2 years' ITR with balance sheet and P&L",
                      "Last 12 months' business bank statements", "Udyam registration (if any)", "Quotation for equipment (if buying)"],
        "know": ["Match the loan type to the need (term loan vs working capital).", "Keep business and personal finances separate.",
                 "Read the repayment schedule against your cash-flow cycle."],
    },
}
LOAN_ORDER = ["home", "education", "vehicle", "personal", "business"]

# SmartLoan's OWN reference bands for the readiness score (shown openly in About).
# These are NOT bank rules. Edit them here if your professor suggests other values.
FOIR_BANDS = [(35, 100), (45, 80), (55, 55), (65, 30)]      # FOIR up to X%  -> score
DSCR_BANDS = [(1.5, 100), (1.25, 80), (1.0, 50)]            # DSCR at least X -> score
SCORE_LABELS = [(75, "Well prepared"), (50, "Getting there"), (0, "Needs preparation")]


# =====================================================================
# 3. WIZARD QUESTIONS  (different for every loan type)
# =====================================================================
# (key, question, kind, options, required, help)
ABOUT_YOU = [
    ("employment_type", "Employment type", "choice", ["salaried", "self_employed"], True, None),
    ("age", "Your age", "int", (18, 80), True, None),
    ("net_monthly_income", "Monthly take-home income (₹)", "money", None, True, "After tax, what reaches your bank account."),
    ("existing_emis", "EMIs you already pay each month (₹)", "money", None, False, "Enter 0 if none."),
    ("work_experience_months", "Total work experience (months)", "int", (0, 600), False, None),
    ("credit_score", "CIBIL score, if you know it", "int", (300, 900), False, "Leave blank if you don't know."),
]

STEPS = {
    "home": [
        ("About you", ABOUT_YOU),
        ("Property & loan", [
            ("property_price", "Property price (₹)", "money", None, True, None),
            ("down_payment", "Down payment you can make (₹)", "money", None, True, None),
            ("loan_amount", "Loan amount needed (₹)", "money", None, False, "Leave blank to use price minus down payment."),
            ("tenure_years", "Loan period (years)", "int", (1, 30), True, None),
            ("co_applicant_income", "Co-applicant's monthly income (₹)", "money", None, False, "Optional, e.g. spouse."),
        ]),
    ],
    "education": [
        ("Student & course", [
            ("age", "Student's age", "int", (15, 45), True, None),
            ("course", "Course", "text", None, False, "e.g. MS Computer Science"),
            ("institution", "Institution", "text", None, False, None),
            ("country", "Country of study", "text", None, False, None),
            ("studying_abroad", "Studying abroad?", "choice", ["yes", "no"], True, None),
            ("admission_confirmed", "Admission confirmed?", "choice", ["yes", "no"], True, None),
            ("course_years", "Course duration (years)", "int", (1, 6), True, None),
        ]),
        ("Costs & co-applicant", [
            ("tuition_total", "Total tuition fees (₹)", "money", None, True, None),
            ("living_total", "Living, travel and other costs (₹)", "money", None, False, None),
            ("own_funds", "Scholarships + family savings (₹)", "money", None, False, None),
            ("co_applicant_income", "Co-applicant's monthly income (₹)", "money", None, True, "Usually a parent."),
            ("co_applicant_emis", "Co-applicant's existing EMIs (₹)", "money", None, False, None),
            ("collateral_available", "Can you offer collateral?", "choice", ["yes", "no"], False, None),
            ("loan_amount", "Loan amount needed (₹)", "money", None, False, "Leave blank to use your funding gap."),
            ("tenure_years", "Repayment period after the course (years)", "int", (1, 15), True, None),
        ]),
    ],
    "vehicle": [
        ("About you", ABOUT_YOU),
        ("Vehicle & loan", [
            ("vehicle_type", "Vehicle type", "choice", ["car", "two_wheeler"], True, None),
            ("vehicle_condition", "New or used?", "choice", ["new", "used"], True, None),
            ("on_road_price", "On-road price (₹)", "money", None, True, None),
            ("down_payment", "Down payment (₹)", "money", None, True, None),
            ("loan_amount", "Loan amount needed (₹)", "money", None, False, "Leave blank to use price minus down payment."),
            ("tenure_years", "Loan period (years)", "int", (1, 8), True, None),
        ]),
    ],
    "personal": [
        ("About you", ABOUT_YOU),
        ("Your loan", [
            ("purpose", "What is the loan for?", "choice",
             ["medical", "wedding", "education", "travel", "home_repair", "debt_consolidation", "other"], True, None),
            ("loan_amount", "Loan amount needed (₹)", "money", None, True, None),
            ("tenure_years", "Repayment period (years)", "int", (1, 7), True, None),
        ]),
    ],
    "business": [
        ("Your business", [
            ("age", "Owner's age", "int", (18, 80), True, None),
            ("business_type", "Business type", "choice", ["manufacturing", "trading", "services"], True, None),
            ("business_age_months", "How long has it been running? (months)", "int", (0, 600), True, None),
            ("monthly_revenue", "Average monthly revenue (₹)", "money", None, True, None),
            ("monthly_expenses", "Average monthly expenses (₹)", "money", None, True, "All running costs, excluding loan EMIs."),
            ("profitable_years", "Profitable years out of the last few", "int", (0, 10), False, None),
            ("gst_registered", "GST registered?", "choice", ["yes", "no"], False, None),
            ("credit_score", "Owner's CIBIL score, if known", "int", (300, 900), False, None),
        ]),
        ("Your loan", [
            ("biz_purpose", "Purpose of the loan", "choice", ["working_capital", "equipment", "expansion", "other"], True, None),
            ("existing_business_emis", "Existing business EMIs per month (₹)", "money", None, False, None),
            ("loan_amount", "Loan amount needed (₹)", "money", None, True, None),
            ("tenure_years", "Loan period (years)", "int", (1, 10), True, None),
        ]),
    ],
}

# Extra questions for the historical-pattern model (only Home and Personal)
MODEL_STEP = ("Pattern check (optional)", [
    ("ml_married", "Married?", "choice", ["Yes", "No"], False, None),
    ("ml_dependents", "Dependents", "choice", ["0", "1", "2", "3+"], False, None),
    ("ml_education", "Education", "choice", ["Graduate", "Not Graduate"], False, None),
    ("ml_property_area", "Where is the property / where do you live?", "choice", ["Urban", "Semiurban", "Rural"], False, None),
    ("ml_credit_history", "Have you repaid all past loans and cards on time?", "choice", ["Yes", "No", "I don't know"], False,
     "If you've never had a loan or card, choose 'I don't know'."),
    ("ml_gender", "Gender (optional)", "choice", ["Female", "Male", "Prefer not to say"], False,
     "Only used to test whether the historical model treats genders differently."),
])


def steps_for(loan):
    steps = list(STEPS[loan])
    if loan in ("home", "personal"):
        steps.append(MODEL_STEP)
    return steps + [("Documents", None), ("Review", None)]


def documents_for(loan, data):
    docs = list(LOANS[loan]["documents"])
    if data.get("employment_type") == "self_employed" and loan in ("home", "vehicle", "personal"):
        docs = [d.replace("Income proof (salary slips or ITR)", "Last 2 years' ITR and business proof") for d in docs]
    return docs


# =====================================================================
# 4. TURN WIZARD ANSWERS INTO ENGINE INPUTS
# =====================================================================
def to_engine_answers(loan, d):
    """Converts what the user typed into the fields the rules checker understands."""
    a = {k: v for k, v in d.items() if v not in (None, "") and not k.startswith("ml_")}
    if "tenure_years" in a:
        a["tenure_months"] = int(a["tenure_years"]) * 12
    if loan == "home":
        a.setdefault("existing_emis", 0)
        if not a.get("loan_amount") and a.get("property_price") and a.get("down_payment") is not None:
            a["loan_amount"] = max(a["property_price"] - a["down_payment"], 0)
    if loan == "vehicle":
        a.setdefault("existing_emis", 0)
        if not a.get("loan_amount") and a.get("on_road_price") and a.get("down_payment") is not None:
            a["loan_amount"] = max(a["on_road_price"] - a["down_payment"], 0)
    if loan == "personal":
        a.setdefault("existing_emis", 0)
    if loan == "education":
        a["total_course_cost"] = (a.get("tuition_total") or 0) + (a.get("living_total") or 0)
        a.setdefault("co_applicant_emis", 0)
        a["moratorium_years"] = a.get("course_years", 0)
        if not a.get("loan_amount") and a["total_course_cost"]:
            a["loan_amount"] = max(a["total_course_cost"] - (a.get("own_funds") or 0), 0)
    if loan == "business":
        if a.get("monthly_revenue") is not None:
            a["annual_turnover"] = a["monthly_revenue"] * 12
        if a.get("monthly_revenue") is not None and a.get("monthly_expenses") is not None:
            a["annual_profit"] = (a["monthly_revenue"] - a["monthly_expenses"]) * 12
        a["existing_annual_loan_payments"] = (a.get("existing_business_emis") or 0) * 12
    if a.get("loan_amount") == 0:
        a.pop("loan_amount")
    return a


# =====================================================================
# 5. YOUR EXISTING ML MODEL  (inspected on your computer, never retrained)
# =====================================================================
RAW_CATS = ["Gender", "Married", "Dependents", "Education", "Self_Employed", "Property_Area"]
RAW_NUMS = ["ApplicantIncome", "CoapplicantIncome", "LoanAmount", "Loan_Amount_Term", "Credit_History"]

# Two common ways notebooks label-encode the Kaggle columns. The model check below
# tests both against your dataset and uses whichever reproduces your model's accuracy.
ENCODINGS = {
    "alphabetical (LabelEncoder)": {"Gender": {"Female": 0, "Male": 1}, "Married": {"No": 0, "Yes": 1},
                                    "Education": {"Graduate": 0, "Not Graduate": 1},
                                    "Self_Employed": {"No": 0, "Yes": 1},
                                    "Property_Area": {"Rural": 0, "Semiurban": 1, "Urban": 2},
                                    "Dependents": {"0": 0, "1": 1, "2": 2, "3+": 3}},
    "manual (Graduate = 1)": {"Gender": {"Female": 0, "Male": 1}, "Married": {"No": 0, "Yes": 1},
                              "Education": {"Graduate": 1, "Not Graduate": 0},
                              "Self_Employed": {"No": 0, "Yes": 1},
                              "Property_Area": {"Rural": 0, "Semiurban": 1, "Urban": 2},
                              "Dependents": {"0": 0, "1": 1, "2": 2, "3+": 3}},
}
RATIO_VARIANTS = {"LoanAmount / TotalIncome": 1.0, "LoanAmount x 1000 / TotalIncome": 1000.0}


def feature_value(name, raw, enc, ratio_scale):
    """Value of one model feature for one applicant, or raises KeyError if we don't know it."""
    total = (raw["ApplicantIncome"] or 0) + (raw["CoapplicantIncome"] or 0)
    derived = {"TotalIncome": total,
               "LoanToIncomeRatio": (raw["LoanAmount"] * ratio_scale / total) if total else 0.0}
    numeric = {**{k: raw[k] for k in RAW_NUMS}, **derived}
    if name in numeric:
        return float(numeric[name])
    low = name.lower()
    if "log" in low:
        base = name.replace("_log", "").replace("Log_", "").replace("log_", "").replace("Log", "").replace("log", "").strip("_")
        if base in numeric:
            return float(math.log1p(numeric[base])) if "1p" in low else float(math.log(max(numeric[base], 1e-9)))
    if name in RAW_CATS:
        return float(enc[name][str(raw[name])])
    for col in RAW_CATS:
        if name.startswith(col + "_"):
            return 1.0 if str(raw[col]) == name[len(col) + 1:] else 0.0
    raise KeyError(name)


def is_pipeline(model):
    return hasattr(model, "steps") or hasattr(model, "named_steps")


def build_frame(rows, model, enc, ratio_scale):
    """Builds the exact table the model expects, in the exact column order."""
    names = list(getattr(model, "feature_names_in_", []))
    if is_pipeline(model):
        frame = pd.DataFrame(rows)
        frame["TotalIncome"] = frame["ApplicantIncome"].fillna(0) + frame["CoapplicantIncome"].fillna(0)
        frame["LoanToIncomeRatio"] = frame["LoanAmount"] * ratio_scale / frame["TotalIncome"].replace(0, float("nan"))
        return frame[names] if names else frame
    return pd.DataFrame([[feature_value(n, r, enc, ratio_scale) for n in names] for r in rows], columns=names)


def find_dataset():
    if not DATA_DIR.exists():
        return None
    found = []
    for path in DATA_DIR.rglob("*.csv"):
        try:
            head = pd.read_csv(path, nrows=5)
        except Exception:
            continue
        if {"Loan_Status", "Gender", "ApplicantIncome"}.issubset(head.columns) \
                and not pd.api.types.is_numeric_dtype(head["Gender"]):
            found.append(path)
    if not found:
        return None
    found.sort(key=lambda p: (0 if "clean" in p.name.lower() else 1, p.name))
    return found[0]


def clean_rows(df):
    df = df.copy()
    for c in RAW_CATS:
        df[c] = df[c].fillna(df[c].mode()[0]).astype(str)
    for c in RAW_NUMS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
        df[c] = df[c].fillna(df[c].mode()[0] if c in ("Loan_Amount_Term", "Credit_History") else df[c].median())
    df["Dependents"] = df["Dependents"].replace({"3": "3+", "3.0": "3+", "0.0": "0", "1.0": "1", "2.0": "2"})
    return df


@st.cache_resource
def load_model_check():
    """Loads your saved model and checks how to feed it, using your own dataset."""
    info = {"ok": False, "messages": [], "model": None}
    if not MODEL_FILE.exists():
        info["messages"].append(f"Model file not found at {MODEL_FILE}. Save your notebook 06 model there.")
        return info
    try:
        import joblib
        model = joblib.load(MODEL_FILE)
    except Exception as e:
        info["messages"].append(f"Could not load the model file: {e}")
        return info
    info["model"] = model
    info["type"] = type(model).__name__
    info["pipeline"] = is_pipeline(model)
    info["features"] = list(getattr(model, "feature_names_in_", []))
    if not info["features"]:
        info["messages"].append("The model was trained without column names, so the exact feature order can't be "
                                "read from the file. Re-save it after fitting on a pandas DataFrame (see About).")
        return info

    dataset = find_dataset()
    info["dataset"] = str(dataset.relative_to(ROOT)) if dataset else None
    if dataset is None:
        info["messages"].append("No dataset with Loan_Status found in data/, so the input mapping can't be verified.")
        return info
    df = clean_rows(pd.read_csv(dataset))
    y = (df["Loan_Status"].astype(str).str.upper().str[0] == "Y").astype(int).to_numpy()
    rows = df[RAW_CATS + RAW_NUMS].to_dict("records")
    info["rows"], info["approval_rate"] = len(rows), float(y.mean())

    info["positive"] = positive_label(model)
    info["classes"] = [str(c) for c in getattr(model, "classes_", [])]
    # A Pipeline does its own encoding, so there is nothing to guess: test it once.
    enc_options = list(ENCODINGS.items())[:1] if info["pipeline"] else list(ENCODINGS.items())
    ratio_options = list(RATIO_VARIANTS.items())[:1] if info["pipeline"] else list(RATIO_VARIANTS.items())
    best = None
    for enc_name, enc in enc_options:
        for ratio_name, scale in ratio_options:
            try:
                X = build_frame(rows, model, enc, scale)
                acc = float((is_approved(model.predict(X), info["positive"]) == y).mean())
            except Exception as e:
                info.setdefault("errors", []).append(f"{enc_name} / {ratio_name}: {e}")
                continue
            if best is None or acc > best[0]:
                best = (acc, enc_name, ratio_name)
    if best is None:
        info["messages"].append("The model could not be run on the dataset with any known input format. "
                                "Details are listed in About > Model check.")
        return info
    info["accuracy"], info["encoding"], info["ratio"] = best
    info["enc_key"], info["ratio_key"] = best[1], best[2]       # used for predictions
    if info["pipeline"]:
        info["encoding"], info["ratio"] = "handled inside your saved pipeline", "not used by this model"
    info["ok"] = best[0] >= info["approval_rate"] + 0.03
    if not info["ok"]:
        info["messages"].append("The model runs, but its accuracy on your dataset is no better than always saying "
                                "'approved'. The input format probably doesn't match your notebook.")
    # Typical ranges from the data, to warn when someone is far outside them
    info["ranges"] = {c: (float(df[c].quantile(0.01)), float(df[c].quantile(0.99)))
                      for c in ["ApplicantIncome", "CoapplicantIncome", "LoanAmount"]}
    info["explainer"] = make_explainer(model, rows, ENCODINGS[best[1]], RATIO_VARIANTS[best[2]])
    info["terms"] = sorted({int(t) for t in df["Loan_Amount_Term"].dropna()})
    return info


def positive_label(model):
    """The class that means 'approved': 'Y' for text labels, 1 for numbers."""
    classes = [str(c) for c in getattr(model, "classes_", [])]
    return "Y" if "Y" in classes else "1"


def is_approved(predictions, positive):
    return (pd.Series(predictions).astype(str) == positive).astype(int).to_numpy()


FRIENDLY = {"Gender": "Gender", "Married": "Marital status", "Dependents": "Number of dependents",
            "Education": "Education", "Self_Employed": "Self-employed", "ApplicantIncome": "Applicant income",
            "CoapplicantIncome": "Co-applicant income", "LoanAmount": "Loan amount",
            "Loan_Amount_Term": "Loan term", "Credit_History": "Credit history", "Property_Area": "Property area",
            "TotalIncome": "Total income", "LoanToIncomeRatio": "Loan-to-income ratio"}


def original_column(name):
    """Maps a model column (e.g. 'cat__Married_Yes') back to its original column ('Married')."""
    rest = name.split("__", 1)[-1]
    for col in sorted(FRIENDLY, key=len, reverse=True):
        if rest == col or rest.startswith(col + "_") or rest.startswith(col + "_log"):
            return col
    return rest


def make_explainer(model, rows, enc, scale):
    """Prepares the 'what pushed the result' explanation for a logistic regression.
    Contribution of a column = coefficient x (applicant's value - dataset average), in the
    model's own (encoded/scaled) feature space. One-hot columns are added back together
    so each ORIGINAL variable gets one number."""
    try:
        clf = model.steps[-1][1] if is_pipeline(model) else model
        if not hasattr(clf, "coef_"):
            return None
        frame = build_frame(rows, model, enc, scale)
        if is_pipeline(model):
            pre = model[:-1]
            Xt = pre.transform(frame)
            Xt = Xt.toarray() if hasattr(Xt, "toarray") else Xt
            names = list(pre.get_feature_names_out())
        else:
            Xt, names = frame.to_numpy(dtype=float), list(frame.columns)
        sign = 1.0 if str(clf.classes_[1]) == positive_label(model) else -1.0
        return {"names": names, "means": Xt.mean(axis=0).tolist(), "coef": (sign * clf.coef_[0]).tolist()}
    except Exception:
        return None


def explain(model, explainer, frame):
    pre = model[:-1] if is_pipeline(model) else None
    x = pre.transform(frame) if pre is not None else frame.to_numpy(dtype=float)
    x = (x.toarray() if hasattr(x, "toarray") else x)[0]
    totals = {}
    for name, value, mean, coef in zip(explainer["names"], x, explainer["means"], explainer["coef"]):
        col = original_column(name)
        totals[col] = totals.get(col, 0.0) + coef * (float(value) - mean)
    return sorted(totals.items(), key=lambda kv: abs(kv[1]), reverse=True)


def model_raw_inputs(d, a):
    """Applicant in the Kaggle dataset's format. LoanAmount there is in thousands."""
    cred = d.get("ml_credit_history")
    if cred not in ("Yes", "No"):
        return None, "Credit history unknown - the model needs it, so we don't guess."
    needed = ["ml_married", "ml_dependents", "ml_education", "ml_property_area"]
    missing = [k for k in needed if not d.get(k)]
    if missing or not a.get("loan_amount") or not a.get("tenure_months") or not a.get("net_monthly_income"):
        return None, "Answer the 'Pattern check' questions and the loan amount, period and income to see this."
    return {"Gender": "Female", "Married": d["ml_married"], "Dependents": d["ml_dependents"],
            "Education": d["ml_education"], "Self_Employed": "Yes" if a.get("employment_type") == "self_employed" else "No",
            "ApplicantIncome": float(a["net_monthly_income"]), "CoapplicantIncome": float(a.get("co_applicant_income") or 0),
            "LoanAmount": a["loan_amount"] / 1000.0, "Loan_Amount_Term": float(a["tenure_months"]),
            "Credit_History": 1.0 if cred == "Yes" else 0.0, "Property_Area": d["ml_property_area"]}, None


def run_model(d, a):
    """Historical pattern from YOUR model. Returns a plain dict that can be saved in a report."""
    info = load_model_check()
    if not info["ok"]:
        return {"available": False, "reason": " ".join(info["messages"]) or "Model check did not pass."}
    raw, why = model_raw_inputs(d, a)
    if raw is None:
        return {"available": False, "reason": why}
    model, enc, scale = info["model"], ENCODINGS[info["enc_key"]], RATIO_VARIANTS[info["ratio_key"]]
    genders = ["Female", "Male"] if d.get("ml_gender") in (None, "", "Prefer not to say") else [d["ml_gender"]]
    # If income or loan amount is far outside the 614 historical applications, the model
    # would be guessing (extrapolating), so we do not show a result at all.
    out_of_range = []
    for c, (lo, hi) in info["ranges"].items():
        if raw[c] > 0 and not (lo <= raw[c] <= hi):
            unit = " thousand" if c == "LoanAmount" else ""
            out_of_range.append(f"{FRIENDLY[c]} ({raw[c]:,.0f}{unit}; historical range {lo:,.0f}-{hi:,.0f}{unit})")
    if out_of_range:
        return {"available": False, "out_of_range": out_of_range,
                "reason": "Your profile is outside what the 614 historical applications cover, so the model "
                          "would only be guessing. No result is shown. Outside the range: " + "; ".join(out_of_range) + "."}

    yes_col = info["classes"].index(info["positive"])          # the 'Y' (approved) column
    probs = {}
    for g in genders:
        X = build_frame([dict(raw, Gender=g)], model, enc, scale)
        probs[g] = float(model.predict_proba(X)[0][yes_col])
    p = sum(probs.values()) / len(probs)
    if p >= 0.6:
        band = "In the historical data, profiles like yours were mostly approved"
    elif p >= 0.4:
        band = "In the historical data, profiles like yours were mixed - close to the model's boundary"
    else:
        band = "In the historical data, profiles like yours were mostly not approved"
    gender_effect = len(probs) == 2 and (probs["Female"] >= 0.5) != (probs["Male"] >= 0.5)

    factors = []
    if info.get("explainer"):
        X = build_frame([dict(raw, Gender=genders[0])], model, enc, scale)
        factors = [(FRIENDLY.get(c, c), round(v, 3)) for c, v in explain(model, info["explainer"], X)[:5]
                   if c != "Gender" or len(genders) == 1]
    return {"available": True, "band": band, "predicted_approved": p >= 0.5, "tone": "good" if p >= 0.6 else "info" if p >= 0.4 else "warn",
            "gender_effect": gender_effect, "gender_given": len(genders) == 1,
            "factors": factors, "inputs": raw}


# =====================================================================
# 6. READINESS REPORT  (pure calculation -> plain dict -> can be saved)
# =====================================================================
def band_score(value, bands, higher_is_better=False):
    for limit, score in bands:
        if (value >= limit) if higher_is_better else (value <= limit):
            return score
    return 10


def label_for(score):
    return next(lbl for lim, lbl in SCORE_LABELS if score >= lim)


def build_report(loan, d, docs):
    a = to_engine_answers(loan, d)
    products = CATALOGUE[loan]
    checks = [(p, engine.check_product(a, p)) for p in products]

    # Eligibility: best-matching listed product
    def ratio(c):
        n = c["counts"]
        judged = n[engine.MET] + n[engine.NOT_MET] + n[engine.MISSING]
        return n[engine.MET] / judged if judged else -1

    best_p, best_c = max(checks, key=lambda pc: (ratio(pc[1]), -pc[1]["counts"][engine.NOT_MET]))
    elig_score = round(ratio(best_c) * 100) if ratio(best_c) >= 0 else None
    n_best = best_c["counts"]
    elig_basis = f"{n_best[engine.MET]} of {n_best[engine.MET] + n_best[engine.NOT_MET] + n_best[engine.MISSING]} published rules met"

    # Financial: EMI at the best product's published range
    rate_lo, rate_hi = best_p["rate_min"], best_p["rate_max"]
    fin = {"rate_lo": rate_lo, "rate_hi": rate_hi, "product": f"{best_p['bank']} · {best_p['name']}"}
    L, n = a.get("loan_amount"), a.get("tenure_months")
    if L and n and rate_hi:
        years_study = a.get("moratorium_years", 0)
        repay_lo, repay_hi = L * (1 + rate_lo / 100 * years_study), L * (1 + rate_hi / 100 * years_study)
        fin["emi_lo"], fin["emi_hi"] = calculate_emi(repay_lo, rate_lo, n), calculate_emi(repay_hi, rate_hi, n)
        fin["interest_hi"] = fin["emi_hi"] * n - L                 # all interest, incl. during the course
        fin["yearly"] = yearly(repay_hi, rate_hi, n)
        if years_study:
            fin["study_interest"] = repay_hi - L
    fin_score, fin_measure = None, None
    emi_hi = fin.get("emi_hi")
    if loan == "business" and emi_hi and a.get("annual_profit") is not None:
        pay = a["existing_annual_loan_payments"] + emi_hi * 12
        fin["dscr"] = a["annual_profit"] / pay if pay else None
        if fin["dscr"] is not None:
            fin_score, fin_measure = band_score(fin["dscr"], DSCR_BANDS, True), "dscr"
    elif loan == "education" and emi_hi and a.get("co_applicant_income"):
        fin["foir"] = foir(a.get("co_applicant_emis", 0) + emi_hi, a["co_applicant_income"])
        fin_score, fin_measure = band_score(fin["foir"], FOIR_BANDS), "co_applicant_foir"
    elif emi_hi and a.get("net_monthly_income"):
        income = a["net_monthly_income"] + (a.get("co_applicant_income") or 0)   # same as app.py
        fin["foir"] = foir(a.get("existing_emis", 0) + emi_hi, income)
        fin_score, fin_measure = band_score(fin["foir"], FOIR_BANDS), "foir"
    fin["measure"] = fin_measure
    if loan == "education":
        fin["funding_gap"] = max(a.get("total_course_cost", 0) - (a.get("own_funds") or 0), 0)

    # Documents
    applicable = {k: v for k, v in docs.items() if v != "Not applicable"}
    have = [k for k, v in applicable.items() if v == "Available"]
    missing_docs = [k for k, v in applicable.items() if v != "Available"]
    doc_score = round(len(have) / len(applicable) * 100) if applicable else None

    scores = {"Financial": fin_score, "Eligibility": elig_score, "Documents": doc_score}
    valid = [s for s in scores.values() if s is not None]
    overall = round(sum(valid) / len(valid)) if valid else None

    # Strengths / improvements / next steps (from facts only)
    strengths, improve = [], []
    if fin.get("foir") is not None and fin["foir"] <= 40:
        strengths.append(f"Your EMIs would take only {fin['foir']:.0f}% of income - comfortable room to repay.")
    if fin.get("dscr") and fin["dscr"] >= 1.5:
        strengths.append(f"Business profit covers loan payments {fin['dscr']:.1f} times.")
    if a.get("credit_score") and a["credit_score"] >= 750:
        strengths.append(f"A CIBIL score of {a['credit_score']} is generally seen as strong.")
    if best_c["counts"][engine.MET] >= 3:
        strengths.append(f"You meet {best_c['counts'][engine.MET]} published rules of {fin['product']}.")
    if doc_score is not None and doc_score >= 80:
        strengths.append("Most of your documents are ready.")
    if a.get("co_applicant_income") and loan != "education":
        strengths.append("A co-applicant's income strengthens repayment capacity.")
    if fin.get("foir") is not None and fin["foir"] > 50:
        improve.append(f"EMIs would take {fin['foir']:.0f}% of income. Borrowing less, a longer tenure or closing a loan would help.")
    if fin.get("dscr") is not None and fin["dscr"] < 1.25:
        improve.append(f"Profit covers loan payments only {fin['dscr']:.2f} times. A smaller loan or higher profit would help.")
    improve += engine.suggest_fixes(a, best_p, best_c)
    missing_info = [engine.LABELS.get(f, f) for f, s, _ in best_c["results"] if s == engine.MISSING]
    if missing_info:
        improve.append("Answer the missing details: " + ", ".join(missing_info) + ".")
    next_steps = []
    if missing_docs:
        next_steps.append(f"Collect {len(missing_docs)} pending document(s): " + ", ".join(missing_docs[:4]) + ("…" if len(missing_docs) > 4 else "") + ".")
    if improve:
        next_steps.append("Work on the 'needs attention' items above, then run the check again.")
    next_steps.append("Compare the total cost (not just the EMI) across lenders, and read each lender's Key Facts Statement.")
    next_steps.append("Confirm the exact eligibility rules with the lender before applying - SmartLoan shows only published or demo rules.")

    return {
        "loan": loan, "created": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "answers": {k: v for k, v in d.items() if v not in (None, "")}, "scores": scores, "overall": overall,
        "label": label_for(overall) if overall is not None else "Not enough information",
        "financial": fin, "best_product": fin["product"], "best_rules": best_c["results"], "best_overall": best_c["overall"],
        "best_demo": bool(best_p["is_demo"]), "elig_basis": elig_basis,
        "all_products": [{"name": f"{p['bank']} · {p['name']}", "demo": bool(p["is_demo"]), "overall": c["overall"],
                          "tone": "good" if c["overall"].startswith("Seems") else "bad" if c["overall"].startswith("Doesn") else "info"}
                         for p, c in checks],
        "docs": docs, "missing_docs": missing_docs, "strengths": strengths, "improve": improve, "next_steps": next_steps,
        "model": run_model(d, a) if loan in ("home", "personal") else None,
    }


def yearly(L, rate, months):
    years = {}
    for row in payment_table(L, rate, months):
        y = (row["month"] - 1) // 12 + 1
        years.setdefault(y, [0.0, 0.0])
        years[y][0] += row["principal"]
        years[y][1] += row["interest"]
    return [[y, round(p), round(i)] for y, (p, i) in years.items()]


# =====================================================================
# 7. SAVED REPORTS  (a small SQLite file on this computer only)
# =====================================================================
def db():
    conn = sqlite3.connect(REPORTS_DB)
    conn.execute("CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY, created TEXT, loan TEXT, score INTEGER, body TEXT)")
    return conn


def save_report(rep):
    with db() as conn:
        conn.execute("INSERT INTO reports (created, loan, score, body) VALUES (?,?,?,?)",
                     (rep["created"], rep["loan"], rep["overall"], json.dumps(rep, default=str)))


def list_reports():
    with db() as conn:
        return conn.execute("SELECT id, created, loan, score FROM reports ORDER BY id DESC").fetchall()


def get_report(rid):
    with db() as conn:
        row = conn.execute("SELECT body FROM reports WHERE id = ?", (rid,)).fetchone()
    return json.loads(row[0]) if row else None


def delete_report(rid):
    with db() as conn:
        conn.execute("DELETE FROM reports WHERE id = ?", (rid,))


# =====================================================================
# 8. SHARED STATE + NAVIGATION
# =====================================================================
@st.cache_data
def load_catalogue():
    conn = engine.create_database(":memory:")
    data = {t: engine.get_products(conn, t) for t in engine.LOAN_TYPES}
    conn.close()
    return data


CATALOGUE = load_catalogue()
PAGES = ["Home", "Explore Loans", "Model Lab", "Readiness Checker", "My Reports", "About SmartLoan"]
ss = st.session_state
ss.setdefault("nav", "Home")
ss.setdefault("loan", None)
ss.setdefault("step", 0)
ss.setdefault("data", {})
ss.setdefault("docs", {})
ss.setdefault("report", None)
ss.setdefault("explore", None)


def go(page, loan=None, fresh=False):
    ss.nav = page
    if loan:
        if fresh or ss.loan != loan:
            ss.data, ss.docs, ss.report, ss.step = {}, {}, None, 0
        ss.loan = loan


def nice(x):
    return str(x).replace("_", " ").capitalize()


with st.sidebar:
    st.markdown("### 🌿 SmartLoan")
    st.caption("Your financial goals deserve a smarter beginning.")
    st.radio("Navigate", PAGES, key="nav", label_visibility="collapsed")
    st.markdown("---")
    st.caption("Guidance only. SmartLoan is not a bank and does not approve loans.")


# =====================================================================
# 9. PAGES
# =====================================================================
def page_home():
    st.markdown(f"""
    <div class="hero">{HERO_SCENE}
      <div class="copy">
        <span class="pill">Bank-independent loan guidance</span>
        <h1>Your financial goals deserve a smarter beginning.</h1>
        <p>Explore loan options, understand eligibility requirements and discover how financially prepared you are before applying.</p>
      </div>
    </div>""", unsafe_allow_html=True)
    c1, c2, _ = st.columns([1.2, 1, 3])
    c1.button("Start your journey →", type="primary", on_click=go, args=("Readiness Checker",))
    c2.button("Explore loans", on_click=go, args=("Explore Loans",))

    st.markdown('<div class="journey"><span>Understand</span><b>→</b><span>Explore</span><b>→</b><span>Assess</span>'
                '<b>→</b><span>Prepare</span><b>→</b><span>Move forward</span></div>', unsafe_allow_html=True)
    features = [("home", "Loan-specific guidance", "Five loan types, each with its own questions, costs and documents."),
                ("personal", "Readiness checker", "See your financial, eligibility and document readiness in one clear report."),
                ("business", "Honest by design", "Published rules only, every number explained, and your own ML model's historical view.")]
    for col, (ic, title, text) in zip(st.columns(3), features):
        col.markdown(f'<div class="card"><div class="icon">{icon(ic)}</div><h4>{title}</h4><p>{text}</p></div>',
                     unsafe_allow_html=True)


def page_explore():
    if ss.explore:
        loan = ss.explore
        info = LOANS[loan]
        st.button("← All loan types", on_click=lambda: ss.update(explore=None))
        st.markdown(f'<div class="icon">{icon(loan, 26)}</div>', unsafe_allow_html=True)
        st.markdown(f"## {info['title']}")
        st.markdown(f"<p style='font-size:17px;color:#33463D;max-width:760px'>{info['purpose']}</p>", unsafe_allow_html=True)
        st.markdown('<div class="note">This is <b>common guidance</b>. Every lender sets its own rules - SmartLoan never '
                    'claims all banks follow the same requirements.</div>', unsafe_allow_html=True)
        left, right = st.columns(2)
        with left:
            st.markdown('<div class="section-title">What lenders commonly look at</div>', unsafe_allow_html=True)
            for x in info["eligibility"]:
                st.markdown(f"- {x}")
            st.markdown('<div class="section-title">Age and income</div>', unsafe_allow_html=True)
            st.markdown(info["age_income"])
            st.markdown('<div class="section-title">Before you apply</div>', unsafe_allow_html=True)
            for x in info["know"]:
                st.markdown(f"- {x}")
        with right:
            st.markdown('<div class="section-title">Money matters</div>', unsafe_allow_html=True)
            for x in info["money"]:
                st.markdown(f"- {x}")
            st.markdown('<div class="section-title">Documents usually needed</div>', unsafe_allow_html=True)
            for x in info["documents"]:
                st.markdown(f"- {x}")
            st.markdown('<div class="section-title">Listed products</div>', unsafe_allow_html=True)
            for p in CATALOGUE[loan]:
                rate = f"{p['rate_min']}% – {p['rate_max']}%" if p["rate_min"] else "rate not published"
                tag = " (demo)" if p["is_demo"] else ""
                st.markdown(f"- {p['bank']} · {p['name']}{tag} — {rate}")
        st.button(f"Check my readiness for a {info['title'].lower()} →", type="primary",
                  on_click=go, args=("Readiness Checker", loan))
        return

    st.markdown("## Explore loan types")
    st.caption("Pick a loan to see what it's for, what lenders commonly look at, and what to prepare.")
    cols = st.columns(5)
    for col, loan in zip(cols, LOAN_ORDER):
        info = LOANS[loan]
        with col:
            st.markdown(f'<div class="card"><div class="icon">{icon(loan)}</div><h4>{info["title"]}</h4>'
                        f'<p>{info["short"]}</p></div>', unsafe_allow_html=True)
            st.button("Explore", key=f"ex_{loan}", on_click=lambda l=loan: ss.update(explore=l))


# ---------------------------- wizard ---------------------------------
def field(key, label, kind, options, required, help_text):
    d = ss.data
    lbl = label + (" *" if required else "")
    wkey = f"w_{ss.loan}_{key}"
    if kind == "choice":
        cur = d.get(key)
        val = st.selectbox(lbl, options, index=options.index(cur) if cur in options else None,
                           placeholder="Choose…", format_func=nice, key=wkey, help=help_text)
    elif kind == "text":
        val = st.text_input(lbl, value=d.get(key) or "", key=wkey, help=help_text).strip() or None
    elif kind == "int":
        lo, hi = options
        val = st.number_input(lbl, min_value=lo, max_value=hi, value=d.get(key), step=1,
                              placeholder="Leave blank to skip" if not required else "Required", key=wkey, help=help_text)
    else:
        val = st.number_input(lbl, min_value=0, value=d.get(key), step=1000,
                              placeholder="Leave blank to skip" if not required else "Required", key=wkey, help=help_text)
    if isinstance(val, float) and val == int(val):
        val = int(val)
    d[key] = val


def validate(loan, step_fields):
    d, errors = ss.data, []
    for key, label, kind, options, required, _ in step_fields:
        if required and d.get(key) in (None, ""):
            errors.append(f"Please answer: {label}")
    if loan in ("home", "vehicle"):
        price = d.get("property_price") if loan == "home" else d.get("on_road_price")
        if price and d.get("down_payment") is not None and d["down_payment"] >= price:
            errors.append("Down payment must be less than the price.")
    if loan == "business" and d.get("monthly_revenue") is not None and d.get("monthly_expenses") is not None \
            and d["monthly_expenses"] > d["monthly_revenue"] * 3:
        errors.append("Monthly expenses look much higher than revenue - please double-check.")
    if d.get("existing_emis") and d.get("net_monthly_income") and d["existing_emis"] > d["net_monthly_income"]:
        errors.append("Existing EMIs are higher than your income - please double-check.")
    return errors


def page_checker():
    if ss.loan is None:
        st.markdown("## Readiness checker")
        st.caption("Choose the loan you're planning. Each one asks different questions.")
        cols = st.columns(5)
        for col, loan in zip(cols, LOAN_ORDER):
            with col:
                st.markdown(f'<div class="card"><div class="icon">{icon(loan)}</div><h4>{LOANS[loan]["title"]}</h4>'
                            f'<p>{LOANS[loan]["short"]}</p></div>', unsafe_allow_html=True)
                st.button("Start", key=f"start_{loan}", type="primary", on_click=go, args=("Readiness Checker", loan, True))
        return

    if ss.report is not None:
        render_report(ss.report, saved=False)
        return

    loan, steps = ss.loan, steps_for(ss.loan)
    ss.step = min(ss.step, len(steps) - 1)
    head_l, head_r = st.columns([4, 1])
    head_l.markdown(f"## {LOANS[loan]['title']} readiness check")
    head_r.button("Change loan", on_click=lambda: ss.update(loan=None, step=0))
    st.markdown('<div class="steps">' + "".join(
        f'<div class="{"now" if i == ss.step else "done" if i < ss.step else ""}">{i + 1}. {name}</div>'
        for i, (name, _) in enumerate(steps)) + "</div>", unsafe_allow_html=True)
    st.progress((ss.step + 1) / len(steps))

    name, fields = steps[ss.step]
    if name == "Pattern check (optional)":
        st.markdown('<div class="note">These questions let SmartLoan compare your profile with <b>614 historical loan '
                    'applications</b> using your trained model. It is a historical pattern, not a bank decision. '
                    'You can skip this step.</div>', unsafe_allow_html=True)
    if fields:
        left, right = st.columns(2)
        for i, f in enumerate(fields):
            with (left if i % 2 == 0 else right):
                field(*f)
    elif name == "Documents":
        st.markdown("Mark each document. **Marking a document 'Available' does not verify it** - it only helps you plan.")
        for doc in documents_for(loan, ss.data):
            cur = ss.docs.get(doc, "Not yet")
            ss.docs[doc] = st.radio(doc, ["Available", "Not yet", "Not applicable"], horizontal=True,
                                    index=["Available", "Not yet", "Not applicable"].index(cur), key=f"doc_{loan}_{doc}")
    else:
        render_review(loan, steps)

    errors = validate(loan, fields) if fields else []
    st.markdown("")
    b1, b2, _ = st.columns([1, 1, 4])
    if ss.step > 0:
        b1.button("← Back", on_click=lambda: ss.update(step=ss.step - 1))
    if name == "Review":
        if b2.button("Generate my report", type="primary"):
            ss.report = build_report(loan, dict(ss.data), dict(ss.docs))
            st.rerun()
    elif b2.button("Next →", type="primary"):
        if errors:
            for e in errors:
                st.error(e)
        else:
            ss.step += 1
            st.rerun()


def render_review(loan, steps):
    st.markdown("Check your answers. Use **Edit** to change anything.")
    for i, (name, fields) in enumerate(steps):
        if not fields:
            continue
        with st.container(border=True):
            top_l, top_r = st.columns([5, 1])
            top_l.markdown(f"**{name}**")
            top_r.button("Edit", key=f"edit_{i}", on_click=lambda i=i: ss.update(step=i))
            rows = [f"{label}: **{format_answer(ss.data.get(key), kind)}**" for key, label, kind, *_ in fields]
            st.markdown("  \n".join(rows))
    docs = ss.docs or {}
    ready = sum(1 for v in docs.values() if v == "Available")
    st.markdown(f"**Documents:** {ready} of {sum(1 for v in docs.values() if v != 'Not applicable')} available")


def format_answer(v, kind):
    if v in (None, ""):
        return "—"
    if kind == "money":
        return rupees(v)
    return nice(v) if kind == "choice" else str(v)


# ---------------------------- report ---------------------------------
def ring(title, score, sub):
    if score is None:
        color, pct, num = "#DCE8E1", 0, "–"
    else:
        color = "#0F8A5F" if score >= 75 else "#C98B1E" if score >= 50 else "#B4424C"
        pct, num = score, str(score)
    return (f'<div class="ring" style="background:conic-gradient({color} {pct * 3.6}deg,#EEF4F0 0)">'
            f'<div class="inner"><div class="num">{num}</div><div class="lbl">out of 100</div></div></div>'
            f'<div class="ring-title">{title}</div><div class="ring-sub">{sub}</div>')


def badge(text, tone):
    return f'<span class="badge b-{tone}">{text}</span>'


STATUS_TONE = {engine.MET: ("Met", "good"), engine.NOT_MET: ("Not met", "bad"),
               engine.MISSING: ("Missing", "warn"), engine.NOT_PUBLISHED: ("Not published", "info")}


def render_report(rep, saved):
    loan, fin, sc = rep["loan"], rep["financial"], rep["scores"]
    overall = "–" if rep["overall"] is None else rep["overall"]
    st.markdown(f"""<div class="report-head"><p>{LOANS[loan]['title']} · readiness report · {rep['created']}</p>
        <h2>{rep['label']} — {overall}/100</h2>
        <p>The readiness score shows how prepared you are. It is <b>not</b> a bank approval probability.</p></div>""",
                unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    measure = {"foir": "EMI share of income", "co_applicant_foir": "Co-applicant's EMI share", "dscr": "Profit cover"}.get(fin.get("measure"), "Needs loan details")
    c1.markdown(ring("Financial readiness", sc["Financial"], measure), unsafe_allow_html=True)
    c2.markdown(ring("Eligibility readiness", sc["Eligibility"], rep.get("elig_basis", "Published rules met")), unsafe_allow_html=True)
    c3.markdown(ring("Document readiness", sc["Documents"], "Documents available"), unsafe_allow_html=True)

    st.markdown("### Financial picture")
    if fin.get("emi_hi"):
        m1, m2, m3 = st.columns(3)
        m1.metric("Estimated EMI", f"{rupees(fin['emi_lo'])} – {rupees(fin['emi_hi'])}",
                  help=f"At {fin['rate_lo']}%–{fin['rate_hi']}%, the published range of {fin['product']}")
        if fin.get("foir") is not None:
            m2.metric("Income going to EMIs", f"{fin['foir']:.1f}%")
        if fin.get("dscr") is not None:
            m2.metric("Profit covers payments", f"{fin['dscr']:.2f}×")
        m3.metric("Total interest (highest rate)", rupees_short(fin["interest_hi"]))
        if fin.get("foir") is not None:
            st.markdown(f'<div class="note">Out of every ₹100 coming in each month, about <b>₹{fin["foir"]:.0f}</b> would go '
                        f'to loan EMIs (at the highest published rate).</div>', unsafe_allow_html=True)
        if fin.get("study_interest"):
            st.markdown(f'<div class="note">Interest building up during the course (simple-interest estimate at '
                        f'{fin["rate_hi"]}%): <b>{rupees(fin["study_interest"])}</b>. The EMI after the course is on the '
                        f'loan plus this amount.</div>', unsafe_allow_html=True)
        if fin.get("funding_gap") is not None:
            st.markdown(f'<div class="note">Funding gap after scholarships and savings: <b>{rupees(fin["funding_gap"])}</b>.</div>',
                        unsafe_allow_html=True)
        chart = pd.DataFrame(fin["yearly"], columns=["Year", "Principal", "Interest"]).set_index("Year")
        st.markdown("**Where each year's payments go**")
        st.bar_chart(chart, color=["#0B3B2C", "#7FD1AE"])
    else:
        st.info("Add the loan amount and period to see EMI and affordability.")

    st.markdown("### Eligibility")
    tag = " (fictional demo lender)" if rep["best_demo"] else ""
    st.markdown(f"Closest match among listed products: **{rep['best_product']}**{tag} — {rep['best_overall']}")
    html = '<div class="card">' + "".join(
        f'<div class="row"><div><div class="name">{engine.LABELS.get(f, nice(f))}</div><div class="sub">{why}</div></div>'
        f'{badge(*STATUS_TONE[s])}</div>' for f, s, why in rep["best_rules"]) + "</div>"
    st.markdown(html, unsafe_allow_html=True)
    with st.expander("How you compare with every listed product"):
        for p in rep["all_products"]:
            st.markdown(f'<div class="row"><div class="name">{p["name"]}{" (demo)" if p["demo"] else ""}</div>'
                        f'{badge(p["overall"], p["tone"])}</div>', unsafe_allow_html=True)
        st.caption("'Not published' means the lender hasn't shared that rule publicly. It may still check it.")

    st.markdown("### Documents")
    if rep["missing_docs"]:
        st.markdown('<div class="warnbox">Still to prepare: ' + ", ".join(rep["missing_docs"]) + "</div>", unsafe_allow_html=True)
    else:
        st.markdown('<div class="note">All applicable documents are marked available. Lenders will still verify them.</div>',
                    unsafe_allow_html=True)

    s1, s2 = st.columns(2)
    with s1:
        st.markdown("### Strengths")
        for x in rep["strengths"] or ["Complete more details to see your strengths."]:
            st.markdown(f"- {x}")
    with s2:
        st.markdown("### Needs attention")
        for x in rep["improve"] or ["Nothing flagged against the published rules."]:
            st.markdown(f"- {x}")

    if rep.get("model") is not None:
        render_model_panel(rep["model"])

    st.markdown("### Next steps")
    for i, x in enumerate(rep["next_steps"], 1):
        st.markdown(f"{i}. {x}")

    st.markdown("")
    if not saved:
        b1, b2, b3, _ = st.columns([1.2, 1.1, 1, 2])
        if b1.button("Save to My Reports", type="primary"):
            save_report(rep)
            st.success("Saved. You'll find it under My Reports (stored only on this computer).")
        b2.button("Edit answers", on_click=lambda: ss.update(report=None, step=0))
        b3.button("New check", on_click=lambda: ss.update(report=None, loan=None, step=0, data={}, docs={}))


def render_model_panel(m):
    st.markdown("### Historical pattern (your ML model)")
    if not m["available"]:
        st.markdown(f'<div class="note">{m["reason"]}</div>', unsafe_allow_html=True)
        return
    st.markdown(f'{badge(m["band"], m.get("tone", "info"))}', unsafe_allow_html=True)
    st.markdown('<div class="note">From your logistic regression model trained on 614 historical applications '
                '(Kaggle Loan Prediction dataset, one lender). It shows how similar profiles were decided in that old '
                'data. It is <b>not</b> any bank\'s decision and <b>not</b> your chance of approval.</div>',
                unsafe_allow_html=True)
    if not m.get("gender_given"):
        if m["gender_effect"]:
            st.markdown('<div class="warnbox">This historical model uses gender as an input, and for your profile '
                        'changing it changes the result. That is a pattern in old data, not a fair rule.</div>',
                        unsafe_allow_html=True)
        else:
            st.caption("This historical model uses gender as an input. For your profile, changing it does not change the result.")
    if m["factors"]:
        st.markdown("**What pushed the result most** (compared with an average applicant in the data)")
        for name, v in m["factors"]:
            st.markdown(f"- {name}: pushed towards {'approved' if v > 0 else 'not approved'}")
        st.caption("Each variable's effect = model coefficient x (your value - dataset average), with one-hot columns "
                   "added back together. Related variables (like the two incomes) can share effects, so read this as a "
                   "rough guide, not exact causes.")


# ---------------------------- reports page ---------------------------
def page_reports():
    st.markdown("## My reports")
    st.caption("Saved on this computer only, in smartloan_reports.db. Nothing is sent anywhere.")
    rows = list_reports()
    if not rows:
        st.info("No saved reports yet. Run a readiness check and press 'Save to My Reports'.")
        st.button("Start a readiness check", type="primary", on_click=go, args=("Readiness Checker",))
        return
    labels = {r[0]: f"{LOANS[r[2]]['title']} · {r[1]} · score {r[3] if r[3] is not None else '–'}" for r in rows}
    rid = st.selectbox("Choose a report", list(labels), format_func=labels.get)
    if st.button("Delete this report"):
        delete_report(rid)
        st.rerun()
    rep = get_report(rid)
    if rep:
        render_report(rep, saved=True)


# ---------------------------- about page -----------------------------
# ---------------------------- model lab ------------------------------
# The ORIGINAL assignment: 11 Kaggle attributes in -> Loan_Status (Y/N) out.
# Inputs are taken in the dataset's own units and passed straight to the saved
# Pipeline, which does its own preprocessing. Nothing is retrained.
LAB_CHOICES = {"Gender": ["Male", "Female"], "Married": ["Yes", "No"], "Dependents": ["0", "1", "2", "3+"],
               "Education": ["Graduate", "Not Graduate"], "Self_Employed": ["No", "Yes"],
               "Property_Area": ["Urban", "Semiurban", "Rural"]}
LAB_EXAMPLE = {"Gender": "Male", "Married": "Yes", "Dependents": "0", "Education": "Graduate", "Self_Employed": "No",
               "ApplicantIncome": 3800.0, "CoapplicantIncome": 1200.0, "LoanAmount": 128.0, "Loan_Amount_Term": 360,
               "Credit_History": 1.0, "Property_Area": "Semiurban"}


def page_model_lab():
    st.markdown("## Model Lab")
    st.markdown("<p style='font-size:16.5px;color:#33463D;max-width:820px'>My original assignment: predict whether a loan "
                "application is <b>approved (Y)</b> or <b>rejected (N)</b> from the 11 attributes of the Kaggle Loan "
                "Prediction dataset, using my trained logistic regression model.</p>", unsafe_allow_html=True)

    info = load_model_check()
    if info.get("model") is None:
        st.error("The model could not be loaded. " + " ".join(info["messages"]))
        return
    features = info.get("features") or []
    expected = set(LAB_EXAMPLE)
    if set(features) != expected:
        st.error("The saved model expects different inputs from the 11 Kaggle attributes, so Model Lab can't "
                 f"feed it safely. Model expects: {', '.join(features) or 'unknown'}.")
        return
    terms = info.get("terms") or [12, 36, 60, 84, 120, 180, 240, 300, 360, 480]
    st.markdown('<div class="note">Enter values in the <b>dataset\'s own units</b>: incomes as in the dataset, '
                'LoanAmount in <b>thousands</b>, Loan_Amount_Term in <b>months</b>. The fields start with example '
                'values close to a typical applicant in the data.</div>', unsafe_allow_html=True)

    with st.form("model_lab"):
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown('<div class="section-title">Applicant</div>', unsafe_allow_html=True)
            gender = st.selectbox("Gender", LAB_CHOICES["Gender"], key="lab_Gender")
            married = st.selectbox("Married", LAB_CHOICES["Married"], key="lab_Married")
            dependents = st.selectbox("Dependents", LAB_CHOICES["Dependents"], key="lab_Dependents")
            education = st.selectbox("Education", LAB_CHOICES["Education"], key="lab_Education")
        with c2:
            st.markdown('<div class="section-title">Income and work</div>', unsafe_allow_html=True)
            self_emp = st.selectbox("Self_Employed", LAB_CHOICES["Self_Employed"], key="lab_Self_Employed")
            app_inc = st.number_input("ApplicantIncome", min_value=0.0, value=LAB_EXAMPLE["ApplicantIncome"],
                                      step=100.0, key="lab_ApplicantIncome")
            co_inc = st.number_input("CoapplicantIncome", min_value=0.0, value=LAB_EXAMPLE["CoapplicantIncome"],
                                     step=100.0, key="lab_CoapplicantIncome")
            credit = st.selectbox("Credit_History", [1.0, 0.0], key="lab_Credit_History",
                                  format_func=lambda v: "1.0 - meets guidelines" if v == 1.0 else "0.0 - does not meet guidelines")
        with c3:
            st.markdown('<div class="section-title">Loan and property</div>', unsafe_allow_html=True)
            amount = st.number_input("LoanAmount (in thousands)", min_value=1.0, value=LAB_EXAMPLE["LoanAmount"],
                                     step=1.0, key="lab_LoanAmount")
            term_default = terms.index(360) if 360 in terms else len(terms) - 1
            term = st.selectbox("Loan_Amount_Term (months)", terms, index=term_default, key="lab_Loan_Amount_Term")
            area = st.selectbox("Property_Area", LAB_CHOICES["Property_Area"], index=1, key="lab_Property_Area")
        submitted = st.form_submit_button("Predict Loan Status", type="primary")

    row = {"Gender": gender, "Married": married, "Dependents": dependents, "Education": education,
           "Self_Employed": self_emp, "ApplicantIncome": float(app_inc), "CoapplicantIncome": float(co_inc),
           "LoanAmount": float(amount), "Loan_Amount_Term": float(term), "Credit_History": float(credit),
           "Property_Area": area}
    if submitted:
        ss.lab_result = lab_predict(info, row)
        ss.lab_row = row
    result, shown_row = ss.get("lab_result"), ss.get("lab_row")
    if not result:
        return

    if result.get("error"):
        st.error(result["error"])
        return
    approved = result["approved"]
    colour, bg = ("#0B6B47", "#E3F4EA") if approved else ("#9B2F39", "#FBEAEC")
    st.markdown(f"""<div style="background:{bg};border-radius:16px;padding:22px 26px;margin:14px 0">
        <div style="font-size:13px;color:#5E7268;font-weight:600">Predicted Loan_Status</div>
        <div style="font-family:Manrope,sans-serif;font-size:34px;font-weight:800;color:{colour};line-height:1.2">
        {result['label']} – {'Approved' if approved else 'Rejected'}</div>
        <div style="font-size:14px;color:#33463D;margin-top:6px">The model's score for '{result['positive']}' is
        {result['score']:.2f} (decision line {result['cutoff']}). This is a model score, not a calibrated probability.</div>
        </div>""", unsafe_allow_html=True)
    if result["out_of_range"]:
        st.markdown('<div class="warnbox">Some values are outside the range of the 614 historical applications: '
                    + "; ".join(result["out_of_range"]) + ". The model is extrapolating, so treat this result with "
                    "extra caution.</div>", unsafe_allow_html=True)
    with st.expander("The 11 attributes sent to the model"):
        st.dataframe(pd.DataFrame([shown_row]).T.rename(columns={0: "Value"}).astype(str))
        st.caption("Passed to the saved Pipeline in this exact column order; its preprocessor handles the encoding.")
    if result["factors"]:
        with st.expander("Which attributes pushed this result"):
            for name, v in result["factors"]:
                st.markdown(f"- **{name}**: pushed towards {'approved' if v > 0 else 'rejected'}")
            st.caption("Effect = coefficient x (value - dataset average) in the model's encoded space, one-hot columns "
                       "added back together. Related attributes can share effects, so this is a rough guide.")
    st.caption("Academic demonstration: a prediction from 614 historical applications of one lender (Kaggle Loan "
               "Prediction dataset). It is not a bank decision and does not cover loan types - SmartLoan's five loan "
               "journeys use published rules and financial calculations instead.")


def lab_predict(info, row):
    """Runs the saved Pipeline on one row of the 11 attributes. Returns a plain dict."""
    model = info["model"]
    try:
        X = pd.DataFrame([row])[info["features"]]               # exact order the model was trained with
        pred = str(model.predict(X)[0])
        classes = info.get("classes") or [str(c) for c in model.classes_]
        positive = info.get("positive") or positive_label(model)
        if pred not in classes:
            return {"error": f"The model returned an unexpected value: {pred}"}
        score = float(model.predict_proba(X)[0][classes.index(positive)]) if hasattr(model, "predict_proba") else float("nan")
    except Exception as e:
        return {"error": f"The model could not make a prediction: {e}"}
    out_of_range = [f"{c} = {row[c]:,.0f} (data range {lo:,.0f}-{hi:,.0f})"
                    for c, (lo, hi) in (info.get("ranges") or {}).items() if row[c] > 0 and not lo <= row[c] <= hi]
    factors = []
    if info.get("explainer"):
        try:
            factors = [(c, round(v, 3)) for c, v in explain(model, info["explainer"], X)[:5]]
        except Exception:
            factors = []
    return {"label": pred, "approved": pred == positive, "positive": positive, "score": score, "cutoff": 0.5,
            "out_of_range": out_of_range, "factors": factors}


def page_about():
    st.markdown("## About SmartLoan")
    st.markdown("""
**The problem.** Many people apply for loans without knowing which loan fits, what lenders look at, what it will
really cost, or which documents they need. Rejections and costly surprises follow.

**Who it's for.** Individual applicants: students and parents, families buying a home, vehicle buyers,
salaried employees and small-business owners.

**What SmartLoan does.** Understand → Explore → Assess → Prepare → Move forward. It guides a person through
loan-specific questions and produces a readiness report with clear next steps.
""")
    st.markdown("### How the readiness checker works")
    st.markdown("""
| Part | What it does | Method |
|---|---|---|
| Financial readiness | EMI, total interest, share of income going to EMIs (FOIR) or business profit cover (DSCR) | Standard reducing-balance EMI formula at the lender's published rate range |
| Eligibility readiness | Compares answers with each listed product's rules: met / not met / missing / not published | Rules stored with source link and date; demo lender clearly marked |
| Document readiness | Loan-specific checklist marked Available / Not yet / Not applicable | Share of applicable documents available (not verified) |
| Historical pattern | Your logistic regression model's view of similar past applications | Home and personal loans only; never used for other loan types |
""")
    st.markdown("**Readiness score (0–100)** = average of the three readiness parts that could be calculated. "
                "These reference bands are SmartLoan's own, not bank rules:")
    st.markdown("- FOIR up to " + ", ".join(f"{lim}% → {s}" for lim, s in FOIR_BANDS) + ", above that → 10")
    st.markdown("- DSCR at least " + ", ".join(f"{lim} → {s}" for lim, s in DSCR_BANDS) + ", below that → 10")
    st.markdown("- Eligibility = share of judged rules met (closest listed product). Documents = share available.")

    st.markdown("### The machine learning model")
    info = load_model_check()
    st.markdown("""
**Data:** Kaggle *Loan Prediction Problem* — 614 historical applications, 13 columns, target `Loan_Status`.
**Academic work:** data cleaning, EDA, Chi-square and Mann–Whitney tests with Bonferroni correction, feature
engineering (TotalIncome, LoanToIncomeRatio), Logistic Regression, Balanced Logistic Regression, Random Forest,
threshold tuning, cross-validation (~79.8% accuracy), and group-wise fairness checks.
""")
    with st.container(border=True):
        st.markdown("**Live model check (run on this computer)**")
        st.markdown(f"- Model file: `{MODEL_FILE.relative_to(ROOT)}` — {'found' if MODEL_FILE.exists() else 'not found'}")
        if info.get("type"):
            steps = f" with steps {[n for n, _ in info['model'].steps]}" if info.get("pipeline") else ""
            st.markdown(f"- Model type: {info['type']}{steps}")
        if info.get("features"):
            st.markdown(f"- Features the model expects ({len(info['features'])}): " + ", ".join(f"`{f}`" for f in info["features"]))
        if info.get("dataset"):
            st.markdown(f"- Dataset used for the check: `{info['dataset']}` ({info['rows']} rows, "
                        f"{info['approval_rate']:.0%} approved)")
        if info.get("accuracy") is not None:
            st.markdown(f"- Accuracy of your saved model on that dataset: **{info['accuracy']:.1%}** "
                        f"(input format: {info['encoding']}; ratio: {info['ratio']})")
            st.caption("This is a consistency check that the app feeds your model correctly. It uses the same rows the "
                       "model learned from, so it is NOT an independent accuracy measure. Your notebook's cross-validation "
                       "(~79.8%) is the honest performance estimate.")
            if info.get("classes"):
                st.markdown(f"- Output classes: {', '.join(info['classes'])} (approved = `{info['positive']}`)")
        status = "✅ Connected (consistency check passed)" if info["ok"] else "⚠️ Not connected"
        st.markdown(f"- Status: **{status}**")
        for msg in info["messages"]:
            st.markdown(f'<div class="warnbox">{msg}</div>', unsafe_allow_html=True)
        for err in info.get("errors", [])[:4]:
            st.caption(err)

    st.markdown("### Limitations")
    st.markdown("""
- The dataset records past approval decisions of one lender, not repayment or default. It cannot predict today's bank decisions.
- It is small (614 rows) and older; incomes today are often outside its range. SmartLoan's journeys then show no
  model result, and Model Lab shows a warning.
- It has no separate data for education, vehicle or business loans, so the model is not used for them.
- Historical data can contain bias; the app tests whether the result changes with gender and says so.
- Real lenders publish only part of their rules. 'Not published' is shown honestly instead of guessed.
""")
    st.markdown("### Implemented vs future")
    st.markdown("""
**Implemented:** Model Lab (the original 11-attribute Y/N prediction), five loan-specific journeys, guided wizard with validation and editing, EMI and affordability
calculations, published-rule checks, document checklist, readiness report with charts, saved reports (local SQLite),
model integration with live verification.

**Future:** more verified lenders and regular rate updates, document upload with text extraction, Balanced Logistic
Regression comparison in the app, repayment-outcome data, user accounts, and a bank-employee view.
""")


# =====================================================================
# 10. ROUTER
# =====================================================================
{"Home": page_home, "Explore Loans": page_explore, "Model Lab": page_model_lab, "Readiness Checker": page_checker,
 "My Reports": page_reports, "About SmartLoan": page_about}[ss.nav]()

st.markdown("---")
st.caption("SmartLoan provides guidance only. It is not a bank, does not approve loans and does not guarantee any outcome. "
           "Lender information comes from official public pages (with dates) or a clearly marked fictional demo lender.")
