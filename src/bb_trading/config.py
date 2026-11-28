"""Named settings and fixed facts for the Bollinger-band companion.

Run settings an analyst might change live in frozen dataclasses and can be
overridden from the CLI. Fixed facts (file layout, column labels, position
codes) are module constants. The defaults reproduce the article.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Repository layout: this file is src/bb_trading/config.py, so the root is two levels up.
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_PATH = REPO_ROOT / "data" / "shel_2019_2022.csv"
DEFAULT_FIGURE_PATH = REPO_ROOT / "figures" / "bollinger_backtest.png"
OUTPUT_LOG = REPO_ROOT / "output.log"  # copy of every reported line, rewritten each run

# Columns of the downloaded Yahoo Finance CSV (prices in USD, volume in shares).
DATE_COL = "date"
OPEN_COL = "open"
CLOSE_COL = "close"
ADJ_CLOSE_COL = "adjClose"
VOLUME_COL = "volume"
PRICE_COLUMNS = (OPEN_COL, CLOSE_COL, ADJ_CLOSE_COL, VOLUME_COL)

# Derived columns. Labels follow the article listing verbatim.
MID_BAND_COL = "20 Day MA"
LOWER_BAND_COL = "20 Day MA_lower bound"
UPPER_BAND_COL = "20 Day MA_upper bound"
TREND_MA_COL = "200 Day MA"
POSITION_COL = "Position"
MARKET_RETURN_COL = "Market Return"
STRATEGY_RETURN_COL = "Strategy Return"
BUY_SIGNAL_COL = "Buy Signal"
EXIT_SIGNAL_COL = "Exit Signal"

# Scale from a fraction to a percent.
PERCENT_PER_UNIT = 100

# Position codes (fraction of one share held): long, cash, short.
LONG = 1.0
FLAT = 0.0
SHORT = -1.0

# Rule sets from the article. "article_peek" is the published listing that
# multiplies by the same-day position; the others trade on the next day.
MODES = ("article_peek", "article", "long_only", "trend_long")
MODE_LABELS = {
    "article_peek": "article L/S (same-day position)",
    "article": "article L/S (next day)",
    "long_only": "long-only, exit upper",
    "trend_long": "trend-filtered long-only",
}

# Exercise 1 of the article asks for the open on this trading day.
EXERCISE_OPEN_DATE = "2020-02-18"

# Financial Modeling Prep v3 API used in Part 1 of the article.
FMP_BASE_URL = "https://financialmodelingprep.com/api/v3/"
FMP_API_KEY_ENV = "FMP_API_KEY"
BASKET_TICKERS = ("AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA")
SHARE_PRICE_COL = "Share Price ($)"


@dataclass(frozen=True)
class BandConfig:
    """Bollinger-band and backtest settings.

    Attributes:
        price_column: Column holding the traded price series (USD).
        band_window_days: Rolling window for the middle band and its
            standard deviation, in trading days.
        band_width_std: Band half-width in rolling sample standard deviations (k).
        trend_window_days: Rolling window of the trend-gate moving average,
            in trading days.
        execution_lag_days: Days between a signal and the return it earns;
            1 means the position set at today's close earns tomorrow's return.
    """

    price_column: str = ADJ_CLOSE_COL
    band_window_days: int = 20
    band_width_std: float = 2.0
    trend_window_days: int = 200
    execution_lag_days: int = 1


@dataclass(frozen=True)
class ApiConfig:
    """Settings for the Financial Modeling Prep quote client.

    Attributes:
        base_url: API root URL.
        timeout_seconds: HTTP request timeout, in seconds.
        tickers: Symbols fetched for the basket workbook.
    """

    base_url: str = FMP_BASE_URL
    timeout_seconds: float = 30.0
    tickers: tuple[str, ...] = BASKET_TICKERS
