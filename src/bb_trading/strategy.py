"""Bollinger-band strategies for the corrected Medium companion.

Default (`trend_long`): long-only mean reversion with a 200-day trend gate,
cash when flat, next-day execution. That is the honest "fixed" rule set.

Also reproduces the published article rules (`article` / `article_peek`) so
readers can see the same-day look-ahead bug and the unfiltered long/short book.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA = REPO_ROOT / "data" / "shel_2019_2022.csv"

Mode = Literal["trend_long", "long_only", "article", "article_peek"]


def load_prices(path: Path | str = DEFAULT_DATA) -> pd.DataFrame:
    """Load daily adjusted close series (Yahoo SHEL history covering RDS-A)."""
    df = pd.read_csv(path, parse_dates=["date"]).set_index("date").sort_index()
    required = {"adjClose", "open", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    return df


def bollinger_bands(
    df: pd.DataFrame,
    target_col: str = "adjClose",
    *,
    window: int = 20,
    n_std: float = 2.0,
    trend_window: int = 200,
) -> pd.DataFrame:
    out = df.copy()
    roll = out[target_col].rolling(window)
    out["20 Day MA"] = roll.mean()
    std = roll.std()  # pandas default ddof=1
    out["20 Day MA_lower bound"] = out["20 Day MA"] - std * n_std
    out["20 Day MA_upper bound"] = out["20 Day MA"] + std * n_std
    out["200 Day MA"] = out[target_col].rolling(trend_window).mean()
    return out


def _cross_above(series: pd.Series, band: pd.Series, row: int) -> bool:
    if pd.isna(band.iloc[row]) or pd.isna(band.iloc[row - 1]):
        return False
    return bool(series.iloc[row] > band.iloc[row] and series.iloc[row - 1] < band.iloc[row - 1])


def _cross_below(series: pd.Series, band: pd.Series, row: int) -> bool:
    if pd.isna(band.iloc[row]) or pd.isna(band.iloc[row - 1]):
        return False
    return bool(series.iloc[row] < band.iloc[row] and series.iloc[row - 1] > band.iloc[row - 1])


def _assign_positions(df: pd.DataFrame, mode: Mode) -> tuple[pd.DataFrame, int, int]:
    out = df.copy()
    out["Position"] = np.nan
    buys = exits = 0
    close = out["adjClose"]
    upper = out["20 Day MA_upper bound"]
    lower = out["20 Day MA_lower bound"]
    trend = out["200 Day MA"]

    for row in range(1, len(out)):
        idx = out.index[row]
        if mode in ("article", "article_peek"):
            if _cross_above(close, upper, row):
                out.loc[idx, "Position"] = -1
                exits += 1
            if _cross_below(close, lower, row):
                out.loc[idx, "Position"] = 1
                buys += 1
        elif mode == "long_only":
            if _cross_below(close, lower, row):
                out.loc[idx, "Position"] = 1
                buys += 1
            if _cross_above(close, upper, row):
                out.loc[idx, "Position"] = 0
                exits += 1
        elif mode == "trend_long":
            if pd.isna(trend.iloc[row]):
                continue
            if _cross_below(close, lower, row) and close.iloc[row] > trend.iloc[row]:
                out.loc[idx, "Position"] = 1
                buys += 1
            if _cross_above(close, upper, row):
                out.loc[idx, "Position"] = 0
                exits += 1
            if close.iloc[row] < trend.iloc[row]:
                out.loc[idx, "Position"] = 0
        else:
            raise ValueError(f"Unknown mode: {mode}")

    out["Position"] = out["Position"].ffill()
    return out, buys, exits


def bb_strategy(df: pd.DataFrame, mode: Mode = "trend_long") -> pd.DataFrame:
    """Apply a Bollinger rule set and attach market / strategy log returns.

    Modes
    -----
    trend_long
        Default fix: buy lower-band cross only if price > 200-day MA; exit to
        cash (0) on upper-band cross or when price falls below the 200-day MA;
        next-day execution.
    long_only
        Buy lower cross, cash on upper cross; no trend filter; next-day.
    article
        Published long/short rules with next-day execution (tradeable).
    article_peek
        Published long/short rules with same-day peek (the look-ahead bug).
    """
    if "20 Day MA" not in df.columns or "200 Day MA" not in df.columns:
        df = bollinger_bands(df)
    out, _, _ = _assign_positions(df, mode)
    out["Market Return"] = np.log(out["adjClose"] / out["adjClose"].shift(1))
    peek = mode == "article_peek"
    pos = out["Position"] if peek else out["Position"].shift(1)
    out["Strategy Return"] = out["Market Return"] * pos
    out.attrs["mode"] = mode
    return out


def summarize_returns(df: pd.DataFrame) -> dict[str, float | int | str]:
    """Cumulative simple returns from first non-null position onward."""
    first = df["Position"].first_valid_index()
    if first is None:
        raise ValueError("No positions set")
    slice_ = df.loc[first:]
    buy_hold = float(
        np.exp(np.log(slice_["adjClose"].iloc[-1] / slice_["adjClose"].iloc[0])) - 1
    )
    strat = float(np.exp(slice_["Strategy Return"].fillna(0).sum()) - 1)
    mode = df.attrs.get("mode", "trend_long")
    _, buys, exits = _assign_positions(df, mode)  # type: ignore[arg-type]
    days_in = int((slice_["Position"].shift(1).fillna(0) != 0).sum())
    return {
        "mode": str(mode),
        "buy_hold_return": buy_hold,
        "strategy_return": strat,
        "buy_signals": buys,
        "exit_or_short_signals": exits,
        "days_in_market": days_in,
        "n_days": int(len(df)),
        "first_position": str(pd.Timestamp(first).date()),
    }
