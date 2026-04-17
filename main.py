"""
US Small/Micro Cap Stock Alert System
======================================
Screens US equities focused on AI & Automation, Healthcare, and IT
with strong fundamentals + technical signals, then emails an alert.

Run:
    python main.py

Schedule daily (see README for cron / Task Scheduler setup).
"""

import yfinance as yf
import pandas as pd
import numpy as np
import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
import time
import warnings
warnings.filterwarnings("ignore")

# ── Load config ───────────────────────────────────────────────────────────────
try:
    import config as cfg
except ModuleNotFoundError:
    raise SystemExit(
        "\n❌  config.py not found.\n"
        "    Copy config.example.py → config.py and fill in your credentials.\n"
    )

# ── Fallback ticker list (used if Wikipedia is unreachable) ───────────────────
FALLBACK_TICKERS = [
    "ACLS","AEIS","ALRM","AMBA","AMPH","AGYS","AHCO","AIXI","AIOT","AKTS",
    "ALKS","AMKR","AMRX","AMSC","AOSL","APEI","APPF","APPS","ARCB","ARDX",
    "ASIX","ASND","ASPS","ATRC","ATRI","ATTO","AUPH","AVAV","AXNX","AXSM",
    "AZPN","BCPC","BRKR","CDNA","CERS","CLFD","CLPS","CMPR","CNXC","CODA",
    "COHU","COUP","CRNX","CSGS","CTLP","CTXS","DCBO","DIOD","DMRC","DOCS",
    "DOMO","DUOL","DVAX","EGHT","EIDX","EMED","ENFN","EVBG","EVGN","EVLV",
    "EXTR","FIVN","FLGT","FROG","FSLY","GDRX","GHSI","GKOS","GOSS","GTLB",
    "HCAT","HCP","HIMS","HLTH","HMPT","HOLO","HUMA","HYLN","IART","ICAD",
    "IDCC","IDEX","IDYA","ILMN","IMVT","INMD","INSG","INSW","INTA","IREN",
    "IRWD","ISRG","ITIC","JAMF","JOBY","KALA","KPLT","KRYS","KTOS","LGND",
    "LPSN","LQDT","LSPD","MAPS","MASI","MASS","MDGL","MDXG","MEDS","MGNI",
    "MGNX","MIME","MITK","MLNK","MMYT","MNKD","MODN","MORF","MPWR","MRNA",
    "MRUS","NARI","NBIX","NBTB","NCNO","NDLS","NKTR","NOVA","NRIX","NTNX",
    "NVCR","NVEI","ONEM","OPCH","OPRA","OSIS","PACB","PAYO","PCVX","PDFS",
    "PHAT","PHVS","PING","PLRX","PNTM","PODD","PRCT","PRGS","PRVA","PSFE",
    "PSTG","PTCT","PTGX","QNST","QDEL","QNST","RAVN","RCKT","RDVT","RELY",
    "REPL","RGEN","RPAY","RPID","RRTS","RXST","RYTM","SAFE","SDGR","SEMR",
    "SHCR","SILK","SMAR","SMMT","SMPL","SNCY","SNOW","SOUN","SPOK","SPSC",
    "SSYS","STOK","STRM","SWAV","SYNH","TASK","TBPH","TCMD","TDOC","TDUP",
    "TENB","TGTX","TLRY","TMCI","TNXP","TPTX","TRCN","TRHC","TRMB","TRUP",
    "TVTX","TWST","TXMD","UCTT","UPLD","UPWK","VERA","VNDA","VRNS","VRNT",
    "VRTX","VTRS","VXRT","WKME","XAIR","XBIO","XNCR","XPEL","XTLB","YGTY",
    "YMAB","ZETA","ZING","ZLAB","ZMCO","ZNTL","ZS",
]


# ─────────────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────────────

def get_sp600_tickers() -> list:
    """Fetch S&P Small Cap 600 tickers from Wikipedia."""
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies"
    try:
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        soup = BeautifulSoup(resp.text, "html.parser")
        table = (soup.find("table", {"id": "constituents"}) or
                 soup.find("table", {"class": "wikitable"}))
        df  = pd.read_html(str(table))[0]
        col = "Symbol" if "Symbol" in df.columns else df.columns[0]
        tickers = [t.strip().replace(".", "-") for t in df[col].tolist()]
        print(f"  ✅  Loaded {len(tickers)} tickers from S&P 600")
        return tickers
    except Exception as e:
        print(f"  ⚠️   Wikipedia fetch failed ({e}). Using fallback ticker list.")
        return FALLBACK_TICKERS


def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    delta = prices.diff()
    gain  = delta.clip(lower=0).rolling(window=period, min_periods=period).mean()
    loss  = (-delta.clip(upper=0)).rolling(window=period, min_periods=period).mean()
    rs    = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def passes_theme_filter(info: dict) -> bool:
    """Return True if the stock belongs to a target sector/industry/theme."""
    if not (cfg.TARGET_SECTORS or cfg.TARGET_INDUSTRIES or cfg.THEME_KEYWORDS):
        return True  # filter disabled
    sector   = (info.get("sector")   or "").strip()
    industry = (info.get("industry") or "").strip()
    combined = (sector + " " + industry).lower()
    return (
        any(s.lower() in combined for s in cfg.TARGET_SECTORS)   or
        any(i.lower() in combined for i in cfg.TARGET_INDUSTRIES) or
        any(k.lower() in combined for k in cfg.THEME_KEYWORDS)
    )


# ─────────────────────────────────────────────────────────────────────────────
#  Core screener
# ─────────────────────────────────────────────────────────────────────────────

def screen_stock(ticker: str) -> dict | None:
    """Apply all filters to a single ticker. Returns metrics dict or None."""
    try:
        stk  = yf.Ticker(ticker)
        info = stk.info

        # Market Cap
        mkt_cap = info.get("marketCap") or 0
        if not (cfg.MIN_MARKET_CAP <= mkt_cap <= cfg.MAX_MARKET_CAP):
            return None

        # Sector / Theme
        if not passes_theme_filter(info):
            return None

        # P/E Ratio
        pe = info.get("trailingPE") or info.get("forwardPE")
        if pe is None or pe <= 0 or pe > cfg.MAX_PE_RATIO:
            return None

        # Revenue Growth
        rev_growth = info.get("revenueGrowth")
        if rev_growth is not None and rev_growth < cfg.MIN_REVENUE_GROWTH:
            return None

        # Debt / Equity  (yfinance returns as %, e.g. 50 = 0.5x)
        de = info.get("debtToEquity")
        if de is not None and de > cfg.MAX_DEBT_TO_EQUITY * 100:
            return None

        # Return on Equity
        roe = info.get("returnOnEquity")
        if roe is not None and roe < cfg.MIN_ROE:
            return None

        # Profit Margin
        pm = info.get("profitMargins")
        if pm is not None and pm < cfg.MIN_PROFIT_MARGIN:
            return None

        # Current Ratio (liquidity)
        cr = info.get("currentRatio")
        if cr is not None and cr < cfg.MIN_CURRENT_RATIO:
            return None

        # ── Technicals ───────────────────────────────────────────────
        hist = stk.history(period="1y")
        if hist.empty or len(hist) < 55:
            return None

        close         = hist["Close"]
        current_price = close.iloc[-1]
        ma50          = close.rolling(50).mean().iloc[-1]
        ma200         = close.rolling(200).mean().iloc[-1] if len(hist) >= 200 else None

        if cfg.PRICE_ABOVE_MA50 and current_price < ma50:
            return None
        if cfg.MA50_MA200_CHECK and ma200 is not None and ma50 < ma200:
            return None

        rsi_series  = calculate_rsi(close, cfg.RSI_PERIOD)
        current_rsi = rsi_series.iloc[-1]
        if not (cfg.RSI_MIN <= current_rsi <= cfg.RSI_MAX):
            return None

        avg_vol = hist["Volume"].tail(20).mean()
        if avg_vol < cfg.MIN_AVG_VOLUME:
            return None

        vol_trend    = "↑ Rising" if avg_vol > hist["Volume"].tail(50).mean() else "↓ Falling"
        w52_high     = hist["High"].max()
        w52_low      = hist["Low"].min()
        pct_from_high = ((current_price - w52_high) / w52_high) * 100
        eps_growth   = info.get("earningsGrowth")

        return {
            "Ticker":             ticker,
            "Company":            info.get("shortName", ticker),
            "Sector":             info.get("sector", "N/A"),
            "Industry":           info.get("industry", "N/A"),
            "Price ($)":          round(current_price, 2),
            "Mkt Cap ($M)":       round(mkt_cap / 1_000_000, 1),
            "P/E":                round(pe, 1),
            "Rev Growth (%)":     round(rev_growth * 100, 1) if rev_growth is not None else "N/A",
            "EPS Growth (%)":     round(eps_growth * 100, 1) if eps_growth is not None else "N/A",
            "D/E Ratio":          round(de / 100, 2)         if de  is not None else "N/A",
            "ROE (%)":            round(roe * 100, 1)        if roe is not None else "N/A",
            "Profit Margin (%)":  round(pm * 100, 1)         if pm  is not None else "N/A",
            "Current Ratio":      round(cr, 2)               if cr  is not None else "N/A",
            "RSI (14)":           round(current_rsi, 1),
            "MA 50":              round(ma50, 2),
            "MA 200":             round(ma200, 2)            if ma200 is not None else "N/A",
            "52W High ($)":       round(w52_high, 2),
            "52W Low ($)":        round(w52_low, 2),
            "% from 52W High":    round(pct_from_high, 1),
            "Vol Trend":          vol_trend,
            "Avg Vol (20d)":      int(avg_vol),
        }

    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
#  Email
# ─────────────────────────────────────────────────────────────────────────────

def build_email_html(df: pd.DataFrame) -> str:
    date_str = datetime.now().strftime("%B %d, %Y")
    count    = len(df)

    body = (
        f"<p>Found <strong style='color:#27ae60'>{count} stock(s)</strong> "
        f"matching all criteria on {date_str}.</p>"
        + df.to_html(index=False, border=0, classes="stock-table", escape=False)
        if not df.empty
        else "<p>No stocks passed the screening criteria today. Try relaxing the filters.</p>"
    )

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body        {{ font-family:'Helvetica Neue',Arial,sans-serif; background:#f4f6f8; color:#2c3e50; margin:0; padding:0; }}
  .wrapper    {{ max-width:960px; margin:30px auto; background:#fff; border-radius:8px;
                 box-shadow:0 2px 12px rgba(0,0,0,0.08); overflow:hidden; }}
  .header     {{ background:linear-gradient(135deg,#1a237e,#283593); color:#fff; padding:24px 32px; }}
  .header h1  {{ margin:0; font-size:22px; letter-spacing:0.5px; }}
  .header p   {{ margin:4px 0 0; opacity:.85; font-size:13px; }}
  .content    {{ padding:24px 32px; }}
  .filters    {{ background:#f0f4ff; border-left:4px solid #3f51b5; padding:12px 16px;
                 border-radius:4px; margin-bottom:20px; font-size:13px; }}
  .filters h3 {{ margin:0 0 8px; font-size:14px; color:#3f51b5; }}
  .filters ul {{ margin:0; padding-left:18px; line-height:1.9; }}
  .stock-table           {{ border-collapse:collapse; width:100%; font-size:12px; margin-top:10px; }}
  .stock-table thead th  {{ background:#1a237e; color:#fff; padding:9px 10px; text-align:left; white-space:nowrap; }}
  .stock-table tbody td  {{ padding:7px 10px; border-bottom:1px solid #e8edf2; white-space:nowrap; }}
  .stock-table tbody tr:nth-child(even) {{ background:#f7f9fc; }}
  .stock-table tbody tr:hover           {{ background:#e8f0fe; }}
  .footer     {{ background:#f4f6f8; padding:16px 32px; font-size:11px; color:#90a4ae; }}
</style>
</head>
<body>
<div class="wrapper">
  <div class="header">
    <h1>📊 US Small/Micro Cap Stock Alert</h1>
    <p>{date_str} &nbsp;|&nbsp; AI &amp; Automation · Healthcare · IT &nbsp;|&nbsp; Fundamental + Technical Screener</p>
  </div>
  <div class="content">
    <div class="filters">
      <h3>🔍 Active Filters</h3>
      <ul>
        <li>Theme: <b>AI &amp; Automation · Healthcare · Information Technology</b></li>
        <li>Market Cap: <b>${cfg.MIN_MARKET_CAP//1_000_000}M – ${cfg.MAX_MARKET_CAP//1_000_000_000}B</b></li>
        <li>P/E Ratio ≤ <b>{cfg.MAX_PE_RATIO}</b></li>
        <li>Revenue Growth ≥ <b>{cfg.MIN_REVENUE_GROWTH*100:.0f}%</b></li>
        <li>Debt/Equity ≤ <b>{cfg.MAX_DEBT_TO_EQUITY}</b> &nbsp;|&nbsp; ROE ≥ <b>{cfg.MIN_ROE*100:.0f}%</b></li>
        <li>Profit Margin ≥ <b>{cfg.MIN_PROFIT_MARGIN*100:.0f}%</b> &nbsp;|&nbsp; Current Ratio ≥ <b>{cfg.MIN_CURRENT_RATIO}</b></li>
        <li>RSI (14-day): <b>{cfg.RSI_MIN} – {cfg.RSI_MAX}</b></li>
        <li>Price above 50-day MA &nbsp;|&nbsp; MA50 above MA200 (confirmed uptrend)</li>
        <li>Avg Volume (20d) ≥ <b>{cfg.MIN_AVG_VOLUME:,}</b></li>
      </ul>
    </div>
    {body}
  </div>
  <div class="footer">
    ⚠️ For informational purposes only. Not financial advice. Always conduct your own due diligence before investing.<br>
    Generated by Stock Alert System &nbsp;|&nbsp; {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
  </div>
</div>
</body>
</html>"""


def send_email(df: pd.DataFrame) -> None:
    count   = len(df)
    subject = (
        f"🔔 Stock Alert: {count} Match(es) — {datetime.now().strftime('%Y-%m-%d')}"
        if count > 0
        else f"Stock Screener — No matches today ({datetime.now().strftime('%Y-%m-%d')})"
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = cfg.EMAIL_SENDER
    msg["To"]      = cfg.EMAIL_RECIPIENT
    msg.attach(MIMEText(build_email_html(df), "html"))

    if not df.empty:
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        part = MIMEBase("application", "octet-stream")
        part.set_payload(csv_bytes)
        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition", "attachment",
            filename=f"stock_alerts_{datetime.now().strftime('%Y%m%d')}.csv"
        )
        msg.attach(part)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(cfg.EMAIL_SENDER, cfg.EMAIL_PASSWORD)
            server.sendmail(cfg.EMAIL_SENDER, cfg.EMAIL_RECIPIENT, msg.as_string())
        print(f"  ✅  Email sent to {cfg.EMAIL_RECIPIENT}")
    except smtplib.SMTPAuthenticationError:
        print("  ❌  Auth failed — check EMAIL_SENDER and EMAIL_PASSWORD in config.py.")
        print("      Use a Gmail App Password, not your regular password.")
    except Exception as e:
        print(f"  ❌  Email error: {e}")


# ─────────────────────────────────────────────────────────────────────────────
#  Main
# ─────────────────────────────────────────────────────────────────────────────

def run_screener() -> pd.DataFrame:
    print("\n" + "="*62)
    print("   US Small/Micro Cap Stock Alert System")
    print(f"   Theme: AI & Automation · Healthcare · IT")
    print(f"   {datetime.now().strftime('%Y-%m-%d  %H:%M:%S')}")
    print("="*62)

    print("\n[1/4] Fetching ticker universe...")
    tickers = get_sp600_tickers()
    if cfg.MAX_TICKERS:
        tickers = tickers[:cfg.MAX_TICKERS]

    print(f"\n[2/4] Screening {len(tickers)} tickers — this may take a few minutes...\n")
    results = []
    for i, ticker in enumerate(tickers, 1):
        result = screen_stock(ticker)
        if result:
            results.append(result)
            print(f"  ✅  PASS  {ticker:8s}  {result['Company'][:45]}")
        elif i % 50 == 0:
            print(f"  ... processed {i}/{len(tickers)}")
        time.sleep(cfg.RATE_LIMIT_DELAY)

    print(f"\n[3/4] Done — {len(results)} stock(s) passed all filters.")

    df = pd.DataFrame(results).sort_values("Mkt Cap ($M)").reset_index(drop=True) \
         if results else pd.DataFrame()

    if not df.empty:
        print("\n  ── Top matches ──")
        print(df[["Ticker", "Company", "Price ($)", "Mkt Cap ($M)",
                   "P/E", "ROE (%)", "RSI (14)", "Vol Trend"]].to_string(index=False))

    print(f"\n[4/4] Sending email to {cfg.EMAIL_RECIPIENT}...")
    send_email(df)

    print("\n" + "="*62 + "\n")
    return df


if __name__ == "__main__":
    run_screener()
