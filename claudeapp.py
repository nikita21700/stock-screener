"""
Stock Screener — Fundamental + Technical
-----------------------------------------
A free, auto-updating stock screener that ranks S&P 500 companies on a
combined fundamental + technical score. Built with Streamlit + yfinance.

Run locally:        streamlit run app.py
Deploy free at:     https://share.streamlit.io  (Streamlit Community Cloud)

No API key required. Data comes from Yahoo Finance via the yfinance library.
"""

import time
from datetime import datetime

import pandas as pd
import numpy as np
import streamlit as st
import yfinance as yf

# ----------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------
st.set_page_config(page_title="Stock Screener", page_icon="📈", layout="wide")

st.title("📈 Stock Screener")
st.caption(
    "Ranks S&P 500 companies on a combined fundamental + technical score. "
    "Data via Yahoo Finance — no API key needed."
)

# ----------------------------------------------------------------------
# Universe: the list of tickers to screen.
# We pull the current S&P 500 constituents from Wikipedia so the list
# stays current automatically. If that fails, we fall back to a small
# built-in list so the app still runs.
# ----------------------------------------------------------------------
@st.cache_data(ttl=60 * 60 * 24)  # refresh the constituent list once a day
def get_universe():
    try:
        url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
        tables = pd.read_html(url)
        df = tables[0]
        tickers = df["Symbol"].str.replace(".", "-", regex=False).tolist()
        return tickers
    except Exception:
        # Fallback list so the app always works
        return [
            "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA",
            "JPM", "V", "JNJ", "WMT", "PG", "MA", "HD", "XOM", "CVX",
            "ABBV", "KO", "PEP", "COST", "MRK", "BAC", "AVGO", "DIS",
        ]


# ----------------------------------------------------------------------
# Fetch + score a single stock.
# Fundamentals come from .info; technicals are computed from price history.
# Everything is wrapped in try/except because some tickers have missing
# fields, and we never want one bad ticker to crash the whole screen.
# ----------------------------------------------------------------------
def rsi(series, period=14):
    """Relative Strength Index — momentum indicator, 0-100."""
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = -delta.clip(upper=0).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))


@st.cache_data(ttl=60 * 30)  # cache each stock's data for 30 minutes
def fetch_stock(ticker):
    try:
        tk = yf.Ticker(ticker)
        info = tk.info
        hist = tk.history(period="1y")

        if hist.empty or len(hist) < 50:
            return None

        price = hist["Close"].iloc[-1]
        ma50 = hist["Close"].rolling(50).mean().iloc[-1]
        ma200 = hist["Close"].rolling(200).mean().iloc[-1] if len(hist) >= 200 else np.nan
        rsi_val = rsi(hist["Close"]).iloc[-1]

        return {
            "Ticker": ticker,
            "Name": info.get("shortName", ticker),
            "Sector": info.get("sector", "—"),
            "Price": price,
            # Fundamentals
            "PE": info.get("trailingPE", np.nan),
            "PB": info.get("priceToBook", np.nan),
            "ROE": info.get("returnOnEquity", np.nan),
            "DebtToEquity": info.get("debtToEquity", np.nan),
            "RevGrowth": info.get("revenueGrowth", np.nan),
            "ProfitMargin": info.get("profitMargins", np.nan),
            # Technicals
            "RSI": rsi_val,
            "MA50": ma50,
            "MA200": ma200,
            "AboveMA50": price > ma50 if not np.isnan(ma50) else False,
            "AboveMA200": price > ma200 if not np.isnan(ma200) else False,
        }
    except Exception:
        return None


# ----------------------------------------------------------------------
# Scoring. We turn raw metrics into a 0-100 score by ranking each metric
# across all stocks (percentile rank), so no single metric's scale
# dominates. Higher = more attractive on that dimension.
# ----------------------------------------------------------------------
def score_stocks(df):
    df = df.copy()

    def pct_rank(col, ascending=True):
        # ascending=True means smaller is better (e.g. low P/E -> high score)
        return df[col].rank(ascending=not ascending, pct=True) * 100

    # --- Fundamental sub-scores (lower P/E, P/B, debt = better) ---
    fund = pd.DataFrame(index=df.index)
    fund["pe"] = pct_rank("PE", ascending=False)          # low PE is good
    fund["pb"] = pct_rank("PB", ascending=False)          # low PB is good
    fund["roe"] = pct_rank("ROE", ascending=True)         # high ROE is good
    fund["debt"] = pct_rank("DebtToEquity", ascending=False)  # low debt good
    fund["growth"] = pct_rank("RevGrowth", ascending=True)    # high growth good
    fund["margin"] = pct_rank("ProfitMargin", ascending=True) # high margin good
    df["FundScore"] = fund.mean(axis=1, skipna=True)

    # --- Technical sub-scores ---
    tech = pd.DataFrame(index=df.index)
    # RSI: reward the "healthy" zone (40-65), penalize overbought (>70)
    tech["rsi"] = df["RSI"].apply(
        lambda x: 100 - abs(52 - x) * 2 if not np.isnan(x) else 50
    ).clip(0, 100)
    tech["ma50"] = df["AboveMA50"].astype(int) * 100
    tech["ma200"] = df["AboveMA200"].astype(int) * 100
    df["TechScore"] = tech.mean(axis=1, skipna=True)

    return df


# ----------------------------------------------------------------------
# Sidebar — user controls
# ----------------------------------------------------------------------
st.sidebar.header("Settings")

universe = get_universe()
sample_size = st.sidebar.slider(
    "How many stocks to screen",
    min_value=20, max_value=len(universe), value=60, step=20,
    help="Fewer = faster. Yahoo data is free but slow for large batches.",
)

fund_weight = st.sidebar.slider(
    "Fundamental weight", 0.0, 1.0, 0.5, 0.1,
    help="How much the final score leans on fundamentals vs technicals.",
)
tech_weight = 1.0 - fund_weight
st.sidebar.caption(f"Technical weight: {tech_weight:.1f}")

run = st.sidebar.button("▶ Run screen", type="primary", use_container_width=True)

# ----------------------------------------------------------------------
# Main — run the screen
# ----------------------------------------------------------------------
if run:
    tickers = universe[:sample_size]
    rows = []
    progress = st.progress(0, text="Fetching data…")

    for i, t in enumerate(tickers):
        data = fetch_stock(t)
        if data:
            rows.append(data)
        progress.progress((i + 1) / len(tickers), text=f"Fetched {t} ({i+1}/{len(tickers)})")

    progress.empty()

    if not rows:
        st.error("No data returned. Yahoo may be rate-limiting — wait a minute and try again.")
        st.stop()

    df = pd.DataFrame(rows)
    df = score_stocks(df)
    df["Score"] = (df["FundScore"] * fund_weight + df["TechScore"] * tech_weight).round(1)
    df = df.sort_values("Score", ascending=False).reset_index(drop=True)
    df.index = df.index + 1  # rank starting at 1

    st.success(f"Screened {len(df)} stocks · {datetime.now():%Y-%m-%d %H:%M}")

    # Top-line table
    show = df[[
        "Ticker", "Name", "Sector", "Price", "Score",
        "FundScore", "TechScore", "PE", "ROE", "RSI",
    ]].copy()
    show = show.rename(columns={"FundScore": "Fund", "TechScore": "Tech"})

    st.dataframe(
        show.style.format({
            "Price": "${:,.2f}", "Score": "{:.1f}", "Fund": "{:.0f}",
            "Tech": "{:.0f}", "PE": "{:.1f}", "ROE": "{:.1%}", "RSI": "{:.0f}",
        }).background_gradient(subset=["Score"], cmap="Greens"),
        use_container_width=True,
        height=600,
    )

    # Download
    st.download_button(
        "⬇ Download results (CSV)",
        df.to_csv(index=False).encode("utf-8"),
        file_name=f"screen_{datetime.now():%Y%m%d_%H%M}.csv",
        mime="text/csv",
    )

    with st.expander("How the score works"):
        st.markdown(
            """
**Fundamental score** ranks each stock against the others on six metrics:
P/E, P/B, ROE, debt-to-equity, revenue growth, and profit margin. Cheaper
valuation, higher profitability, lower debt, and faster growth all score higher.

**Technical score** rewards stocks trading above their 50- and 200-day moving
averages and sitting in a healthy RSI zone (penalizing overbought names above 70).

**Final score** blends the two using the weights you set in the sidebar. These
are reasonable defaults, not investment advice — tune the weights and metrics to
match your own strategy.
            """
        )
else:
    st.info("Set your options in the sidebar, then click **Run screen** to begin.")
    st.markdown(
        """
        **What this does**
        - Pulls live data for S&P 500 companies (no API key)
        - Scores each on fundamentals *and* technicals
        - Ranks them into a single sortable, downloadable table

        **First time?** Start with 20–40 stocks so it runs fast, then scale up.
        """
    )

st.divider()
st.caption(
    "Educational tool, not investment advice. Data may be delayed. "
    "Always do your own research."
)
