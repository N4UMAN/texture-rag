"""Offline checks for scripts/fetch_library.py against a saved API record.

The fixture is Concrete049's real record from the ambientCG v3 API
(2026-12-13). No test here touches the network.
"""

from __future__ import annotations

import importlib.util
import io
import json
import zipfile
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = Path(__file__).parent / "fixtures" / "ambientcg_asset.json"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "fetch_library", ROOT / "scripts" / "fetch_library.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fetch_library = _load_script()


@pytest.fixture
def asset() -> dict[str, Any]:
    record: dict[str, Any] = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return record


def test_fixture_has_the_fields_the_downloader_uses(asset: dict[str, Any]) -> None:
    assert asset["id"] == "Concrete049"
    assert {"title", "tags", "maps", "downloads", "previews", "thumbnails"} <= set(
        asset
    )


def test_maps_url_picks_the_1k_png_zip(asset: dict[str, Any]) -> None:
    assert fetch_library.maps_url(asset).endswith("Concrete049_1K-PNG.zip")


def test_preview_url_picks_the_1024_png_sphere(asset: dict[str, Any]) -> None:
    url = fetch_library.preview_url(asset)
    assert "/thumbnail/1024-PNG/" in url
    assert url.endswith("Concrete049.png")


def test_missing_download_or_thumbnail_is_a_key_error(asset: dict[str, Any]) -> None:
    with pytest.raises(KeyError):
        fetch_library.maps_url({**asset, "downloads": []})
    with pytest.raises(KeyError):
        fetch_library.preview_url({**asset, "thumbnails": {}})


def test_extract_is_flat_and_cannot_escape(tmp_path: Path) -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("A_1K-PNG_Color.png", b"c")
        archive.writestr("sub/A_1K-PNG_NormalGL.png", b"n")
        archive.writestr("../../evil.png", b"x")
    with zipfile.ZipFile(buffer) as archive:
        written = fetch_library.safe_extract(archive, tmp_path)
    assert sorted(written) == [
        "A_1K-PNG_Color.png",
        "A_1K-PNG_NormalGL.png",
        "evil.png",
    ]
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(written)
