from __future__ import annotations

from pathlib import Path

import pytest

from tessera.core.config import Settings


def test_catalog_defaults_into_data_dir(tmp_path: Path) -> None:
    settings = Settings(_env_file=None, data_dir=tmp_path)
    assert settings.catalog_file == tmp_path / "catalog.db"


def test_env_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TESSERA_SEARCH_TOP_K", "9")
    monkeypatch.setenv("TESSERA_VISUAL_ENCODER", "siglip2")
    settings = Settings(_env_file=None)
    assert settings.search_top_k == 9
    assert settings.visual_encoder == "siglip2"
