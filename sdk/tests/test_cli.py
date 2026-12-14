from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image
from typer.testing import CliRunner

from tessera import cli
from tessera.core.config import Settings

runner = CliRunner()


@pytest.fixture(autouse=True)
def _test_settings(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    monkeypatch.setattr(cli, "settings_factory", lambda: settings)


def test_info_on_a_fresh_catalog_prints_zeros(settings: Settings) -> None:
    result = runner.invoke(cli.app, ["info"])
    assert result.exit_code == 0, result.output
    assert "materials     0" in result.output
    assert "embeddings    0" in result.output
    assert settings.catalog_file.exists()


def test_index_says_not_built_yet(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["index", str(tmp_path)])
    assert result.exit_code == 1
    assert "not built yet: ingest.services.library.AmbientCgReader" in result.output
    assert "Traceback" not in result.output


def test_search_says_not_built_yet(tmp_path: Path) -> None:
    photo = tmp_path / "q.png"
    Image.new("RGB", (4, 4)).save(photo)
    result = runner.invoke(cli.app, ["search", str(photo), "--top-k", "3"])
    assert result.exit_code == 1
    assert "not built yet:" in result.output
    assert "Traceback" not in result.output
