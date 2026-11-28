"""Command line entry point: reproduce the article's backtest numbers and figure."""

from __future__ import annotations

import argparse
import functools
import logging
import os
import sys
from pathlib import Path

from bb_trading.api import fetch_quotes, get_quote, write_quotes_to_excel
from bb_trading.config import (
    DEFAULT_DATA_PATH,
    DEFAULT_FIGURE_PATH,
    EXERCISE_OPEN_DATE,
    FMP_API_KEY_ENV,
    MODE_LABELS,
    MODES,
    OUTPUT_LOG,
    PERCENT_PER_UNIT,
    REPO_ROOT,
    ApiConfig,
    BandConfig,
)
from bb_trading.data import fetch_prices, load_prices
from bb_trading.exercises import (
    find_highest_volume_day,
    find_largest_one_day_gain,
    get_open_on,
)
from bb_trading.plotting import plot_backtest
from bb_trading.strategy import bb_strategy, bollinger_bands, summarize_returns

LOG_FORMAT = "%(message)s"  # bare report lines, no timestamps, so output.log is reproducible

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser; defaults come from :class:`BandConfig`.

    Returns:
        Configured parser.
    """
    defaults = BandConfig()
    parser = argparse.ArgumentParser(
        prog="bb-trading",
        description="Bollinger-band backtests on SHEL / RDS-A daily prices from Yahoo Finance.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=("run", "fetch"),
        default="run",
        help="run: backtest and figure (default); fetch: download prices from Yahoo Finance",
    )
    parser.add_argument(
        "--data", type=Path, default=DEFAULT_DATA_PATH, help="price CSV (downloaded if missing)"
    )
    parser.add_argument("--mode", choices=[*MODES, "all"], default="all", help="rule set")
    parser.add_argument("--band-window-days", type=int, default=defaults.band_window_days)
    parser.add_argument("--band-width-std", type=float, default=defaults.band_width_std)
    parser.add_argument("--trend-window-days", type=int, default=defaults.trend_window_days)
    parser.add_argument("--execution-lag-days", type=int, default=defaults.execution_lag_days)
    parser.add_argument("--figure", type=Path, default=DEFAULT_FIGURE_PATH, help="figure path")
    parser.add_argument("--no-figure", action="store_true", help="skip writing the figure")
    parser.add_argument(
        "--quotes",
        type=Path,
        default=None,
        help=f"also fetch the Part 1 basket to this .xlsx (needs ${FMP_API_KEY_ENV}, network)",
    )
    parser.add_argument(
        "--output-log",
        type=Path,
        default=OUTPUT_LOG,
        help=f"file that receives a copy of every reported line (default: {OUTPUT_LOG.name})",
    )
    return parser


def format_summary(label: str, summary: dict) -> str:
    """Format one rule set's summary as a fixed-width line.

    Args:
        label: Rule set description.
        summary: Output of :func:`summarize_returns`.

    Returns:
        One printable line.
    """
    return (
        f"{label:34s} strat {PERCENT_PER_UNIT * summary['strategy_return']:+6.1f}%  "
        f"hold {PERCENT_PER_UNIT * summary['buy_hold_return']:+6.1f}%  "
        f"buys={summary['buy_signals']}  exits/shorts={summary['exit_or_short_signals']}  "
        f"from {summary['first_position']}"
    )


def configure_logging(output_log: Path) -> logging.FileHandler:
    """Send report lines to stdout and to ``output_log`` (rewritten each run).

    Library warnings use the ``warnings`` module and go to stderr, so they stay
    out of the file.

    Args:
        output_log: File that receives a copy of every reported line.

    Returns:
        The file handler, for the caller to remove and close when the run ends.
    """
    output_log.parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(output_log, mode="w", encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logging.basicConfig(
        level=logging.INFO,
        format=LOG_FORMAT,
        handlers=[logging.StreamHandler(sys.stdout), file_handler],
    )
    root = logging.getLogger()
    if file_handler not in root.handlers:  # basicConfig is a no-op once root has handlers
        root.addHandler(file_handler)
    return file_handler


def display_path(path: Path) -> Path:
    """Show a path relative to the repository root when it lies inside it.

    Args:
        path: Path to report.

    Returns:
        ``path`` relative to ``REPO_ROOT``, or unchanged when outside it.
    """
    resolved = path.resolve()
    return resolved.relative_to(REPO_ROOT) if resolved.is_relative_to(REPO_ROOT) else path


def main(argv: list[str] | None = None) -> int:
    """Run the backtests, log the article's numbers, and write the figure.

    Args:
        argv: Arguments (defaults to ``sys.argv[1:]``).

    Returns:
        Process exit code.
    """
    args = build_parser().parse_args(argv)
    file_handler = configure_logging(args.output_log)
    try:
        return run(args)
    finally:
        logging.getLogger().removeHandler(file_handler)
        file_handler.close()


def run(args: argparse.Namespace) -> int:
    """Run the chosen command with parsed arguments.

    Args:
        args: Output of :func:`build_parser`'s ``parse_args``.

    Returns:
        Process exit code.
    """
    config = BandConfig(
        band_window_days=args.band_window_days,
        band_width_std=args.band_width_std,
        trend_window_days=args.trend_window_days,
        execution_lag_days=args.execution_lag_days,
    )
    if args.command == "fetch":
        path, matches = fetch_prices(args.data)
        status = "matches" if matches else "differs from"
        logger.info("wrote %s; SHA-256 %s the recorded version", display_path(path), status)
        return 0
    prices = load_prices(args.data)
    bands = bollinger_bands(prices, config)
    modes = MODES if args.mode == "all" else (args.mode,)

    gain = find_largest_one_day_gain(prices)
    logger.info("days=%d  %s -> %s", len(prices), prices.index[0].date(), prices.index[-1].date())
    logger.info("open on %s: $%.2f", EXERCISE_OPEN_DATE, get_open_on(prices, EXERCISE_OPEN_DATE))
    logger.info("highest volume day: %s", find_highest_volume_day(prices).date())
    logger.info(
        "largest one-day gain: $%.2f on %s, %.1f%% on %s",
        gain["dollar_gain"],
        gain["dollar_date"].date(),
        gain["percent_gain"],
        gain["percent_date"].date(),
    )
    for mode in modes:
        logger.info(
            "%s",
            format_summary(
                MODE_LABELS[mode], summarize_returns(bb_strategy(bands, mode, config), config)
            ),
        )

    if not args.no_figure:
        path = plot_backtest(
            bb_strategy(bands, "article", config),
            bb_strategy(bands, "trend_long", config),
            config,
            args.figure,
        )
        logger.info("figure: %s", display_path(path))

    if args.quotes is not None:
        api_key = os.environ.get(FMP_API_KEY_ENV)
        if not api_key:
            logger.warning("$%s is not set; skipping quotes", FMP_API_KEY_ENV)
            return 1
        api = ApiConfig()
        quote = functools.partial(get_quote, api_key=api_key, config=api)
        logger.info(
            "quotes: %s", write_quotes_to_excel(fetch_quotes(api.tickers, quote), args.quotes)
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
