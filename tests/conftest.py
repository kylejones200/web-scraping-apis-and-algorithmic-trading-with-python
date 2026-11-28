"""Shared fixtures: a seeded synthetic price file in the article's CSV layout.

Real SHEL prices are downloaded by ``bb-trading fetch`` and are not used by the
tests, which stay offline.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SEED = 7
N_DAYS = 777  # same length as the article's series
START = "2019-01-02"
START_PRICE_USD = 45.0
DAILY_VOL = 0.02  # standard deviation of daily log returns
DRIFT_PER_DAY = 0.0002


def make_synthetic_prices(seed: int = SEED, n_days: int = N_DAYS) -> pd.DataFrame:
    """Build a geometric random walk with open/close/adjClose/volume columns."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(START, periods=n_days)
    log_returns = rng.normal(DRIFT_PER_DAY, DAILY_VOL, n_days)
    close = START_PRICE_USD * np.exp(np.cumsum(log_returns))
    open_ = close * np.exp(rng.normal(0, DAILY_VOL / 4, n_days))
    return pd.DataFrame(
        {
            "date": dates,
            "open": open_.round(4),
            "close": close.round(4),
            "adjClose": (close * 0.8).round(6),
            "volume": rng.integers(1_000_000, 8_000_000, n_days),
        }
    )


@pytest.fixture(scope="session")
def synthetic_csv(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("data") / "synthetic_prices.csv"
    make_synthetic_prices().to_csv(path, index=False)
    return path
