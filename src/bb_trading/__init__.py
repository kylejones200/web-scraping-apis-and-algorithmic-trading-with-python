"""Companion code for "Web Scraping, APIs, and Algorithmic Trading with Python"."""

from bb_trading.config import ApiConfig, BandConfig
from bb_trading.data import load_prices
from bb_trading.strategy import bb_strategy, bollinger_bands, summarize_returns

__all__ = [
    "ApiConfig",
    "BandConfig",
    "bb_strategy",
    "bollinger_bands",
    "load_prices",
    "summarize_returns",
]
