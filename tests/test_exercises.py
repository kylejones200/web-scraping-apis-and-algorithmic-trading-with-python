"""Exercise answers on the bundled file."""

from __future__ import annotations

import pandas as pd

from bb_trading.data import load_prices
from bb_trading.exercises import (
    compute_monthly_mean,
    find_highest_volume_day,
    find_largest_one_day_gain,
    get_open_on,
    normalize_to_first,
)


def test_exercise_1_open():
    # Article: "the open on 2020-02-18 is $50.02".
    assert get_open_on(load_prices(), "2020-02-18") == 50.02


def test_highest_volume_day_is_the_max():
    df = load_prices()
    day = find_highest_volume_day(df)
    assert df.loc[day, "volume"] == df["volume"].max()


def test_largest_gain_on_synthetic_series():
    idx = pd.date_range("2024-01-01", periods=4, freq="D")
    df = pd.DataFrame({"close": [10.0, 12.0, 13.0, 30.0]}, index=idx)
    gain = find_largest_one_day_gain(df)
    assert gain["dollar_gain"] == 17.0
    assert gain["dollar_date"] == idx[3]
    assert round(gain["percent_gain"], 6) == round(1700 / 13, 6)


def test_monthly_series_normalized_to_january_2019():
    monthly = compute_monthly_mean(load_prices())
    assert monthly.index[0] == pd.Timestamp("2019-01-01")
    assert len(monthly) == 37  # Jan 2019 .. Jan 2022
    assert normalize_to_first(monthly).iloc[0] == 1.0
