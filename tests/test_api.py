"""Quote client, with the HTTP layer mocked (no network)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pandas as pd

from bb_trading.api import fetch_quotes, get_quote, write_quotes_to_excel
from bb_trading.config import ApiConfig


def test_get_quote_parses_price_and_sends_key():
    response = MagicMock()
    response.json.return_value = [{"symbol": "META", "price": "512.5"}]
    with patch("bb_trading.api.requests.get", return_value=response) as get:
        price = get_quote("META", api_key="demo", config=ApiConfig(timeout_seconds=5))
    assert price == 512.5
    url = get.call_args.args[0]
    assert url == "https://financialmodelingprep.com/api/v3/quote/META"
    assert get.call_args.kwargs["params"] == {"apikey": "demo"}
    assert get.call_args.kwargs["timeout"] == 5
    response.raise_for_status.assert_called_once()


def test_fetch_quotes_and_write_workbook(tmp_path):
    quotes = fetch_quotes(("AAPL", "MSFT"), {"AAPL": 1.0, "MSFT": 2.0}.__getitem__)
    assert quotes["Share Price ($)"].to_dict() == {"AAPL": 1.0, "MSFT": 2.0}
    path = write_quotes_to_excel(quotes, tmp_path / "example.xlsx")
    back = pd.read_excel(path, index_col=0)
    assert back["Share Price ($)"].tolist() == [1.0, 2.0]
