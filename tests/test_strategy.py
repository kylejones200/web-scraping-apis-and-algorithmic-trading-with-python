"""Backtest numbers on the bundled file match the article."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bb_trading.config import LOWER_BAND_COL, MID_BAND_COL, TREND_MA_COL, UPPER_BAND_COL, BandConfig
from bb_trading.data import load_prices
from bb_trading.strategy import (
    bb_strategy,
    bollinger_bands,
    find_cross_above,
    find_cross_below,
    summarize_returns,
)


@pytest.fixture(scope="module")
def bands() -> pd.DataFrame:
    return bollinger_bands(load_prices())


def summarize(bands: pd.DataFrame, mode: str) -> dict:
    return summarize_returns(bb_strategy(bands, mode=mode))


def test_data_window():
    # Article Part 2: 777 trading days, 2019-01-02 through 2022-01-31.
    df = load_prices()
    assert len(df) == 777
    assert df.index[0] == pd.Timestamp("2019-01-02")
    assert df.index[-1] == pd.Timestamp("2022-01-31")


def test_bands_are_symmetric_and_warm_up(bands):
    config = BandConfig()
    assert bands[MID_BAND_COL].isna().sum() == config.band_window_days - 1
    assert bands[TREND_MA_COL].isna().sum() == config.trend_window_days - 1
    width_up = bands[UPPER_BAND_COL] - bands[MID_BAND_COL]
    width_down = bands[MID_BAND_COL] - bands[LOWER_BAND_COL]
    np.testing.assert_allclose(width_up.dropna(), width_down.dropna())
    # Half-width equals k sample standard deviations of the last 20 closes.
    last = load_prices()["adjClose"].iloc[-config.band_window_days :]
    assert width_up.iloc[-1] == pytest.approx(2.0 * last.std(ddof=1))


def test_crosses_need_the_previous_day_on_the_other_side():
    price = pd.Series([5.0, 3.0, 2.0, 6.0, 7.0])
    band = pd.Series([4.0, 4.0, 4.0, 4.0, 4.0])
    assert find_cross_below(price, band).tolist() == [False, True, False, False, False]
    assert find_cross_above(price, band).tolist() == [False, False, False, True, False]


def test_article_long_short_numbers(bands):
    # Published rules: 23 lower-band buys, 21 upper-band shorts, from 2019-02-01.
    next_day = summarize(bands, "article")
    assert next_day["buy_signals"] == 23
    assert next_day["exit_or_short_signals"] == 21
    assert next_day["first_position"] == "2019-02-01"
    assert round(100 * next_day["buy_hold_return"], 1) == -5.0
    assert round(100 * next_day["strategy_return"], 1) == -29.5
    assert round(100 * summarize(bands, "article_peek")["strategy_return"], 1) == -76.8


def test_long_only_without_trend_gate_loses(bands):
    # Article: "Long-only without the trend gate was still a loss (-18.1%)."
    assert round(100 * summarize(bands, "long_only")["strategy_return"], 1) == -18.1


def test_trend_long_returns_article_number(bands):
    # Article: the trend-filtered long-only rule set returned +22.1%; hold about flat.
    fixed = summarize(bands, "trend_long")
    assert fixed["buy_signals"] == 4
    assert round(100 * fixed["strategy_return"], 1) == 22.1
    assert abs(fixed["buy_hold_return"]) < 0.02
    assert fixed["strategy_return"] > summarize(bands, "article")["strategy_return"]


def test_trend_long_never_shorts_and_is_default(bands):
    out = bb_strategy(bands)
    assert out.attrs["mode"] == "trend_long"
    assert set(out["Position"].dropna().unique()) <= {0.0, 1.0}


def test_unknown_mode_raises(bands):
    with pytest.raises(ValueError, match="Unknown mode"):
        bb_strategy(bands, mode="momentum")


def test_wider_bands_trade_less(bands):
    wide = BandConfig(band_width_std=3.0)
    narrow_buys = summarize(bands, "article")["buy_signals"]
    wide_buys = summarize_returns(bb_strategy(load_prices(), "article", wide), wide)["buy_signals"]
    assert wide_buys < narrow_buys
