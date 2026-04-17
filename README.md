# 📊 US Small/Micro Cap Stock Alert System

A Python-based stock screener that automatically identifies high-potential **US small and micro cap equities** in the **AI & Automation**, **Healthcare**, and **Information Technology** sectors — filtered by strong fundamentals and healthy technical signals — and delivers a formatted **email alert** with a CSV attachment.

---

## ✨ Features

- **Theme-focused** — Only screens AI/Automation, Healthcare, and IT companies
- **Fundamental filters** — P/E, Revenue Growth, Debt/Equity, ROE, Profit Margin, Current Ratio
- **Technical filters** — RSI (14-day), MA50/MA200 crossover, Volume trend
- **Market cap targeting** — Micro cap ($50M+) to Small cap (up to $2B)
- **Email alert** — Clean HTML report + CSV attachment sent to your inbox
- **Schedulable** — Run daily via cron (Mac/Linux) or Task Scheduler (Windows)
- **Safe for GitHub** — Credentials stay in `config.py` which is git-ignored

---

## 📁 Project Structure

```
stock-alert-system/
├── main.py               # Core screener + email logic
├── config.example.py     # Config template (copy → config.py)
├── requirements.txt      # Python dependencies
├── .gitignore            # Keeps config.py & outputs out of git
├── LICENSE               # MIT
└── README.md
```

> ⚠️ `config.py` is **git-ignored**. Never commit it — it contains your email credentials.

---

## 🚀 Getting Started

### 1. Clone the repo

```bash
git clone https://github.com/your-username/stock-alert-system.git
cd stock-alert-system
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create your config file

```bash
cp config.example.py config.py
```

Open `config.py` and fill in your details:

```python
EMAIL_SENDER    = "your_gmail@gmail.com"
EMAIL_PASSWORD  = "xxxx xxxx xxxx xxxx"   # Gmail App Password
EMAIL_RECIPIENT = "your_email@gmail.com"
```

> **How to get a Gmail App Password:**
> 1. Go to [myaccount.google.com](https://myaccount.google.com) → Security
> 2. Enable **2-Step Verification** (required)
> 3. Search **"App passwords"** → create one → name it `Stock Alert`
> 4. Copy the 16-character code into `EMAIL_PASSWORD`

### 4. Run the screener

```bash
python main.py
```

The script will screen ~600 tickers (takes ~5–10 minutes), print matches to the terminal, and email you the results.

---

## 🔍 Filters Applied

| Category | Filter | Default |
|---|---|---|
| **Theme** | Sector / Industry / Keywords | AI, Automation, Healthcare, IT |
| **Market Cap** | Min | $50M (Micro Cap) |
| **Market Cap** | Max | $2B (Small Cap) |
| **Fundamental** | P/E Ratio | ≤ 25 |
| **Fundamental** | Revenue Growth (YoY) | ≥ 10% |
| **Fundamental** | Debt / Equity | ≤ 1.0 |
| **Fundamental** | Return on Equity | ≥ 10% |
| **Fundamental** | Profit Margin | ≥ 5% |
| **Fundamental** | Current Ratio | ≥ 1.0 |
| **Technical** | RSI (14-day) | 30 – 65 |
| **Technical** | Price vs MA50 | Price above MA50 |
| **Technical** | MA50 vs MA200 | MA50 above MA200 (uptrend) |
| **Technical** | Avg Daily Volume | ≥ 50,000 |

All thresholds can be edited in `config.py`.

---

## 📧 Email Report

Each alert email includes:

- Summary of active filters
- Full results table: Ticker, Company, Sector, Industry, Price, Market Cap, P/E, Revenue Growth, EPS Growth, D/E, ROE, Profit Margin, Current Ratio, RSI, MA50, MA200, 52-Week High/Low, Volume Trend
- CSV attachment for analysis in Excel / Google Sheets

---

## ⏰ Scheduling Daily Alerts

### macOS / Linux (cron)

Run at **6:30 AM every weekday**:

```bash
crontab -e
```

Add this line:

```
30 6 * * 1-5 /usr/bin/python3 /path/to/stock-alert-system/main.py >> /path/to/alert.log 2>&1
```

### Windows (Task Scheduler)

1. Open **Task Scheduler** → Create Basic Task
2. Trigger: **Daily** at 6:30 AM, repeat Mon–Fri
3. Action: Start a program → `python.exe`
4. Arguments: `C:\path\to\stock-alert-system\main.py`

---

## ⚙️ Customisation

Edit `config.py` to tune the screener to your preferences:

- **Add more sectors** → extend `TARGET_SECTORS`
- **Widen or narrow fundamentals** → adjust `MAX_PE_RATIO`, `MIN_ROE`, etc.
- **Change market cap range** → update `MIN_MARKET_CAP` / `MAX_MARKET_CAP`
- **Relax technicals** → increase `RSI_MAX` or set `MA50_MA200_CHECK = False`

---

## 🛠️ Tech Stack

- [yfinance](https://github.com/ranaroussi/yfinance) — stock data
- [pandas](https://pandas.pydata.org/) — data manipulation
- [numpy](https://numpy.org/) — RSI calculation
- [requests](https://requests.readthedocs.io/) + [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/) — ticker list scraping
- Python `smtplib` — email delivery

---

## ⚠️ Disclaimer

This tool is for **informational and educational purposes only**. It is **not financial advice**. Past performance of screened stocks does not guarantee future results. Always conduct your own due diligence before making any investment decisions.

---

## 📄 License

MIT © 2026 Yash Gupta
