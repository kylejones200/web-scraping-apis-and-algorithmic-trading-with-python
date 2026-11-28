"""End-to-end CLI runs on synthetic data, with the download mocked."""

from __future__ import annotations

import logging

from test_data import fake_yahoo

from bb_trading import cli, data


def test_cli_run_logs_summaries_and_writes_figure(synthetic_csv, tmp_path, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(cli, "EXERCISE_OPEN_DATE", "2019-06-03")
    figure = tmp_path / "fig.png"
    args = ["--data", str(synthetic_csv), "--figure", str(figure)]
    assert cli.main([*args, "--output-log", str(tmp_path / "output.log")]) == 0
    out = caplog.text
    assert "days=777" in out
    assert "open on 2019-06-03:" in out
    for label in ("article L/S (next day)", "trend-filtered long-only"):
        assert label in out
    assert figure.stat().st_size > 0


def test_cli_fetch_writes_the_data_file(tmp_path, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(data, "download_from_yahoo", fake_yahoo)
    path = tmp_path / "prices.csv"
    assert cli.main(["fetch", "--data", str(path), "--output-log", str(tmp_path / "o.log")]) == 0
    assert path.exists()
    assert "differs from the recorded version" in caplog.text


def test_cli_quotes_without_key_exits_nonzero(synthetic_csv, tmp_path, monkeypatch):
    monkeypatch.delenv("FMP_API_KEY", raising=False)
    args = ["--data", str(synthetic_csv), "--no-figure", "--mode", "article"]
    args += ["--output-log", str(tmp_path / "output.log")]
    assert cli.main([*args, "--quotes", str(tmp_path / "q.xlsx")]) == 1


def test_cli_writes_reported_lines_to_output_log(synthetic_csv, tmp_path, caplog, monkeypatch):
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(cli, "EXERCISE_OPEN_DATE", "2019-06-03")
    output_log = tmp_path / "logs" / "output.log"
    args = ["--data", str(synthetic_csv), "--no-figure", "--output-log", str(output_log)]
    assert cli.main(args) == 0
    text = output_log.read_text(encoding="utf-8")
    assert "days=777" in text
    assert "open on 2019-06-03:" in text
    for label in ("article L/S (next day)", "trend-filtered long-only"):
        assert label in text
    assert text == "".join(f"{record.getMessage()}\n" for record in caplog.records)
