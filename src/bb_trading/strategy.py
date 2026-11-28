"""Bollinger bands, band-cross signals, positions, and backtest returns."""

from __future__ import annotations

from typing import Literal

import numpy as np
import pandas as pd

from bb_trading.config import (
    BUY_SIGNAL_COL,
    EXIT_SIGNAL_COL,
    FLAT,
    LONG,
    LOWER_BAND_COL,
    MARKET_RETURN_COL,
    MID_BAND_COL,
    POSITION_COL,
    SHORT,
    STRATEGY_RETURN_COL,
    TREND_MA_COL,
    UPPER_BAND_COL,
    BandConfig,
)

Mode = Literal["article_peek", "article", "long_only", "trend_long"]

DEFAULT_CONFIG = BandConfig()


def bollinger_bands(df: pd.DataFrame, config: BandConfig = DEFAULT_CONFIG) -> pd.DataFrame:
    """Add the middle band, lower/upper bands, and the trend moving average.

    Args:
        df: Daily prices indexed by date.
        config: Band settings; ``config.price_column`` is the series banded.

    Returns:
        A copy of ``df`` with the article's band and 200-day MA columns.
    """
    out = df.copy()
    price = out[config.price_column]
    roll = price.rolling(config.band_window_days)
    std = roll.std()  # sample standard deviation (ddof=1), as in the article
    out[MID_BAND_COL] = roll.mean()
    out[LOWER_BAND_COL] = out[MID_BAND_COL] - std * config.band_width_std
    out[UPPER_BAND_COL] = out[MID_BAND_COL] + std * config.band_width_std
    out[TREND_MA_COL] = price.rolling(config.trend_window_days).mean()
    return out


def find_cross_below(price: pd.Series, band: pd.Series) -> pd.Series:
    """Flag days where price closes below the band after closing above it the day before.

    Args:
        price: Daily price series.
        band: Band series on the same index.

    Returns:
        Boolean series; False wherever either day's band is missing.
    """
    return (price < band) & (price.shift(1) > band.shift(1))


def find_cross_above(price: pd.Series, band: pd.Series) -> pd.Series:
    """Flag days where price closes above the band after closing below it the day before.

    Args:
        price: Daily price series.
        band: Band series on the same index.

    Returns:
        Boolean series; False wherever either day's band is missing.
    """
    return (price > band) & (price.shift(1) < band.shift(1))


def assign_positions(
    bands: pd.DataFrame, mode: Mode, config: BandConfig = DEFAULT_CONFIG
) -> pd.DataFrame:
    """Turn band crosses into buy/exit signals and a forward-filled position.

    Rules (later rules override earlier ones on the same day):

    * ``article`` / ``article_peek``: upper cross goes short, lower cross goes long.
    * ``long_only``: lower cross goes long, upper cross goes to cash.
    * ``trend_long``: lower cross goes long only above the trend MA; upper
      cross goes to cash; any close below the trend MA forces cash; no
      signals before the trend MA exists.

    Args:
        bands: Output of :func:`bollinger_bands`.
        mode: Rule set name.
        config: Band settings; ``config.price_column`` is the traded price.

    Returns:
        A copy of ``bands`` with buy/exit signal flags and the position column.

    Raises:
        ValueError: If ``mode`` is not a known rule set.
    """
    out = bands.copy()
    price = out[config.price_column]
    lower_cross = find_cross_below(price, out[LOWER_BAND_COL])
    upper_cross = find_cross_above(price, out[UPPER_BAND_COL])
    position = pd.Series(np.nan, index=out.index)

    if mode in ("article", "article_peek"):
        buys, exits = lower_cross, upper_cross
        position[exits] = SHORT
        position[buys] = LONG
    elif mode == "long_only":
        buys, exits = lower_cross, upper_cross
        position[buys] = LONG
        position[exits] = FLAT
    elif mode == "trend_long":
        trend = out[TREND_MA_COL]
        has_trend = trend.notna()
        buys = lower_cross & (price > trend) & has_trend
        exits = upper_cross & has_trend
        position[buys] = LONG
        position[exits] = FLAT
        position[price < trend] = FLAT
    else:
        raise ValueError(f"Unknown mode: {mode!r}")

    out[BUY_SIGNAL_COL] = buys
    out[EXIT_SIGNAL_COL] = exits
    out[POSITION_COL] = position.ffill()
    return out


def bb_strategy(
    df: pd.DataFrame, mode: Mode = "trend_long", config: BandConfig = DEFAULT_CONFIG
) -> pd.DataFrame:
    """Apply a Bollinger rule set and attach market and strategy log returns.

    Args:
        df: Daily prices, with or without band columns already added.
        mode: Rule set name; ``article_peek`` multiplies each day's return by
            the position set at that same close, the others lag it by
            ``config.execution_lag_days``.
        config: Band and execution settings.

    Returns:
        Frame with positions, ``Market Return`` and ``Strategy Return``;
        ``attrs["mode"]`` records the rule set.
    """
    bands = df if MID_BAND_COL in df.columns else bollinger_bands(df, config)
    out = assign_positions(bands, mode, config)
    price = out[config.price_column]
    out[MARKET_RETURN_COL] = np.log(price / price.shift(1))
    lag_days = 0 if mode == "article_peek" else config.execution_lag_days
    out[STRATEGY_RETURN_COL] = out[MARKET_RETURN_COL] * out[POSITION_COL].shift(lag_days)
    out.attrs["mode"] = mode
    return out


def summarize_returns(
    backtest: pd.DataFrame, config: BandConfig = DEFAULT_CONFIG
) -> dict[str, float | int | str]:
    """Summarize a backtest from its first position onward.

    Args:
        backtest: Output of :func:`bb_strategy`.
        config: Settings; ``config.price_column`` is used for buy and hold.

    Returns:
        Simple cumulative strategy and buy-and-hold returns (fractions), signal
        counts, days with a non-zero position, and the first position date.

    Raises:
        ValueError: If the rule set never took a position.
    """
    first = backtest[POSITION_COL].first_valid_index()
    if first is None:
        raise ValueError("No positions set")
    window = backtest.loc[first:]
    price = window[config.price_column]
    held = window[POSITION_COL].shift(config.execution_lag_days).fillna(FLAT)
    return {
        "mode": str(backtest.attrs.get("mode", "")),
        "buy_hold_return": float(price.iloc[-1] / price.iloc[0] - 1),
        "strategy_return": float(np.exp(window[STRATEGY_RETURN_COL].fillna(0).sum()) - 1),
        "buy_signals": int(backtest[BUY_SIGNAL_COL].sum()),
        "exit_or_short_signals": int(backtest[EXIT_SIGNAL_COL].sum()),
        "days_in_market": int((held != FLAT).sum()),
        "n_days": len(backtest),
        "first_position": str(pd.Timestamp(first).date()),
    }
