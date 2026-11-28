"""Answers to the article's exercises on the bundled price file."""

from __future__ import annotations

import pandas as pd

from bb_trading.config import ADJ_CLOSE_COL, CLOSE_COL, OPEN_COL, PERCENT_PER_UNIT, VOLUME_COL

MONTH_START_FREQ = "MS"  # pandas offset alias: calendar month, labelled by its first day


def get_open_on(df: pd.DataFrame, day: str) -> float:
    """Return the opening price on one trading day (Exercise 1).

    Args:
        df: Daily prices indexed by date.
        day: ISO date, e.g. ``"2020-02-18"``.

    Returns:
        Opening price in USD.
    """
    return float(df.loc[day, OPEN_COL])


def find_highest_volume_day(df: pd.DataFrame) -> pd.Timestamp:
    """Return the trading day with the highest share volume (Exercise 2).

    Args:
        df: Daily prices indexed by date.

    Returns:
        Date of maximum volume.
    """
    return pd.Timestamp(df[VOLUME_COL].idxmax())


def find_largest_one_day_gain(
    df: pd.DataFrame, price_column: str = CLOSE_COL
) -> dict[str, float | pd.Timestamp]:
    """Return the largest close-to-close gain in dollars and in percent (Exercise 3).

    Args:
        df: Daily prices indexed by date.
        price_column: Price series compared day over day (USD).

    Returns:
        Dates and sizes of the largest dollar gain and the largest percent gain.
    """
    price = df[price_column]
    dollars = price.diff()
    percent = price.pct_change() * PERCENT_PER_UNIT
    return {
        "dollar_date": pd.Timestamp(dollars.idxmax()),
        "dollar_gain": float(dollars.max()),
        "percent_date": pd.Timestamp(percent.idxmax()),
        "percent_gain": float(percent.max()),
    }


def compute_monthly_mean(df: pd.DataFrame, price_column: str = ADJ_CLOSE_COL) -> pd.Series:
    """Average the price series by calendar month (Exercise 5).

    Args:
        df: Daily prices indexed by date.
        price_column: Price series to average (USD).

    Returns:
        Monthly mean price indexed by month start.
    """
    return df[price_column].resample(MONTH_START_FREQ).mean()


def normalize_to_first(series: pd.Series) -> pd.Series:
    """Rescale a series so its first value equals 1 (Exercise 6).

    Args:
        series: Any numeric series.

    Returns:
        ``series`` divided by its first value.
    """
    return series / series.iloc[0]
