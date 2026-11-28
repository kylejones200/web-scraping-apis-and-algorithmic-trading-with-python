"""Load the bundled SHEL (formerly RDS-A) daily price file."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from bb_trading.config import DATE_COL, DEFAULT_DATA_PATH, PRICE_COLUMNS


def load_prices(path: Path | str = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """Load daily prices indexed and sorted by date.

    Args:
        path: CSV with ``date, open, close, adjClose, volume`` columns.

    Returns:
        Price frame indexed by trading date.

    Raises:
        ValueError: If a required price column is missing.
    """
    df = pd.read_csv(path, parse_dates=[DATE_COL]).set_index(DATE_COL).sort_index()
    missing = set(PRICE_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    return df
