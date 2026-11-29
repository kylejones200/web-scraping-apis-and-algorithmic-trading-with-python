"""`bb-trading fetch` writes the file the article's loading listing reads (Yahoo mocked)."""

from __future__ import annotations

import re
from pathlib import Path

from test_data import fake_yahoo

from bb_trading import cli, data
from bb_trading.config import DEFAULT_DATA_PATH, REPO_ROOT

ARTICLE = REPO_ROOT / "article.md"
FENCE_PATTERN = re.compile(r"```[^\n]*\n(.*?)```", re.S)
READ_CSV_PATH = re.compile(r'pd\.read_csv\("([^"]+)"')


def read_loading_fence() -> str:
    fences = FENCE_PATTERN.findall(ARTICLE.read_text(encoding="utf-8"))
    return next(fence for fence in fences if "pd.read_csv(" in fence)


def test_fetch_default_path_is_the_articles_path():
    article_path = READ_CSV_PATH.search(read_loading_fence()).group(1)
    assert DEFAULT_DATA_PATH.relative_to(REPO_ROOT).as_posix() == article_path


def test_article_loading_listing_runs_on_fetched_file(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("MPLBACKEND", "Agg")
    monkeypatch.setattr(data, "download_from_yahoo", fake_yahoo)
    target = tmp_path / DEFAULT_DATA_PATH.relative_to(REPO_ROOT)
    args = ["fetch", "--data", str(target), "--output-log", str(tmp_path / "o.log")]
    assert cli.main(args) == 0
    monkeypatch.chdir(tmp_path)
    namespace: dict = {}
    exec(read_loading_fence(), namespace)
    frame = namespace["df"]
    assert frame.index.name == "date"
    assert frame["adjClose"].notna().all()
