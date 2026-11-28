"""End-to-end CLI runs on synthetic data, with the download mocked."""

from __future__ import annotations

from test_data import fake_yahoo

from bb_trading import cli, data


def test_cli_run_prints_summaries_and_writes_figure(synthetic_csv, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cli, "EXERCISE_OPEN_DATE", "2019-06-03")
    figure = tmp_path / "fig.png"
    assert cli.main(["--data", str(synthetic_csv), "--figure", str(figure)]) == 0
    out = capsys.readouterr().out
    assert "days=777" in out
    assert "open on 2019-06-03:" in out
    for label in ("article L/S (next day)", "trend-filtered long-only"):
        assert label in out
    assert figure.stat().st_size > 0


def test_cli_fetch_writes_the_data_file(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(data, "download_from_yahoo", fake_yahoo)
    path = tmp_path / "prices.csv"
    assert cli.main(["fetch", "--data", str(path)]) == 0
    assert path.exists()
    assert "differs from the recorded version" in capsys.readouterr().out


def test_cli_quotes_without_key_exits_nonzero(synthetic_csv, tmp_path, monkeypatch):
    monkeypatch.delenv("FMP_API_KEY", raising=False)
    args = ["--data", str(synthetic_csv), "--no-figure", "--mode", "article"]
    assert cli.main([*args, "--quotes", str(tmp_path / "q.xlsx")]) == 1
