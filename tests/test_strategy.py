"""Lock the published audit numbers and the corrected default."""

from __future__ import annotations

import pandas as pd

from bb_trading.strategy import bollinger_bands, bb_strategy, load_prices, summarize_returns


def test_data_window():
    df = load_prices()
    assert len(df) == 777
    assert df.index[0] == pd.Timestamp("2019-01-02")
    assert df.index[-1] == pd.Timestamp("2022-01-31")


def test_exercise_1_open():
    df = load_prices()
    assert float(df.loc["2020-02-18", "open"]) == 50.02


def test_article_rules_match_audit():
    bands = bollinger_bands(load_prices())
    tradeable = summarize_returns(bb_strategy(bands, mode="article"))
    peek = summarize_returns(bb_strategy(bands, mode="article_peek"))

    assert tradeable["buy_signals"] == 23
    assert tradeable["exit_or_short_signals"] == 21
    assert round(100 * float(tradeable["buy_hold_return"]), 1) == -5.0
    assert round(100 * float(tradeable["strategy_return"]), 1) == -29.5
    assert round(100 * float(peek["strategy_return"]), 1) == -76.8


def test_trend_long_beats_article_and_hold_on_this_sample():
    bands = bollinger_bands(load_prices())
    fixed = summarize_returns(bb_strategy(bands, mode="trend_long"))
    article = summarize_returns(bb_strategy(bands, mode="article"))

    assert fixed["buy_signals"] > 0
    assert round(100 * float(fixed["strategy_return"]), 1) == 22.1
    assert float(fixed["strategy_return"]) > float(fixed["buy_hold_return"])
    assert float(fixed["strategy_return"]) > float(article["strategy_return"])


def test_default_mode_is_trend_long():
    bands = bollinger_bands(load_prices())
    out = bb_strategy(bands)
    assert out.attrs["mode"] == "trend_long"
    assert set(out["Position"].dropna().unique()).issubset({0.0, 1.0})


def test_positions_written_under_modern_pandas():
    out = bb_strategy(bollinger_bands(load_prices()), mode="article")
    assert out["Position"].notna().sum() > 0
