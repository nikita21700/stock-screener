# Stock Screener — Setup Guide

A free, auto-updating stock screener that ranks S&P 500 companies on a combined
fundamental + technical score. No API key, no cost.

You have two files:
- `app.py` — the screener itself
- `requirements.txt` — the list of libraries it needs

Pick **one** of the two paths below.

---

## Path A — Run it free in the cloud (recommended, no install)

This puts your screener on the web with nothing installed on your computer.

1. **Make a free GitHub account** at https://github.com (skip if you have one).
2. **Create a new repository**: click the **+** (top right) → **New repository**.
   Name it `stock-screener`, set it to **Public**, click **Create repository**.
3. **Upload the two files**: on the new repo page, click **uploading an existing
   file**, drag in `app.py` and `requirements.txt`, then **Commit changes**.
4. **Go to Streamlit Community Cloud**: https://share.streamlit.io → **Sign in
   with GitHub** → **Create app** → **Deploy a public app from GitHub**.
5. Pick your `stock-screener` repo, set the main file to `app.py`, click **Deploy**.

Wait ~2 minutes. You'll get a public URL like `your-app.streamlit.app` that you
can open anywhere. It re-fetches fresh data every time someone opens it, so it
"auto-updates" with no work on your end.

---

## Path B — Run it on your own computer

1. **Install Python 3** from https://www.python.org/downloads (check the box
   "Add Python to PATH" during install on Windows).
2. **Open a terminal** (Terminal on Mac, Command Prompt on Windows) in the folder
   where you saved the two files.
3. **Install the libraries** — paste this and press Enter:
   ```
   pip install -r requirements.txt
   ```
4. **Run the app**:
   ```
   streamlit run app.py
   ```
   Your browser opens automatically at `http://localhost:8501`.

---

## How to use it

1. In the **sidebar**, set how many stocks to screen (start with 20–40 — it's
   faster while you learn).
2. Slide **Fundamental weight** to decide how much fundamentals vs. technicals
   matter to your final score.
3. Click **▶ Run screen**.
4. Sort the table by any column, and **download the results as CSV**.

---

## What the score means

- **Fundamental score** ranks each stock against the rest on P/E, P/B, ROE,
  debt-to-equity, revenue growth, and profit margin. Cheaper, more profitable,
  lower-debt, faster-growing companies score higher.
- **Technical score** rewards stocks above their 50- and 200-day moving averages
  and in a healthy RSI range (overbought names above 70 are penalized).
- **Final score** blends the two using your sidebar weights.

---

## Common questions

**"No data returned" error?** Yahoo briefly rate-limited you. Wait a minute,
lower the stock count, and run again.

**Want the whole market, not just the S&P 500?** Yahoo's free data is too slow
and rate-limited for thousands of tickers. To go bigger, switch to a paid data
API (Financial Modeling Prep, Polygon.io, or Tiingo) — the scoring code stays
the same; only the data-fetching part changes.

**Want to change the metrics or weights permanently?** Open `app.py` and edit
the `score_stocks` function — it's commented so you can see what each line does.

---

*Educational tool, not investment advice. Data may be delayed. Do your own research.*
