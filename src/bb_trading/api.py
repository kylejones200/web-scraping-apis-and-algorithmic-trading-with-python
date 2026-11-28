"""Financial Modeling Prep quote client from Part 1 of the article."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path

import pandas as pd
import requests

from bb_trading.config import SHARE_PRICE_COL, ApiConfig

DEFAULT_API = ApiConfig()


def get_quote(stock: str, api_key: str, config: ApiConfig = DEFAULT_API) -> float:
    """Fetch the latest share price for one ticker.

    Args:
        stock: Ticker symbol, e.g. ``"META"``.
        api_key: Financial Modeling Prep API key.
        config: Base URL and request timeout.

    Returns:
        Latest price in USD.

    Raises:
        requests.HTTPError: If the API answers with an error status.
    """
    response = requests.get(
        f"{config.base_url}quote/{stock}",
        params={"apikey": api_key},
        timeout=config.timeout_seconds,
    )
    response.raise_for_status()
    return float(response.json()[0]["price"])


def fetch_quotes(tickers: Iterable[str], quote: Callable[[str], float]) -> pd.DataFrame:
    """Build a one-column share-price table for a basket of tickers.

    Args:
        tickers: Ticker symbols.
        quote: Function returning the price of one ticker (e.g. a bound
            :func:`get_quote`).

    Returns:
        Frame indexed by ticker with a ``Share Price ($)`` column.
    """
    prices = {ticker: quote(ticker) for ticker in tickers}
    return pd.DataFrame.from_dict(prices, orient="index", columns=[SHARE_PRICE_COL])


def write_quotes_to_excel(quotes: pd.DataFrame, path: Path | str) -> Path:
    """Write a quote table to an Excel workbook.

    Args:
        quotes: Output of :func:`fetch_quotes`.
        path: Destination ``.xlsx`` path.

    Returns:
        The path written.
    """
    path = Path(path)
    quotes.to_excel(path)
    return path
