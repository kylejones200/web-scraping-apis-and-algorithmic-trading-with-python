"""Band, signal, and backtest behaviour on synthetic prices; article numbers on fetched data."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bb_trading.config import (
    DEFAULT_DATA_PATH,
    LOWER_BAND_COL,
    MID_BAND_COL,
    TREND_MA_COL,
    UPPER_BAND_COL,
    BandConfig,
)
from bb_trading.data import load_prices
from bb_trading.strategy import (
    bb_strategy,
    bollinger_bands,
    find_cross_above,
    find_cross_below,
    summarize_returns,
)


@pytest.fixture(scope="module")
def prices(synthetic_csv) -> pd.DataFrame:
    return load_prices(synthetic_csv)


@pytest.fixture(scope="module")
def bands(prices) -> pd.DataFrame:
    return bollinger_bands(prices)


def summarize(bands: pd.DataFrame, mode: str) -> dict:
    return summarize_returns(bb_strategy(bands, mode=mode))


def test_bands_are_symmetric_and_warm_up(prices, bands):
    config = BandConfig()
    assert bands[MID_BAND_COL].isna().sum() == config.band_window_days - 1
    assert bands[TREND_MA_COL].isna().sum() == config.trend_window_days - 1
    width_up = bands[UPPER_BAND_COL] - bands[MID_BAND_COL]
    width_down = bands[MID_BAND_COL] - bands[LOWER_BAND_COL]
    np.testing.assert_allclose(width_up.dropna(), width_down.dropna())
    # Half-width equals k sample standard deviations of the last 20 closes.
    last = prices["adjClose"].iloc[-config.band_window_days :]
    assert width_up.iloc[-1] == pytest.approx(2.0 * last.std(ddof=1))


def test_crosses_need_the_previous_day_on_the_other_side():
    price = pd.Series([5.0, 3.0, 2.0, 6.0, 7.0])
    band = pd.Series([4.0, 4.0, 4.0, 4.0, 4.0])
    assert find_cross_below(price, band).tolist() == [False, True, False, False, False]
    assert find_cross_above(price, band).tolist() == [False, False, False, True, False]


def test_positions_by_mode(bands):
    article = bb_strategy(bands, "article")
    assert set(article["Position"].dropna().unique()) == {-1.0, 1.0}
    for mode in ("long_only", "trend_long"):
        assert set(bb_strategy(bands, mode)["Position"].dropna().unique()) <= {0.0, 1.0}
    assert bb_strategy(bands).attrs["mode"] == "trend_long"


def test_signal_counts_and_trend_gate(bands):
    article = summarize(bands, "article")
    trend = summarize(bands, "trend_long")
    assert article["buy_signals"] > 0
    assert article["exit_or_short_signals"] > 0
    assert 0 < trend["buy_signals"] < article["buy_signals"]
    trend_frame = bb_strategy(bands, "trend_long")
    gated = trend_frame[trend_frame["Buy Signal"]]
    assert (gated["adjClose"] > gated[TREND_MA_COL]).all()


def test_next_day_execution_lags_position_by_one_day(bands):
    out = bb_strategy(bands, "article")
    expected = out["Market Return"] * out["Position"].shift(1)
    pd.testing.assert_series_equal(out["Strategy Return"], expected, check_names=False)
    peek = bb_strategy(bands, "article_peek")
    same_day = peek["Market Return"] * peek["Position"]
    pd.testing.assert_series_equal(peek["Strategy Return"], same_day, check_names=False)


def test_summary_returns_match_their_definitions(bands):
    out = bb_strategy(bands, "article")
    summary = summarize_returns(out)
    first = out["Position"].first_valid_index()
    window = out.loc[first:]
    assert summary["buy_hold_return"] == pytest.approx(
        window["adjClose"].iloc[-1] / window["adjClose"].iloc[0] - 1
    )
    assert summary["strategy_return"] == pytest.approx(
        np.exp(window["Strategy Return"].fillna(0).sum()) - 1
    )


def test_unknown_mode_raises(bands):
    with pytest.raises(ValueError, match="Unknown mode"):
        bb_strategy(bands, mode="momentum")


def test_wider_bands_trade_less(prices, bands):
    wide = BandConfig(band_width_std=3.0)
    narrow_buys = summarize(bands, "article")["buy_signals"]
    wide_buys = summarize_returns(bb_strategy(prices, "article", wide), wide)["buy_signals"]
    assert wide_buys < narrow_buys


@pytest.mark.skipif(
    not DEFAULT_DATA_PATH.exists(), reason="run `bb-trading fetch` to download SHEL prices"
)
def test_article_numbers_on_fetched_prices():
    # Values from the article and its published figure.
    bands = bollinger_bands(load_prices(DEFAULT_DATA_PATH))
    article = summarize(bands, "article")
    assert len(bands) == 777
    assert (article["buy_signals"], article["exit_or_short_signals"]) == (23, 21)
    assert round(100 * article["buy_hold_return"], 1) == -5.0
    assert round(100 * article["strategy_return"], 1) == -29.5
    assert round(100 * summarize(bands, "article_peek")["strategy_return"], 1) == -76.8
    assert round(100 * summarize(bands, "long_only")["strategy_return"], 1) == -18.1
    assert round(100 * summarize(bands, "trend_long")["strategy_return"], 1) == 22.1
