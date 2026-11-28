"""The package reproduces the article's code listings exactly."""

from __future__ import annotations

import numpy as np
import pandas as pd

from bb_trading.data import load_prices
from bb_trading.strategy import bb_strategy
from bb_trading.strategy import bollinger_bands as package_bollinger_bands


# --- Verbatim from article.md, Part 3 and "A small fix that changes the sign" ---
def bollinger_bands(df, target_col="adjClose", window=20, n_std=2.0):
    out = df.copy()
    roll = out[target_col].rolling(window)
    out["20 Day MA"] = roll.mean()
    std = roll.std()
    out["20 Day MA_lower bound"] = out["20 Day MA"] - std * n_std
    out["20 Day MA_upper bound"] = out["20 Day MA"] + std * n_std
    out["200 Day MA"] = out[target_col].rolling(200).mean()
    return out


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


# --- end of article listings ---


def test_bands_match_article_listing():
    prices = load_prices()
    expected = bollinger_bands(prices)
    pd.testing.assert_frame_equal(package_bollinger_bands(prices), expected)


def test_trend_long_matches_article_listing():
    prices = load_prices()
    expected = bb_trend_long(bollinger_bands(prices))
    actual = bb_strategy(bollinger_bands(prices), mode="trend_long")
    np.testing.assert_array_equal(
        actual["Position"].to_numpy(dtype=float), expected["Position"].to_numpy(dtype=float)
    )
    np.testing.assert_allclose(
        actual["Strategy Return"].to_numpy(dtype=float),
        expected["Strategy Return"].to_numpy(dtype=float),
    )
    total = np.exp(expected["Strategy Return"].astype(float).fillna(0).sum()) - 1
    assert round(100 * total, 1) == 22.1  # article: "+22.1%"
