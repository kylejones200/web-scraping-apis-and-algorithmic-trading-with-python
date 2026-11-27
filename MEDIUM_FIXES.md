# Medium edit checklist

Replace the live post with [`article.md`](article.md) (or splice the sections below). Upload `figures/bollinger-rdsa.png` under Part 4.

## Must-change

1. **Ticker:** RDS-A → SHEL; link the companion CSV.
2. **Strategy code:** `df.loc[idx, "Position"] = ...`, `.ffill()`, `Position.shift(1)`.
3. **Language:** upper-band cross in the published rules **goes short (−1)**, not merely “sell.”
4. **Results table:** hold −5.0%; next-day article −29.5%; as-coded peek −76.8%; trend-filtered long-only **+22.1%**.
5. **Part 1 nits:** `META` not `FB`; `pd.json_normalize`; note FMP path churn.
6. **Exercise 1:** open on 2020-02-18 = **$50.02**.
7. **Companion link:** https://github.com/kylejones200/web-scraping-apis-and-algorithmic-trading-with-python

## Suggested close

Classical Bollinger long/short lost to holding Shell. Same-day peek made it look worse. Dropping the short and adding a 200-day trend gate flipped the sign on this sample — and ticker shopping still does not beat a fair buy-and-hold comparison on the big 2019–22 winners.
