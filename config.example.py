"""
config.example.py
==================
Copy this file to config.py and fill in your credentials.

    cp config.example.py config.py

config.py is git-ignored so your credentials are never committed.
"""

# ─────────────────────────────────────────────────────────────────────────────
#  Email Settings
# ─────────────────────────────────────────────────────────────────────────────

EMAIL_SENDER    = "your_gmail@gmail.com"   # Gmail you'll send FROM
EMAIL_PASSWORD  = "xxxx xxxx xxxx xxxx"    # Gmail App Password (16-char, NOT your login password)
EMAIL_RECIPIENT = "your_email@gmail.com"   # Where alerts are delivered (can be same as sender)

# How to get a Gmail App Password:
#   1. Go to myaccount.google.com → Security → 2-Step Verification (must be ON)
#   2. Search "App passwords" → create one → name it "Stock Alert"
#   3. Copy the 16-character code and paste above


# ─────────────────────────────────────────────────────────────────────────────
#  Sector / Theme Filter  (AI & Automation · Healthcare · IT)
# ─────────────────────────────────────────────────────────────────────────────

TARGET_SECTORS = [
    "Technology",
    "Healthcare",
]

TARGET_INDUSTRIES = [
    # AI & Automation
    "Software—Application",
    "Software—Infrastructure",
    "Software - Application",
    "Software - Infrastructure",
    "Information Technology Services",
    "Computer Hardware",
    "Semiconductors",
    "Semiconductor Equipment & Materials",
    "Electronic Components",
    "Scientific & Technical Instruments",
    "Internet Content & Information",
    # Healthcare & Health IT
    "Health Information Services",
    "Medical Devices",
    "Medical Instruments & Supplies",
    "Diagnostics & Research",
    "Biotechnology",
    "Drug Manufacturers—Specialty & Generic",
    "Medical Care Facilities",
    "Health Care Plans",
    "Healthcare",
]

# Keyword fallback — catches edge cases where yfinance sector/industry is vague
THEME_KEYWORDS = [
    "software", "cloud", "saas", "data", "analytics", "cyber", "security",
    "semiconductor", "chip", "ai ", "artificial", "automat", "robot",
    "machine learning", "digital health", "telehealth", "medtech",
    "health tech", "biotech", "genomic", "diagnostic", "medical",
    "healthcare", "hospital", "pharma", "drug", "clinical",
    "information technology", "it services", "tech",
]


# ─────────────────────────────────────────────────────────────────────────────
#  Fundamental Filters
# ─────────────────────────────────────────────────────────────────────────────

MAX_PE_RATIO       = 25     # Trailing or Forward P/E must be ≤ this
MIN_REVENUE_GROWTH = 0.10   # YoY revenue growth ≥ 10%
MAX_DEBT_TO_EQUITY = 1.0    # Debt-to-Equity ≤ 1.0
MIN_ROE            = 0.10   # Return on Equity ≥ 10%
MIN_PROFIT_MARGIN  = 0.05   # Net profit margin ≥ 5%
MIN_CURRENT_RATIO  = 1.0    # Current ratio ≥ 1.0 (liquidity check)


# ─────────────────────────────────────────────────────────────────────────────
#  Market Cap Filter (USD)
# ─────────────────────────────────────────────────────────────────────────────

MIN_MARKET_CAP = 50_000_000       # $50M  — Micro Cap lower bound
MAX_MARKET_CAP = 2_000_000_000    # $2B   — Small Cap upper bound


# ─────────────────────────────────────────────────────────────────────────────
#  Technical Filters
# ─────────────────────────────────────────────────────────────────────────────

RSI_PERIOD       = 14
RSI_MIN          = 30     # Exclude extreme oversold stocks
RSI_MAX          = 65     # Exclude overbought stocks
PRICE_ABOVE_MA50 = True   # Price must be above 50-day moving average
MA50_MA200_CHECK = True   # 50-day MA must be above 200-day MA (uptrend confirmation)
MIN_AVG_VOLUME   = 50_000 # Minimum 20-day average daily volume


# ─────────────────────────────────────────────────────────────────────────────
#  Screener Behavior
# ─────────────────────────────────────────────────────────────────────────────

RATE_LIMIT_DELAY = 0.4   # Seconds to wait between yfinance API calls
MAX_TICKERS      = 600   # Max tickers to screen per run (set None for all)
