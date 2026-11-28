"""Download, cache, and load SHEL (formerly RDS-A) daily prices from Yahoo Finance.

The price file is not distributed with the repository. :func:`fetch_prices`
downloads it with yfinance using the same ticker, date range, and settings as
``shel_daily_2019_2022()`` in ``kylejones200/datasets/scripts/fetch.py`` and
caches it under ``data/``.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable
from pathlib import Path

import pandas as pd

from bb_trading.config import (
    ADJ_CLOSE_COL,
    CLOSE_COL,
    DATE_COL,
    DEFAULT_DATA_PATH,
    OPEN_COL,
    PRICE_COLUMNS,
    VOLUME_COL,
)

logger = logging.getLogger(__name__)

# Yahoo Finance request (same as the datasets repo fetcher).
SOURCE_TICKER = "SHEL"  # Shell plc; Yahoo serves the RDS-A history under this symbol
SOURCE_START = "2019-01-01"  # inclusive
SOURCE_END = "2022-02-01"  # exclusive, so the last trading day is 2022-01-31

# yfinance column names -> the column names used by the article.
YAHOO_COLUMNS = {
    "Open": OPEN_COL,
    "Close": CLOSE_COL,
    "Adj Close": ADJ_CLOSE_COL,
    "Volume": VOLUME_COL,
}

# Decimal places written to the cache (USD); matches the file the article used.
PRICE_DECIMALS = 4
ADJ_CLOSE_DECIMALS = 6

# SHA-256 of the price file the article's numbers were computed from
# (data/shel_2019_2022.csv at commit d6e9bb6 of this repository).
EXPECTED_SHA256 = "5108f02bfda60c5beb816197d1cc608d566c0b2ace8d046077bbd690e37f64d3"

Downloader = Callable[..., pd.DataFrame]


def download_from_yahoo(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Download daily OHLCV with unadjusted closes plus ``Adj Close`` from Yahoo Finance.

    Args:
        ticker: Yahoo Finance symbol.
        start: First date, inclusive (ISO).
        end: Last date, exclusive (ISO).

    Returns:
        yfinance frame indexed by date with single-level columns.
    """
    import yfinance as yf  # imported here so offline use of the package does not need it

    df = yf.download(ticker, start=start, end=end, auto_adjust=False, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def normalize_yahoo_prices(raw: pd.DataFrame) -> pd.DataFrame:
    """Convert a yfinance frame to the article's ``date, open, close, adjClose, volume`` layout.

    Args:
        raw: Output of :func:`download_from_yahoo`.

    Returns:
        Frame with a ``date`` column and rounded price columns.

    Raises:
        ValueError: If the download is empty or lacks a required column.
    """
    missing = set(YAHOO_COLUMNS) - set(raw.columns)
    if raw.empty or missing:
        raise ValueError(f"Yahoo download is empty or missing columns: {sorted(missing)}")
    out = raw[list(YAHOO_COLUMNS)].rename(columns=YAHOO_COLUMNS)
    out[[OPEN_COL, CLOSE_COL]] = out[[OPEN_COL, CLOSE_COL]].round(PRICE_DECIMALS)
    out[ADJ_CLOSE_COL] = out[ADJ_CLOSE_COL].round(ADJ_CLOSE_DECIMALS)
    out[VOLUME_COL] = out[VOLUME_COL].astype("int64")
    out.index = pd.DatetimeIndex(out.index).tz_localize(None).normalize()
    out.index.name = DATE_COL
    return out.reset_index()


def format_prices_for_csv(prices: pd.DataFrame) -> pd.DataFrame:
    """Render prices with fixed decimals so the cache file is byte-stable.

    Args:
        prices: Output of :func:`normalize_yahoo_prices`.

    Returns:
        Copy with price columns as fixed-precision strings and ISO dates.
    """
    out = prices.copy()
    out[DATE_COL] = out[DATE_COL].dt.strftime("%Y-%m-%d")
    for col in (OPEN_COL, CLOSE_COL):
        out[col] = out[col].map(f"{{:.{PRICE_DECIMALS}f}}".format)
    out[ADJ_CLOSE_COL] = out[ADJ_CLOSE_COL].map(f"{{:.{ADJ_CLOSE_DECIMALS}f}}".format)
    return out


def compute_sha256(path: Path | str) -> str:
    """Return the hex SHA-256 of a file.

    Args:
        path: File to hash.

    Returns:
        Hex digest.
    """
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def fetch_prices(
    path: Path | str = DEFAULT_DATA_PATH,
    downloader: Downloader | None = None,
    expected_sha256: str = EXPECTED_SHA256,
) -> tuple[Path, bool]:
    """Download the SHEL series, write it to ``path``, and compare its checksum.

    A checksum mismatch is logged as a warning, not raised: Yahoo revises
    adjusted closes when dividends are re-applied.

    Args:
        path: Cache file to write.
        downloader: Function ``(ticker, start, end) -> DataFrame``; defaults to
            :func:`download_from_yahoo`.
        expected_sha256: Checksum of the file the article used.

    Returns:
        The path written and whether its SHA-256 equals ``expected_sha256``.
    """
    path = Path(path)
    download = downloader or download_from_yahoo
    prices = normalize_yahoo_prices(download(SOURCE_TICKER, SOURCE_START, SOURCE_END))
    path.parent.mkdir(parents=True, exist_ok=True)
    format_prices_for_csv(prices).to_csv(path, index=False)
    matches = compute_sha256(path) == expected_sha256
    if not matches:
        logger.warning(
            "%s differs from the recorded version (SHA-256 %s); the source may have changed",
            path,
            expected_sha256,
        )
    return path, matches


def load_prices(
    path: Path | str = DEFAULT_DATA_PATH,
    downloader: Downloader | None = None,
) -> pd.DataFrame:
    """Load daily prices indexed and sorted by date, downloading them first if missing.

    Args:
        path: CSV with ``date, open, close, adjClose, volume`` columns.
        downloader: Used by :func:`fetch_prices` when ``path`` does not exist.

    Returns:
        Price frame indexed by trading date.

    Raises:
        ValueError: If a required price column is missing.
    """
    path = Path(path)
    if not path.exists():
        fetch_prices(path, downloader)
    df = pd.read_csv(path, parse_dates=[DATE_COL]).set_index(DATE_COL).sort_index()
    missing = set(PRICE_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    return df
