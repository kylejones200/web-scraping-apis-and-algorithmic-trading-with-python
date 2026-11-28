"""Price download, normalisation, caching, and checksum, with Yahoo Finance mocked."""

from __future__ import annotations

import logging

import pandas as pd
import pytest

from bb_trading.data import (
    SOURCE_END,
    SOURCE_START,
    SOURCE_TICKER,
    compute_sha256,
    fetch_prices,
    load_prices,
    normalize_yahoo_prices,
)


def fake_yahoo(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Two rows in yfinance's layout (values from the 2019-01-02/03 SHEL download)."""
    fake_yahoo.calls.append((ticker, start, end))
    idx = pd.DatetimeIndex(["2019-01-02", "2019-01-03"], name="Date")
    return pd.DataFrame(
        {
            "Adj Close": [42.551991, 42.458767],
            "Close": [59.34, 59.209999],
            "High": [59.625, 59.564999],
            "Low": [57.720001, 58.810001],
            "Open": [57.869999, 59.400002],
            "Volume": [3918326, 3523203],
        },
        index=idx,
    )


fake_yahoo.calls = []


def test_normalize_maps_columns_and_rounds():
    out = normalize_yahoo_prices(fake_yahoo("SHEL", "a", "b"))
    assert list(out.columns) == ["date", "open", "close", "adjClose", "volume"]
    assert out["open"].tolist() == [57.87, 59.4]
    assert out["adjClose"].iloc[0] == 42.551991


def test_normalize_rejects_empty_download():
    with pytest.raises(ValueError, match="empty or missing"):
        normalize_yahoo_prices(pd.DataFrame())


def test_fetch_writes_cache_and_requests_article_range(tmp_path):
    fake_yahoo.calls.clear()
    path, _ = fetch_prices(tmp_path / "prices.csv", downloader=fake_yahoo)
    assert fake_yahoo.calls == [(SOURCE_TICKER, SOURCE_START, SOURCE_END)]
    assert path.read_text().splitlines()[:2] == [
        "date,open,close,adjClose,volume",
        "2019-01-02,57.8700,59.3400,42.551991,3918326",
    ]


def test_fetch_checksum_match_and_mismatch_warning(tmp_path, caplog):
    path, matches = fetch_prices(tmp_path / "a.csv", downloader=fake_yahoo, expected_sha256="0")
    assert not matches
    assert "differs from the recorded version" in caplog.text
    digest = compute_sha256(path)
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        _, matches = fetch_prices(path, downloader=fake_yahoo, expected_sha256=digest)
    assert matches
    assert caplog.text == ""


def test_load_prices_fetches_only_when_missing(tmp_path):
    fake_yahoo.calls.clear()
    path = tmp_path / "prices.csv"
    first = load_prices(path, downloader=fake_yahoo)
    second = load_prices(path, downloader=fake_yahoo)
    assert len(fake_yahoo.calls) == 1
    pd.testing.assert_frame_equal(first, second)
    assert first.index[0] == pd.Timestamp("2019-01-02")
