# Web Scraping, APIs, and Algorithmic Trading with Python

Corrected companion for
[the Medium article](https://medium.com/@kyle-t-jones/web-scraping-apis-and-algorithmic-trading-with-python-e3dd00b350ba).

Paste-ready rewrite: [`article.md`](article.md). Medium edit notes: [`MEDIUM_FIXES.md`](MEDIUM_FIXES.md).

## What was wrong

| Issue | Fix |
| --- | --- |
| Same-day peek in PnL | `Position.shift(1)` |
| “Sell” set position to −1 (short) | Document as short; default fix uses cash (0) |
| `iloc[row] =` / `fillna(method="ffill")` break on pandas 3 | `df.loc[...] =` and `.ffill()` |
| `RDS-A` delisted on Yahoo | Use **SHEL** or `data/shel_2019_2022.csv` |
| Stale imports / tickers | `pd.json_normalize`; `META` not `FB` |

## Results on the bundled series

777 Yahoo days (SHEL carrying RDS-A history), 2019-01-02 → 2022-01-31, no costs:

| Rule | Return |
| --- | ---: |
| Buy and hold (from first article signal) | −5.0% |
| Article long/short, next-day | −29.5% |
| Article long/short, as coded (peek) | −76.8% |
| Long-only, exit at upper band | −18.1% |
| **Trend-filtered long-only (default)** | **+22.1%** |

## Run

```bash
pip install -e ".[dev]"
bb-trading
pytest
```

Modes: `trend_long` (default), `long_only`, `article`, `article_peek`.

## Data and figure

- `data/shel_2019_2022.csv` — adjusted closes used in the article audit
- `figures/bollinger-rdsa.png` — price, bands, signals, and cumulative returns

## Disclaimer

Educational / demo code only. Not financial advice. No transaction costs, borrow fees, or slippage in these numbers. Verify independently before any live use.

## License

MIT — see [LICENSE](LICENSE).
