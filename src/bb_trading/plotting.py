"""Figure of the bands, signals, and cumulative returns (Kyle plot style)."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from bb_trading.config import (
    BUY_SIGNAL_COL,
    EXIT_SIGNAL_COL,
    LOWER_BAND_COL,
    MARKET_RETURN_COL,
    POSITION_COL,
    STRATEGY_RETURN_COL,
    TREND_MA_COL,
    UPPER_BAND_COL,
    BandConfig,
)

FIGURE_SIZE_INCHES = (10.0, 7.0)
FIGURE_DPI = 200
SPINE_OFFSET_POINTS = 6
REFERENCE_GRAY = "0.6"
BAND_GRAY = "0.85"
MARKER_SIZE_POINTS = 18
PRICE_LINE_WIDTH_POINTS = 0.8
REFERENCE_LINE_WIDTH_POINTS = 0.8
ARTICLE_LINE_WIDTH_POINTS = 1.0
TREND_LINE_WIDTH_POINTS = 1.6


def style_axes(ax: plt.Axes) -> None:
    """Apply Kyle's axis style: no top/right spines, left/bottom offset outward.

    Args:
        ax: Axes to style in place.
    """
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_position(("outward", SPINE_OFFSET_POINTS))


def plot_backtest(
    article: pd.DataFrame,
    trend_long: pd.DataFrame,
    config: BandConfig,
    path: Path | str,
) -> Path:
    """Plot price, bands, article signals, and cumulative log returns.

    Args:
        article: :func:`bb_strategy` output for the ``article`` rule set.
        trend_long: :func:`bb_strategy` output for the ``trend_long`` rule set.
        config: Band settings used for both backtests.
        path: Output image path; parent folders are created.

    Returns:
        The path written.
    """
    plt.rcParams["font.family"] = "serif"
    price_column = config.price_column
    fig, (top, bottom) = plt.subplots(2, 1, figsize=FIGURE_SIZE_INCHES, sharex=True)

    dates = article.index
    top.fill_between(dates, article[LOWER_BAND_COL], article[UPPER_BAND_COL], color=BAND_GRAY)
    top.plot(
        dates,
        article[price_column],
        color="black",
        linewidth=PRICE_LINE_WIDTH_POINTS,
        label=price_column,
    )
    top.plot(
        dates,
        article[TREND_MA_COL],
        color=REFERENCE_GRAY,
        linestyle="--",
        label=f"{config.trend_window_days}-day MA",
    )
    buys = article[article[BUY_SIGNAL_COL]]
    shorts = article[article[EXIT_SIGNAL_COL]]
    top.scatter(
        buys.index,
        buys[price_column],
        marker="^",
        color="black",
        s=MARKER_SIZE_POINTS,
        label="article buy",
    )
    top.scatter(
        shorts.index,
        shorts[price_column],
        marker="v",
        color=REFERENCE_GRAY,
        s=MARKER_SIZE_POINTS,
        label="article short",
    )
    top.set_ylabel("USD")
    top.legend(frameon=False, loc="lower left")

    start = article[STRATEGY_RETURN_COL].first_valid_index()
    hold = article.loc[start:, MARKET_RETURN_COL].fillna(0).cumsum()
    bottom.axhline(0, color=REFERENCE_GRAY, linewidth=REFERENCE_LINE_WIDTH_POINTS)
    bottom.plot(hold.index, hold, color=REFERENCE_GRAY, label="buy and hold")
    bottom.plot(
        dates,
        article[STRATEGY_RETURN_COL].fillna(0).cumsum(),
        color="black",
        linestyle="--",
        linewidth=ARTICLE_LINE_WIDTH_POINTS,
        label="article L/S (next day)",
    )
    trend_cum = trend_long[STRATEGY_RETURN_COL].fillna(0).cumsum()
    bottom.plot(
        dates,
        trend_cum.where(trend_long[POSITION_COL].notna(), np.nan),
        color="black",
        linewidth=TREND_LINE_WIDTH_POINTS,
        label="trend-filtered long-only",
    )
    bottom.set_ylabel("cumulative log return")
    bottom.legend(frameon=False, loc="lower left")

    for ax in (top, bottom):
        style_axes(ax)
    fig.tight_layout()

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=FIGURE_DPI)
    plt.close(fig)
    return path
