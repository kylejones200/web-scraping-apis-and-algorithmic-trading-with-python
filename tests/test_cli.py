"""End-to-end CLI run on the bundled data."""

from __future__ import annotations

from bb_trading.cli import main


def test_cli_prints_article_numbers_and_writes_figure(tmp_path, capsys):
    figure = tmp_path / "fig.png"
    assert main(["--figure", str(figure)]) == 0
    out = capsys.readouterr().out
    assert "open on 2020-02-18: $50.02" in out
    assert "+22.1%" in out
    assert "-29.5%" in out
    assert "-76.8%" in out
    assert "-18.1%" in out
    assert figure.stat().st_size > 0


def test_cli_quotes_without_key_exits_nonzero(tmp_path, monkeypatch):
    monkeypatch.delenv("FMP_API_KEY", raising=False)
    assert main(["--no-figure", "--mode", "article", "--quotes", str(tmp_path / "q.xlsx")]) == 1
