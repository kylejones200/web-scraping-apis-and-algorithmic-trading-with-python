"""CLI: compare article rules vs the corrected trend-filtered long-only book."""

from __future__ import annotations

import argparse
from pathlib import Path

from .strategy import Mode, bollinger_bands, bb_strategy, load_prices, summarize_returns


def _line(label: str, s: dict) -> str:
    return (
        f"{label:32s}  "
        f"strat {100 * float(s['strategy_return']):+7.1f}%  "
        f"hold {100 * float(s['buy_hold_return']):+6.1f}%  "
        f"buys={s['buy_signals']}  "
        f"exits/shorts={s['exit_or_short_signals']}  "
        f"from {s['first_position']}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run Bollinger strategies on bundled SHEL/RDS-A prices."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=None,
        help="CSV with date,open,close,adjClose,volume (default: data/shel_2019_2022.csv)",
    )
    parser.add_argument(
        "--mode",
        choices=["trend_long", "long_only", "article", "article_peek", "all"],
        default="all",
    )
    args = parser.parse_args(argv)
    raw = load_prices(args.data) if args.data else load_prices()
    bands = bollinger_bands(raw)

    modes: list[Mode]
    if args.mode == "all":
        modes = ["article_peek", "article", "long_only", "trend_long"]
    else:
        modes = [args.mode]  # type: ignore[list-item]

    labels = {
        "article_peek": "article as coded (peek)",
        "article": "article L/S (next day)",
        "long_only": "long-only, exit upper",
        "trend_long": "trend-filtered long-only",
    }
    print(f"days={len(bands)}  file={args.data or 'data/shel_2019_2022.csv'}")
    for mode in modes:
        s = summarize_returns(bb_strategy(bands, mode=mode))
        print(_line(labels[mode], s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
