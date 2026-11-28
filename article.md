# Web Scraping, APIs, and Algorithmic Trading with Python

**Pull the data. Run the bands. Then measure what a trader could actually have earned.**

*Corrected draft for the May 2026 Medium post. Companion: https://github.com/kylejones200/web-scraping-apis-and-algorithmic-trading-with-python*

---

Where does our data come from? For analysts and data scientists, the answer is often: *from the web.*

Sometimes we scrape it. Other times we use **APIs** that return structured JSON. APIs are cleaner, more reliable, and they keep you from maintaining a private copy of someone else’s database.

In this article you will:

1. Pull quotes and fundamentals from an API (with notes on endpoints that have moved).
2. Build a daily price series for Shell — historically **RDS-A**, now served as **SHEL**.
3. Compute Bollinger Bands and generate trading signals.
4. Backtest honestly: next-day fills, no look-ahead, cash vs short called out by name.
5. Compare the published long/short rules to a small fix that changes the result on this sample.

## Part 1: Getting Stock Data with an API

Financial Modeling Prep is a common teaching API for quotes, statements, and profiles. A minimal client still looks like this:

```python
import requests
import pandas as pd
import numpy as np

base = "https://financialmodelingprep.com/api/v3/"
key = "your_api_key_here"

def get_quote(stock: str) -> float:
    payload = requests.get(f"{base}quote/{stock}?apikey={key}", timeout=30).json()
    return float(payload[0]["price"])
```

Older tutorials (including the first version of this post) called paths such as `financials/balance-sheet-statement/...` and `company/profile/...`. Those shapes have moved as FMP versioned its API. If a call 404s, check the current docs and prefer the stable quote + statement routes they publish now.

For a basket, map over tickers and write an Excel workbook. Use **META**, not the retired **FB** symbol:

```python
tickers = ("AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA")
prices = {t: get_quote(t) for t in tickers}
pd.DataFrame.from_dict(prices, orient="index", columns=["Share Price ($)"]).to_excel("example.xlsx")
```

## Part 2: A Time Series You Can Still Fetch

Royal Dutch Shell’s A share traded as **RDS-A**. In January 2022 Shell unified the A and B lines into **SHEL**. Yahoo Finance now returns “No data found, symbol may be delisted” for `RDS-A`. Use `SHEL`, or the CSV bundled in the companion (`data/shel_2019_2022.csv` — 777 trading days, 2019-01-02 through 2022-01-31).

```python
import pandas as pd

# Live (SHEL carries the old RDS-A history on Yahoo):
# df = pd.read_csv(...) after your preferred downloader

df = pd.read_csv("data/shel_2019_2022.csv", parse_dates=["date"]).set_index("date").sort_index()
df["adjClose"].plot(title="SHEL / RDS-A Adjusted Close")
```

If you normalize nested JSON from an API, use `pd.json_normalize(...)`. The old `from pandas.io.json import json_normalize` import was removed in pandas 2.

**Exercise 1 answer (this file):** the open on 2020-02-18 is **$50.02**.

## Part 3: Bollinger Bands

Bollinger Bands plot a moving average with upper and lower rails at ± *k* rolling standard deviations. A common textbook recipe is a 20-day mean and *k* = 2:

```python
def bollinger_bands(df, target_col="adjClose", window=20, n_std=2.0):
    out = df.copy()
    roll = out[target_col].rolling(window)
    out["20 Day MA"] = roll.mean()
    std = roll.std()
    out["20 Day MA_lower bound"] = out["20 Day MA"] - std * n_std
    out["20 Day MA_upper bound"] = out["20 Day MA"] + std * n_std
    out["200 Day MA"] = out[target_col].rolling(200).mean()
    return out
```

Crossing **below** the lower band is the classic mean-reversion *buy* cue. Crossing **above** the upper band is often taught as a *sell* cue. What “sell” means in code — flat, or short — changes the economics completely.

## Part 4: Backtesting Without Fooling Yourself

Three mistakes showed up in the original listing.

1. **Same-day peek.** `Strategy Return = Market Return × Position` used the position set at *that* close, so each trade booked the move that triggered it. Fix: multiply by `Position.shift(1)` (trade the next day).
2. **“Sell” was a short.** The code set position to **−1**, not **0**. Prose that says “sell” while the book goes short is misleading — especially through the 2020 oil crash.
3. **Silent no-op under pandas 3.** `df["Position"].iloc[row] = -1` no longer writes into the frame, and `fillna(method="ffill")` raises. Use `df.loc[idx, "Position"] = ...` and `.ffill()`.

### What the published rules actually returned

On this SHEL/RDS-A series, with 23 lower-band buys and 21 upper-band shorts, from the first signal (2019-02-01) through 2022-01-31, **no transaction costs**:

| Rule | Return |
| --- | ---: |
| Buy and hold | −5.0% |
| Article long/short, next-day trade | −29.5% |
| Article long/short, as coded (same-day peek) | −76.8% |

Holding beat the strategy. The look-ahead bug made the strategy look *worse*, not better, because buying after a break below the band booked that down-day as a loss.

### A small fix that changes the sign on this sample

Keep the bands. Change the book:

- **Long only** — buy the lower-band cross; exit to **cash (0)** on the upper-band cross.
- **Trend gate** — take a buy only when price is above the **200-day** moving average; force cash when price falls back below it.
- **Next-day execution** — always `shift(1)`.

```python
def bb_trend_long(df):
    df = df.copy()
    df["Position"] = None
    for row in range(1, len(df)):
        idx = df.index[row]
        px, lo, up, m200 = (
            df["adjClose"],
            df["20 Day MA_lower bound"],
            df["20 Day MA_upper bound"],
            df["200 Day MA"],
        )
        if pd.isna(m200.iloc[row]):
            continue
        if (
            px.iloc[row] < lo.iloc[row]
            and px.iloc[row - 1] > lo.iloc[row - 1]
            and px.iloc[row] > m200.iloc[row]
        ):
            df.loc[idx, "Position"] = 1
        if px.iloc[row] > up.iloc[row] and px.iloc[row - 1] < up.iloc[row - 1]:
            df.loc[idx, "Position"] = 0
        if px.iloc[row] < m200.iloc[row]:
            df.loc[idx, "Position"] = 0
    df["Position"] = df["Position"].ffill()
    df["Market Return"] = np.log(df["adjClose"] / df["adjClose"].shift(1))
    df["Strategy Return"] = df["Market Return"] * df["Position"].shift(1)
    return df
```

On the same file that rule set returned **+22.1%**, while buy-and-hold over its shorter in-sample window was about flat to slightly negative. Long-only *without* the trend gate was still a loss (−18.1%). Dropping the short and refusing to buy in a downtrend was the difference on Shell.

### Does picking another stock “fix” it?

No. Across AAPL, MSFT, AMZN, SPY, KO, and others over the same dates, the article long/short book sometimes prints a positive number — and still **usually loses to buy-and-hold** on names that trended up. Mean-reversion shorts get run over in melt-ups; mean-reversion buys get run over in crashes. Ticker shopping can change the headline. It does not make the original rules a robust edge.

## Exercises

1. What was the open of this series on 2020-02-18? (**$50.02** in the companion CSV.)
2. What day had the highest volume?
3. What was the largest one-day gain in dollars and in percent?
4. Plot adjusted close.
5. Plot average monthly adjusted close since January 2019.
6. Normalize that monthly series so January 2019 equals 1.
7. Re-run `article`, `article_peek`, and `trend_long` with `bb-trading` and confirm the table above.

## The Takeaway

APIs get you the series. Bollinger Bands get you a story about volatility. Neither gets you a pass on execution realism. If the code peeks at the same close, if “sell” secretly means short, and if the ticker in the tutorial no longer resolves, readers cannot reproduce your claim — and the claim was wrong on the numbers anyway.

Fix the plumbing first. Then change one rule at a time. On Shell, a trend-filtered long-only band strategy beat both the published long/short book and holding. That is a useful teaching result. It is not a promise that the same gates will beat the market on the next name you try.

---

**Code, CSV, and figure:** https://github.com/kylejones200/web-scraping-apis-and-algorithmic-trading-with-python
